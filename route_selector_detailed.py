import carla
import random
import math
import sys

# STEP 2 — IMPORT GLOBAL ROUTE PLANNER
# Note: Ensure CARLA_ROOT/PythonAPI/carla is in your PYTHONPATH
try:
    from agents.navigation.global_route_planner import GlobalRoutePlanner
    from agents.navigation.global_route_planner_dao import GlobalRoutePlannerDAO
except ImportError:
    print("Error: Could not import CARLA agents. Ensure CARLA PythonAPI is in your PYTHONPATH.")
    sys.exit(1)

def calculate_heading_diff(w1, w2):
    """Calculates heading difference in degrees."""
    yaw1 = w1.transform.rotation.yaw
    yaw2 = w2.transform.rotation.yaw
    diff = abs(yaw1 - yaw2)
    if diff > 180:
        diff = 360 - diff
    return diff

def main():
    # STEP 1 — CONNECT TO CARLA
    client = carla.Client('127.0.0.1', 2000)
    client.set_timeout(10.0)
    world = client.get_world()
    carla_map = world.get_map()

    # STEP 2 — INITIALIZE GLOBAL ROUTE PLANNER
    sampling_resolution = 2.0
    dao = GlobalRoutePlannerDAO(carla_map, sampling_resolution)
    grp = GlobalRoutePlanner(dao)
    grp.setup()

    # STEP 3 — GET SPAWN POINTS
    spawn_points = carla_map.get_spawn_points()
    random.shuffle(spawn_points)

    # STEP 5 — CLASSIFY ROUTES
    categories = {
        'SHORT': {'min': 50, 'max': 80, 'routes': []},
        'MEDIUM': {'min': 120, 'max': 180, 'routes': []},
        'LONG': {'min': 250, 'max': 400, 'routes': []}
    }

    print("Analyzing routes... this may take a moment.")

    # Iterate through random pairs until we find 3 for each category or run out of attempts
    max_attempts = 2000
    attempts = 0
    
    while attempts < max_attempts:
        attempts += 1
        start = random.choice(spawn_points)
        end = random.choice(spawn_points)
        
        if start.location.distance(end.location) < 10.0:
            continue

        # STEP 4 — ROUTE ANALYSIS
        # grp.trace_route returns list of (Waypoint, RoadOption)
        route_data = grp.trace_route(start.location, end.location)
        
        if not route_data:
            continue

        road_distance = 0
        total_waypoints = len(route_data)
        junction_count = 0
        turn_count = 0
        unique_road_ids = set()
        unique_lane_ids = set()
        segments = []

        for i in range(len(route_data)):
            wp, opt = route_data[i]
            unique_road_ids.add(wp.road_id)
            unique_lane_ids.add(wp.lane_id)
            if wp.is_junction:
                junction_count += 1
            
            if i > 0:
                prev_wp, _ = route_data[i-1]
                seg_len = wp.transform.location.distance(prev_wp.transform.location)
                road_distance += seg_len
                
                # Turn count heuristic
                if calculate_heading_diff(prev_wp, wp) > 20:
                    turn_count += 1
                
                # Store segment info
                segments.append({
                    'number': i,
                    'road_id': wp.road_id,
                    'lane_id': wp.lane_id,
                    'length': seg_len,
                    'is_junction': wp.is_junction
                })

        # Classification check
        found_cat = None
        for cat_name, limits in categories.items():
            if limits['min'] <= road_distance <= limits['max']:
                if len(limits['routes']) < 3:
                    found_cat = cat_name
                    break
        
        if found_cat:
            categories[found_cat]['routes'].append({
                'start': start,
                'goal': end,
                'distance': road_distance,
                'waypoints': total_waypoints,
                'junctions': junction_count,
                'turns': turn_count,
                'roads': sorted(list(unique_road_ids)),
                'lanes': sorted(list(unique_lane_ids)),
                'segments': segments
            })

        # Stop if all categories are full
        if all(len(c['routes']) >= 3 for c in categories.values()):
            break

    # STEP 6 — PRINT FULL WALKTHROUGH REPORT
    for cat_name, data in categories.items():
        for i, r in enumerate(data['routes']):
            print("\n" + "="*40)
            print(f"ROUTE CATEGORY: {cat_name} (Route {i+1})")
            print("-" * 40)
            print(f"START:")
            print(f"  x={r['start'].location.x:.2f}, y={r['start'].location.y:.2f}, z={r['start'].location.z:.2f}, yaw={r['start'].rotation.yaw:.2f}")
            print(f"GOAL:")
            print(f"  x={r['goal'].location.x:.2f}, y={r['goal'].location.y:.2f}, z={r['goal'].location.z:.2f}")
            print(f"\nROAD DISTANCE: {r['distance']:.2f} meters")
            print(f"TOTAL WAYPOINTS: {r['waypoints']}")
            print(f"JUNCTION COUNT: {r['junctions']}")
            print(f"TURN COUNT: {r['turns']}")
            print(f"UNIQUE ROAD IDS: {r['roads']}")
            print(f"UNIQUE LANE IDS: {r['lanes']}")
            print("-" * 40)
            print("SEGMENT WALKTHROUGH:")
            # To keep output readable, we might want to sample segments if there are too many, 
            # but user asked for "each segment".
            for seg in r['segments']:
                print(f"  Seg {seg['number']}: Road {seg['road_id']}, Lane {seg['lane_id']}, Len {seg['length']:.2f}m, Junction: {seg['is_junction']}")
            print("="*40)

    if not any(len(c['routes']) > 0 for c in categories.values()):
        print("No valid routes found in the specified distance ranges.")

if __name__ == "__main__":
    main()
