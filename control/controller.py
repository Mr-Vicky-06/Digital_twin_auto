import carla
import numpy as np

class VehicleController:
    def __init__(self, vehicle):
        self.vehicle = vehicle

    def execute_action(self, action):
        """
        Converts PPO output action into CARLA control command and applies it.
        Action expected: [steering, throttle, brake]
        """
        steering, throttle, brake = action
        
        control = carla.VehicleControl()
        # Normalize and clip values for safety
        control.steer = float(np.clip(steering, -1.0, 1.0))
        control.throttle = float(np.clip(throttle, 0.0, 1.0))
        control.brake = float(np.clip(brake, 0.0, 1.0))
        
        if self.vehicle:
            self.vehicle.apply_control(control)
            
        return control
