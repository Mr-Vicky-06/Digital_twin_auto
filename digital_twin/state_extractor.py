import numpy as np
import carla
import math
import weakref
from carla_env.sensor_manager import SensorManager

class DigitalTwinStateExtractor:
    def __init__(self, vehicle, world):
        self.vehicle = vehicle
        self.world = world
        self.map = world.get_map()
        self.sensor_manager = SensorManager(world, vehicle)
        self.collision_flag = False
        self.collision_intensity = 0.0
        self._setup_sensors()

    def _setup_sensors(self):
        # Setup collision sensor with a weak reference to self
        weak_self = weakref.ref(self)
        self.sensor_manager.add_sensor(
            'sensor.other.collision', 
            callback=lambda event: DigitalTwinStateExtractor._on_collision(weak_self, event)
        )

    @staticmethod
    def _on_collision(weak_state_extractor, event):
        state_extractor = weak_state_extractor()
        if state_extractor:
            impulse = event.normal_impulse
            intensity = math.sqrt(
                impulse.x**2 + impulse.y**2 + impulse.z**2
            )

            # Store maximum impulse for this frame only
            state_extractor.collision_intensity = max(
                state_extractor.collision_intensity,
                intensity
            )

            state_extractor.collision_flag = True

    def get_vehicle_position(self):
        """Returns the x, y position of the vehicle."""
        location = self.vehicle.get_transform().location
        return location.x, location.y

    def get_velocity(self):
        """Returns the scalar velocity of the vehicle."""
        v = self.vehicle.get_velocity()
        return math.sqrt(v.x**2 + v.y**2 + v.z**2)

    def get_lane_offset(self):
        """Returns the signed distance from the center of the current lane."""
        location = self.vehicle.get_transform().location
        waypoint = self.map.get_waypoint(location)
        lane_transform = waypoint.transform
        
        # Vector from lane center to vehicle
        v_to_l = location - lane_transform.location
        # Lane forward vector
        lane_fwd = lane_transform.get_forward_vector()
        # Lane right vector (assuming CARLA Z is up)
        lane_right = carla.Vector3D(x=-lane_fwd.y, y=lane_fwd.x, z=0.0)
        
        # Dot product to get signed distance
        signed_offset = v_to_l.x * lane_right.x + v_to_l.y * lane_right.y
        return signed_offset

    def get_heading_angle(self):
        """Returns the heading angle relative to the lane forward vector (in degrees)."""
        v_transform = self.vehicle.get_transform()
        v_yaw = v_transform.rotation.yaw
        
        waypoint = self.map.get_waypoint(v_transform.location)
        w_yaw = waypoint.transform.rotation.yaw
        
        # Relative heading
        heading_diff = v_yaw - w_yaw
        # Normalize to [-180, 180]
        while heading_diff > 180: heading_diff -= 360
        while heading_diff < -180: heading_diff += 360
        return heading_diff

    def get_collision_state(self):
        """Returns 1.0 if a collision occurred, else 0.0."""
        return float(self.collision_flag)

    def reset_collision(self):
        self.collision_flag = False
        self.collision_intensity = 0.0

    def get_state(self):
        """Returns the full state vector as a numpy array."""
        x, y = self.get_vehicle_position()
        v = self.get_velocity()
        offset = self.get_lane_offset()
        heading = self.get_heading_angle()

        collision = float(self.collision_flag)

        # One-step collision event reset
        self.collision_flag = False
        self.collision_intensity = 0.0

        state = [x, y, v, offset, heading, collision]
        return np.array(state, dtype=np.float32)

    def cleanup(self):
        self.sensor_manager.destroy_all()
        self.collision_flag = False
        self.collision_intensity = 0.0
