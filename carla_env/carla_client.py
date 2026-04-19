import carla
import logging
import random
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CarlaClient:
    def __init__(self, host='127.0.0.1', port=2000, timeout=20.0):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.client = None
        self.world = None
        self.map = None
        self.blueprint_library = None
        self.vehicle = None
        self.connect()

    def connect(self):
        """Connects to the CARLA server."""
        try:
            logger.info(f"Connecting to CARLA server at {self.host}:{self.port}...")
            self.client = carla.Client(self.host, self.port)
            self.client.set_timeout(self.timeout)
            
            # Version Validation
            client_v = self.client.get_client_version()
            server_v = self.client.get_server_version()
            logger.info(f"CARLA Client Version: {client_v}")
            logger.info(f"CARLA Server Version: {server_v}")

            if client_v != server_v:
                error_msg = f"CARLA version mismatch: Client {client_v} != Server {server_v}. Install matching version (0.9.12)."
                logger.error(error_msg)
                raise RuntimeError(error_msg)

            self.world = self.client.get_world()
            self.map = self.world.get_map()
            self.blueprint_library = self.world.get_blueprint_library()
            logger.info("Successfully connected to CARLA.")
            
            # Enable synchronous mode by default as per common RL practices
            self.set_synchronous_mode(True)
        except Exception as e:
            logger.error(f"Failed to connect to CARLA server: {e}")
            raise

    def set_synchronous_mode(self, sync=True, delta_seconds=0.1):
        """Sets the world to synchronous or asynchronous mode."""
        if self.world:
            settings = self.world.get_settings()
            settings.synchronous_mode = sync
            settings.fixed_delta_seconds = delta_seconds if sync else None
            self.world.apply_settings(settings)
            logger.info(f"Synchronous mode set to: {sync} with delta_seconds: {delta_seconds}")

    def get_world(self):
        """Returns the current world instance."""
        return self.world

    def get_blueprint_library(self):
        """Returns the current blueprint library."""
        return self.blueprint_library

    def spawn_vehicle(self, model_name="vehicle.tesla.model3", spawn_point=None):
        """Spawns a vehicle in the world."""
        try:
            blueprint = self.blueprint_library.find(model_name)
            if spawn_point is None:
                spawn_points = self.map.get_spawn_points()
                spawn_point = random.choice(spawn_points) if spawn_points else carla.Transform()
            
            self.vehicle = self.world.try_spawn_actor(blueprint, spawn_point)
            if self.vehicle:
                logger.info(f"Spawned vehicle: {model_name} at {spawn_point.location}")
                return self.vehicle
            else:
                logger.warning(f"Failed to spawn vehicle: {model_name} at {spawn_point.location}")
        except Exception as e:
            logger.error(f"Error spawning vehicle: {e}")
        return None

    def reset_vehicle(self):
        """Resets the vehicle to a new random spawn point."""
        self.destroy_vehicle()
        return self.spawn_vehicle()

    def destroy_vehicle(self):
        """Destroys the current vehicle actor."""
        if self.vehicle:
            self.vehicle.destroy()
            logger.info("Vehicle destroyed.")
            self.vehicle = None

    def cleanup(self):
        """Cleans up the environment settings."""
        if self.world:
            self.set_synchronous_mode(False)
        self.destroy_vehicle()
