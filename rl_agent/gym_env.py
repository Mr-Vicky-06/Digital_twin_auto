import gym
from gym import spaces
import numpy as np
import carla
from carla_env.carla_client import CarlaClient
from carla_env.vehicle_manager import VehicleManager
from digital_twin.state_extractor import DigitalTwinStateExtractor

class CarlaGymEnv(gym.Env):
    def __init__(self, config, route_override=None):
        """Initializes the CARLA Gym environment."""
        super(CarlaGymEnv, self).__init__()
        self.config = config
        self.route_override = route_override
        
        # Initialize CARLA connection
        self.carla_client = CarlaClient(
            host=config['carla']['host'],
            port=config['carla']['port'],
            timeout=config['carla']['timeout']
        )
        self.world = self.carla_client.get_world()
        
        # Phase 4 Update: Check and load configured map
        target_map = config['carla'].get('world_map', 'Town10HD_Opt')
        current_map = self.world.get_map().name.split('/')[-1]
        if target_map not in current_map:
            print(f"Loading map: {target_map}...")
            self.world = self.carla_client.client.load_world(target_map)
            print(f"Map {target_map} loaded successfully.")
            
        self.vehicle_manager = VehicleManager(self.world)
        self.state_extractor = None
        self.current_step = 0
        
        # Action space: [steering, throttle, brake]
        self.action_space = spaces.Box(
            low=np.array([-1.0, 0.0, 0.0]), 
            high=np.array([1.0, 1.0, 1.0]), 
            dtype=np.float32
        )
        
        # Observation space: [x, y, velocity, lane_offset, heading, collision]
        self.observation_space = spaces.Box(
            low=np.array([-np.inf, -np.inf, 0.0, -10.0, -180.0, 0.0]), 
            high=np.array([np.inf, np.inf, 100.0, 10.0, 180.0, 1.0]), 
            dtype=np.float32
        )
        self.max_steps = 3000

    def reset(self):
        """Resets the environment with improved stabilization."""
        if self.state_extractor:
            self.state_extractor.cleanup()
            
        # DESTROY existing vehicle first and tick world to clear memory
        self.vehicle_manager.destroy_vehicle()
        self.world.tick()
            
        # Spawn new vehicle and initialize state extractor
        use_fixed = self.config.get('evaluation', {}).get('use_fixed_route', False)
        
        if self.route_override:
            # FRAMEWORK OVERRIDE: Always use specific test route
            spawn_point = self.route_override['start_transform']
            self.goal_location = self.route_override['goal_location']
            self.vehicle = self.vehicle_manager.spawn_vehicle(spawn_point=spawn_point)
            print(f"Scenario Override: spawning at {spawn_point.location}")
        elif use_fixed:
            start_cfg = self.config['evaluation']['start']
            goal_cfg = self.config['evaluation']['goal']
            
            spawn_point = carla.Transform(
                carla.Location(x=start_cfg['x'], y=start_cfg['y'], z=start_cfg['z']),
                carla.Rotation(yaw=start_cfg['yaw'])
            )
            self.goal_location = carla.Location(x=goal_cfg['x'], y=goal_cfg['y'], z=goal_cfg['z'])
            self.vehicle = self.vehicle_manager.spawn_vehicle(spawn_point=spawn_point)
        else:
            # Use random spawn logic
            self.vehicle = self.vehicle_manager.spawn_vehicle()
            self.goal_location = None

        # CRITICAL CHECK: Ensure vehicle exists before proceeding
        if self.vehicle is None:
            raise RuntimeError("Vehicle spawn failed during environment reset. Check CARLA server or logs.")

        self.state_extractor = DigitalTwinStateExtractor(self.vehicle, self.world)
        self.current_step = 0
        self.spawn_protection_steps = 30 # Ignore collisions for 30 steps after spawn
        
        # Initialize distance tracking AFTER spawn
        vehicle_location = self.vehicle.get_location()
        if self.goal_location:
            self.previous_distance = vehicle_location.distance(self.goal_location)
            
            # Ensure goal_location is NOT equal to spawn location
            if self.previous_distance < 20.0:
                print(f"[DEBUG] Goal too close ({self.previous_distance:.2f}m). Moving goal to next waypoint.")
                waypoint = self.world.get_map().get_waypoint(self.goal_location)
                next_waypoints = waypoint.next(50.0) # Move 50m ahead
                if next_waypoints:
                    self.goal_location = next_waypoints[0].transform.location
                    self.previous_distance = vehicle_location.distance(self.goal_location)
        else:
            self.previous_distance = 0.0

        # Stabilize physics
        for _ in range(10):
            self.world.tick()
            
        print(f"[DEBUG] Environment Reset Successful. Goal distance: {self.previous_distance:.2f}m")
        return self.get_state()

    def step(self, action):
        """Applies an action and returns (state, reward, done, info)."""
        steering, throttle, brake = action
        
        # Apply control through VehicleManager
        self.vehicle_manager.apply_control(steering, throttle, brake)
        
        # Advance CARLA simulation
        self.world.tick()
        
        # Decrement spawn protection
        if hasattr(self, 'spawn_protection_steps') and self.spawn_protection_steps > 0:
            self.spawn_protection_steps -= 1
            
        # Update step counter
        self.current_step += 1
        
        # Get current state
        state = self.get_state()
        
        # Calculate reward (done state always False from calculate_reward now)
        reward, _ = self.calculate_reward(state, action)
        
        # --- SAFE TERMINATION LOGIC ---
        done = False
        
        # 1. Goal Reached (Distance < 5m)
        if self.goal_location:
            vehicle_location = self.vehicle.get_location()
            current_distance = vehicle_location.distance(self.goal_location)
            print(f"[DEBUG] Distance to goal: {current_distance:.2f}")
            
            reward += (self.previous_distance - current_distance) * 2.0
            self.previous_distance = current_distance
            
            if current_distance < 5.0:
                reward += 200
                done = True
                print(f"TERMINATION: Goal Reached (Distance: {current_distance:.2f}m)")

        # 2. High-Intensity Collision (Intensity > 200, after protection)
        if self.spawn_protection_steps <= 0 and self.collision_intensity > 200:
            print(f"TERMINATION: High-Intensity Collision (Intensity: {self.collision_intensity:.2f})")
            done = True

        # 3. Global Timeout
        if self.current_step >= self.max_steps:
            print(f"TERMINATION: Global Timeout ({self.max_steps} steps)")
            done = True
        
        # Update spectator camera for visualization
        self.vehicle_manager.follow_spectator()
        
        return state, float(reward), done, {}

    def get_state(self):
        """Returns the current state vector from the Digital Twin State Extractor."""
        if self.state_extractor:
            return self.state_extractor.get_state()
        return np.zeros(6, dtype=np.float32)

    @property
    def collision_intensity(self):
        """Returns the normal impulse magnitude of the last collision."""
        if self.state_extractor:
            return self.state_extractor.collision_intensity
        return 0.0

    def calculate_reward(self, state, action):
        """Calculates the reward. Done logic moved to step() for stability."""
        # state = [x, y, v, offset, heading, collision]
        x, y, v, offset, heading, collision = state
        steering, throttle, brake = action
        
        # Override collision flag during protection window for reward calculation
        effective_collision = collision
        if self.spawn_protection_steps > 0:
            effective_collision = 0.0
        
        # 1. Balanced Reward Components
        reward = (0.05 * v) - (0.1 * abs(offset)) - (0.02 * abs(steering))
        
        if effective_collision > 0:
            reward -= 5.0
            
        # 2. Reward Clipping [-10, 10]
        reward = np.clip(reward, -10.0, 10.0)
            
        return float(reward), False # 'done' is now handled exclusively in step()

    def close(self):
        """Cleans up the environment."""
        if self.state_extractor:
            self.state_extractor.cleanup()
        self.vehicle_manager.destroy_vehicle()
        self.carla_client.cleanup()
