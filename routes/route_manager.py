import carla
import math

class RouteManager:
    @staticmethod
    def get_route(carla_map, route_type):
        """
        Returns structured route data for Town04.
        Types: long_highway, medium_highway, complex_section, short_baseline
        """
        routes = {
            "long_highway": {
                "start": carla.Location(x=393.1, y=-228.1, z=2.0),
                "goal": carla.Location(x=-515.2, y=241.0, z=2.0),
                "yaw": 90.6
            },
            "medium_highway": {
                "start": carla.Location(x=100.0, y=-370.0, z=2.0),
                "goal": carla.Location(x=-200.0, y=-370.0, z=2.0),
                "yaw": 180.0
            },
            "complex_section": {
                "start": carla.Location(x=-480.0, y=100.0, z=2.0),
                "goal": carla.Location(x=-480.0, y=-100.0, z=2.0),
                "yaw": -90.0
            },
            "short_baseline": {
                "start": carla.Location(x=200.0, y=50.0, z=2.0),
                "goal": carla.Location(x=200.0, y=100.0, z=2.0),
                "yaw": 90.0
            }
        }

        if route_type not in routes:
            raise ValueError(f"Unknown route type: {route_type}")

        data = routes[route_type]
        start_transform = carla.Transform(data["start"], carla.Rotation(yaw=data["yaw"]))
        
        # Calculate true road distance
        route_length = RouteManager._calculate_road_distance(carla_map, data["start"], data["goal"])
        
        return {
            "start_transform": start_transform,
            "goal_location": data["goal"],
            "route_length": route_length
        }

    @staticmethod
    def _calculate_road_distance(carla_map, start_loc, goal_loc):
        """Calculates road distance by traversing waypoints (Resolution 2.0m)."""
        wp_start = carla_map.get_waypoint(start_loc)
        wp_goal = carla_map.get_waypoint(goal_loc)
        
        # Simple trace logic: move forward until close to goal
        # Since we don't have GlobalRoutePlanner easily imported everywhere, 
        # we use a greedy waypoint traversal for the report.
        distance = 0.0
        current_wp = wp_start
        max_steps = 2000 # Safety break
        
        for _ in range(max_steps):
            next_wps = current_wp.next(2.0)
            if not next_wps:
                break
            
            # Pick the waypoint closest to the goal to keep moving forward
            current_wp = min(next_wps, key=lambda w: w.transform.location.distance(goal_loc))
            distance += 2.0
            
            if current_wp.transform.location.distance(goal_loc) < 5.0:
                break
                
        return distance
