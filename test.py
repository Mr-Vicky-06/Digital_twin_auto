import carla
import time
import sys

# PART 2 — DEFINE FIXED START & GOAL (Town04)
START_LOCATION = carla.Location(x=393.1, y=-228.1, z=0.3)
START_ROTATION = carla.Rotation(pitch=0.0, yaw=90.6, roll=0.0)
GOAL_LOCATION = carla.Location(x=-515.2, y=241.0, z=0.3)

def main():
    client = None
    world = None
    original_settings = None
    vehicle = None

    try:
        # PART 1 — CONNECT TO CARLA
        print("Connecting to CARLA at 127.0.0.1:2000...")
        client = carla.Client('127.0.0.1', 2000)
        client.set_timeout(20.0)
        world = client.get_world()

        # Check and load Town04 if needed
        current_map = world.get_map().name.split('/')[-1]
        if "Town04" not in current_map:
            print("Loading Town04 for long route validation...")
            world = client.load_world("Town04")
            print("Town04 loaded.")

        # Store original world settings
        original_settings = world.get_settings()
        
        # Enable synchronous mode
        settings = world.get_settings()
        settings.synchronous_mode = True
        settings.fixed_delta_seconds = 0.1
        world.apply_settings(settings)
        print("Synchronous mode enabled with delta seconds = 0.1")

        # PART 3 — SPAWN VEHICLE
        blueprint_library = world.get_blueprint_library()
        bp = blueprint_library.find('vehicle.tesla.model3')
        spawn_point = carla.Transform(START_LOCATION, START_ROTATION)

        spawn_success = False
        for i in range(3):
            print(f"Attempting to spawn vehicle (Attempt {i+1}/3)...")
            vehicle = world.try_spawn_actor(bp, spawn_point)
            if vehicle is not None:
                spawn_success = True
                print("Vehicle spawned successfully.")
                break
            time.sleep(1)

        if not spawn_success:
            raise RuntimeError("Failed to spawn vehicle after 3 attempts.")

        # Tick to initialize vehicle position in sync mode
        world.tick()

        # PART 4 — BASIC FORWARD DRIVE
        control = carla.VehicleControl(
            throttle=0.4,
            steer=0.0,
            brake=0.0,
            hand_brake=False,
            reverse=False
        )
        print("Starting forward drive (throttle=0.4)")

        # PART 5 — DISTANCE MONITORING & PART 6 — SAFETY STOP
        import math
        steps = 0
        while steps < 5000:
            # 1) ENSURE world.tick() IS CALLED EVERY LOOP
            world.tick()
            steps += 1

            # 2) APPLY VEHICLE CONTROL EVERY TICK
            vehicle.apply_control(control)

            # 4) MOVE SPECTATOR TO FOLLOW VEHICLE
            spectator = world.get_spectator()
            transform = vehicle.get_transform()
            spectator.set_transform(
                carla.Transform(
                    transform.location + carla.Location(z=20),
                    carla.Rotation(pitch=-90)
                )
            )

            vehicle_location = vehicle.get_location()
            distance_to_goal = vehicle_location.distance(GOAL_LOCATION)

            if steps % 10 == 0:
                # 5) PRINT VEHICLE SPEED FOR DEBUGGING
                v = vehicle.get_velocity()
                speed = 3.6 * math.sqrt(v.x**2 + v.y**2 + v.z**2)
                print(f"Step {steps}: Distance = {distance_to_goal:.2f}m, Speed = {speed:.2f} km/h")

            if distance_to_goal < 2.0:
                print("GOAL REACHED")
                # stop vehicle
                vehicle.apply_control(carla.VehicleControl(throttle=0.0, brake=1.0))
                break

        if steps >= 500:
            print("TIMEOUT — STOPPING")
            vehicle.apply_control(carla.VehicleControl(throttle=0.0, brake=1.0))

    except Exception as e:
        print(f"Error: {e}")
    finally:
        # PART 7 — CLEAN SHUTDOWN
        print("Cleaning up...")
        if vehicle is not None:
            vehicle.apply_control(carla.VehicleControl(throttle=0.0, brake=1.0))
            vehicle.destroy()
            print("Vehicle destroyed.")

        if world is not None and original_settings is not None:
            world.apply_settings(original_settings)
            print("Original world settings restored.")
        
        print("Exiting cleanly.")

if __name__ == "__main__":
    main()
