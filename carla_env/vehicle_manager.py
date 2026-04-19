import carla
import random
import logging

logger = logging.getLogger(__name__)

from control.controller import VehicleController
from carla_env.sensor_manager import SensorManager

class VehicleManager:
    def __init__(self, world):
        self.world = world
        self.blueprint_library = world.get_blueprint_library()
        self.map = world.get_map()
        self.vehicle = None
        self.controller = None
        self.sensor_manager = None

    def spawn_vehicle(self, model_name="vehicle.tesla.model3", spawn_point=None):
        """Spawns a vehicle with specific robust strategy and error recovery."""
        import time
        
        # 1. PRE-SPAWN CLEANUP: Ensure stale vehicle is gone
        if self.vehicle is not None:
            self.destroy_vehicle()
            self.world.tick()
            self.world.tick()
            
        try:
            blueprint = self.blueprint_library.find(model_name)
            
            # Use provided spawn point OR select a default
            if spawn_point is None:
                spawn_points = self.map.get_spawn_points()
                spawn_point = random.choice(spawn_points) if spawn_points else carla.Transform()
            
            # 2. OFFSET-BASED RETRY [0m, 5m, 10m, 15m]
            target_offsets = [0.0, 5.0, 10.0, 15.0]
            forward = spawn_point.get_forward_vector()
            
            for offset in target_offsets:
                new_location = spawn_point.location + forward * offset
                new_transform = carla.Transform(new_location, spawn_point.rotation)
                
                vehicle = self.world.try_spawn_actor(blueprint, new_transform)
                if vehicle:
                    self.vehicle = vehicle
                    self.world.tick() # Tick after success
                    
                    # Initialize and attach sensors
                    self.sensor_manager = SensorManager(self.world, self.vehicle)
                    self.sensor_manager.attach_all()
                    self.world.tick() # Tick again to stabilize sensors
                    
                    self.controller = VehicleController(self.vehicle)
                    logger.info(f"Successfully spawned {model_name} at offset {offset}m")
                    return self.vehicle
                else:
                    logger.warning(f"Spawn failed at offset {offset}m, trying next offset")

            # 3. RANDOM FALLBACK RETRY (Up to 3 new spawn points)
            logger.warning("All offsets failed. Attempting random spawn point fallback...")
            fallback_spawn_points = self.map.get_spawn_points()
            random.shuffle(fallback_spawn_points)
            
            for i in range(min(3, len(fallback_spawn_points))):
                new_spawn_point = fallback_spawn_points[i]
                vehicle = self.world.try_spawn_actor(blueprint, new_spawn_point)
                if vehicle:
                    self.vehicle = vehicle
                    self.world.tick()
                    
                    # Initialize and attach sensors
                    self.sensor_manager = SensorManager(self.world, self.vehicle)
                    self.sensor_manager.attach_all()
                    self.world.tick()
                    
                    self.controller = VehicleController(self.vehicle)
                    logger.info(f"Successfully spawned {model_name} at fallback spawn point {i+1}")
                    return self.vehicle
                logger.warning(f"Fallback spawn attempt {i+1} failed")

            # 4. FINAL FAILURE HANDLING
            logger.error(f"CRITICAL: Failed to spawn {model_name} after all retries.")
            return None # DO NOT crash with RuntimeError

        except Exception as e:
            logger.error(f"Error in spawn_vehicle: {e}")
            return None

    def apply_control(self, steering, throttle, brake):
        """Applies steer, throttle, and brake via the controller."""
        if self.controller:
            self.controller.execute_action([steering, throttle, brake])

    def get_vehicle_state(self):
        """Returns the current transform and velocity of the vehicle."""
        if self.vehicle:
            transform = self.vehicle.get_transform()
            velocity = self.vehicle.get_velocity()
            return transform, velocity
        return None, None

    def reset_vehicle(self, spawn_point=None):
        """Destroys current vehicle and spawns a new one."""
        self.destroy_vehicle()
        return self.spawn_vehicle(spawn_point=spawn_point)

    def follow_spectator(self):
        """Moves the spectator camera to follow the vehicle."""
        if self.vehicle:
            spectator = self.world.get_spectator()
            transform = self.vehicle.get_transform()
            # Position offset: 10 meters back, 5 meters up
            offset = transform.get_forward_vector() * -10 + carla.Vector3D(0, 0, 5)
            location = transform.location + offset
            rotation = carla.Rotation(pitch=-20, yaw=transform.rotation.yaw, roll=0)
            spectator.set_transform(carla.Transform(location, rotation))

    def destroy_vehicle(self):
        """
        Safely destroys the vehicle actor and flushes CARLA world state.
        Prevents ghost actors and collision persistence.
        """
        try:
            if self.vehicle is not None:
                if self.vehicle.is_alive:
                    # Disable autopilot before destroy
                    self.vehicle.set_autopilot(False)

                    # Destroy sensors first
                    if self.sensor_manager:
                        self.sensor_manager.destroy_all()
                        self.sensor_manager = None

                    # Destroy actor
                    self.vehicle.destroy()

                # Clear local references
                self.vehicle = None
                self.controller = None

                # HARD world flush to ensure physics + actor removal complete
                for _ in range(5):
                    self.world.tick()

                logger.info("Vehicle destroyed and world flushed safely.")

        except Exception as e:
            logger.error(f"Error during destroy_vehicle: {e}")
