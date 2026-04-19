import carla
import math
from collections import defaultdict

def get_yaw_diff(y1, y2):
    diff = abs(y1 - y2)
    if diff > 180:
        diff = 360 - diff
    return diff

def main():
    # STEP 1 — CONNECT TO CARLA
    try:
        client = carla.Client('127.0.0.1', 2000)
        client.set_timeout(10.0)
        world = client.get_world()
        carla_map = world.get_map()
        print(f"Connected to CARLA. Analyzing map: {carla_map.name}")
    except Exception as e:
        print(f"Error connecting to CARLA: {e}")
        return

    # STEP 2 — SPAWN POINT ANALYSIS
    spawn_points = carla_map.get_spawn_points()
    total_spawn_points = len(spawn_points)
    
    xs = [p.location.x for p in spawn_points]
    ys = [p.location.y for p in spawn_points]
    
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)

    # STEP 3 — ROAD TOPOLOGY ANALYSIS
    topology = carla_map.get_topology()
    unique_road_ids = set()
    unique_lane_ids = set()
    total_road_length = 0
    segment_lengths = []
    
    for wp_start, wp_end in topology:
        unique_road_ids.add(wp_start.road_id)
        unique_lane_ids.add(wp_start.lane_id)
        
        dist = wp_start.transform.location.distance(wp_end.transform.location)
        total_road_length += dist
        segment_lengths.append(dist)

    avg_segment_length = sum(segment_lengths) / len(segment_lengths) if segment_lengths else 0
    longest_segment = max(segment_lengths) if segment_lengths else 0

    # STEP 4 — JUNCTION ANALYSIS
    # Using generate_waypoints to sample the whole map
    all_waypoints = carla_map.generate_waypoints(2.0)
    junction_waypoints_count = 0
    unique_junction_ids = set()
    junction_sizes = defaultdict(int)
    
    for wp in all_waypoints:
        if wp.is_junction:
            junction_waypoints_count += 1
            unique_junction_ids.add(wp.junction_id)
            junction_sizes[wp.junction_id] += 1
            
    largest_junction_size = max(junction_sizes.values()) if junction_sizes else 0

    # STEP 5 — CURVATURE ANALYSIS
    straight_count = 0
    mild_curve_count = 0
    sharp_turn_count = 0
    total_segments = 0

    for wp_start, wp_end in topology:
        # We sample points between topology waypoints to get a better sense of curvature
        # However, for simplicity per instructions, we compare start and end orientation
        yaw_diff = get_yaw_diff(wp_start.transform.rotation.yaw, wp_end.transform.rotation.yaw)
        total_segments += 1
        
        if yaw_diff < 5:
            straight_count += 1
        elif 5 <= yaw_diff <= 20:
            mild_curve_count += 1
        else:
            sharp_turn_count += 1

    perc_straight = (straight_count / total_segments * 100) if total_segments else 0
    perc_curved = (mild_curve_count / total_segments * 100) if total_segments else 0
    perc_sharp = (sharp_turn_count / total_segments * 100) if total_segments else 0

    # STEP 6 — LONG STRAIGHT ROAD DETECTION
    # Group waypoints by road_id and investigate continuity
    road_sequences = defaultdict(list)
    # Generate waypoints at higher resolution for better detection
    track_waypoints = carla_map.generate_waypoints(2.0)
    for wp in track_waypoints:
        road_sequences[wp.road_id].append(wp)
        
    long_straight_roads = []
    for road_id, wps in road_sequences.items():
        # Heuristic: verify segments within the road
        current_straight_len = 0
        max_straight_for_road = 0
        
        for i in range(1, len(wps)):
            d = wps[i].transform.location.distance(wps[i-1].transform.location)
            y_diff = get_yaw_diff(wps[i].transform.rotation.yaw, wps[i-1].transform.rotation.yaw)
            
            if y_diff < 5:
                current_straight_len += d
            else:
                max_straight_for_road = max(max_straight_for_road, current_straight_len)
                current_straight_len = 0
        max_straight_for_road = max(max_straight_for_road, current_straight_len)
        
        if max_straight_for_road > 100:
            long_straight_roads.append((road_id, max_straight_for_road))

    long_straight_roads.sort(key=lambda x: x[1], reverse=True)

    # STEP 7 — COMPLEXITY ZONE DETECTION
    grid_size = 50.0
    zones = defaultdict(lambda: {"junctions": set(), "lanes": set(), "roads": set(), "wp_count": 0})
    
    for wp in all_waypoints:
        gx = int(wp.transform.location.x / grid_size)
        gy = int(wp.transform.location.y / grid_size)
        zone_id = (gx, gy)
        
        zones[zone_id]["wp_count"] += 1
        zones[zone_id]["roads"].add(wp.road_id)
        zones[zone_id]["lanes"].add(wp.lane_id)
        if wp.is_junction:
            zones[zone_id]["junctions"].add(wp.junction_id)

    complexity_scores = []
    for zone_id, data in zones.items():
        # Score = (Junctions * 5) + (Roads * 2) + (Lanes * 1)
        score = (len(data["junctions"]) * 10) + (len(data["roads"]) * 5) + (len(data["lanes"]) * 2)
        complexity_scores.append((zone_id, score))

    complexity_scores.sort(key=lambda x: x[1], reverse=True)
    high_complexity = complexity_scores[:3]
    low_complexity = complexity_scores[-3:]

    # STEP 8 — PRINT FINAL REPORT
    print("\n" + "="*40)
    print("MAP ANALYSIS REPORT")
    print("="*40)
    print(f"Spawn Points: {total_spawn_points}")
    print(f"Coordinate Range: X[{min_x:.1f}, {max_x:.1f}], Y[{min_y:.1f}, {max_y:.1f}]")
    print("-" * 40)
    print(f"Total Road IDs: {len(unique_road_ids)}")
    print(f"Total Lane IDs: {len(unique_lane_ids)}")
    print(f"Total Drivable Length: {total_road_length:.2f} m")
    print(f"Average Segment Length: {avg_segment_length:.2f} m")
    print(f"Longest Segment: {longest_segment:.2f} m")
    print("-" * 40)
    print(f"Total Junctions: {len(unique_junction_ids)}")
    print(f"Largest Junction Size: {largest_junction_size} waypoints")
    print("-" * 40)
    print(f"Straight Roads: {perc_straight:.1f} %")
    print(f"Curved Roads: {perc_curved:.1f} %")
    print(f"Sharp Turns: {perc_sharp:.1f} %")
    print("-" * 40)
    print("Top 5 Long Straight Roads:")
    for road_id, length in long_straight_roads[:5]:
        print(f"  Road {road_id}: {length:.2f} m")
    print("-" * 40)
    print("High Complexity Zones (Grid 50x50):")
    for zone, score in high_complexity:
        print(f"  Zone {zone}: Score {score}")
    print("-" * 40)
    print("Low Complexity Zones (Grid 50x50):")
    for zone, score in low_complexity:
        print(f"  Zone {zone}: Score {score}")
    print("="*40)

if __name__ == "__main__":
    main()
