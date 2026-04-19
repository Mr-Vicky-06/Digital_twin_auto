import carla
import weakref
import logging

logger = logging.getLogger(__name__)

class SensorManager:
    """
    Lifecycle-safe manager for CARLA sensors.
    Uses weakref to prevent memory leaks and actor ghosting.
    """
    def __init__(self, world, vehicle):
        self.world = world
        self.vehicle = vehicle
        self.sensors = []
        self.latest_data = {
            "camera": None,
            "lidar": None,
            "radar": None,
            "ultrasonic": None,
            "collision": False
        }

    # =====================================================
    # SENSOR ATTACHMENT
    # =====================================================

    def attach_camera(self):
        """Attaches an RGB camera at (x=1.5, z=2.4)."""
        blueprint = self.world.get_blueprint_library().find("sensor.camera.rgb")
        blueprint.set_attribute("image_size_x", "640")
        blueprint.set_attribute("image_size_y", "480")
        blueprint.set_attribute("fov", "100")

        transform = carla.Transform(carla.Location(x=1.5, z=2.4))
        camera = self.world.spawn_actor(blueprint, transform, attach_to=self.vehicle)
        
        weak_self = weakref.ref(self)
        camera.listen(lambda image: SensorManager._camera_callback(weak_self, image))
        self.sensors.append(camera)

    def attach_lidar(self):
        """Attaches a Ray Cast LiDAR with 32 channels."""
        blueprint = self.world.get_blueprint_library().find("sensor.lidar.ray_cast")
        blueprint.set_attribute("range", "50")
        blueprint.set_attribute("rotation_frequency", "10")
        blueprint.set_attribute("channels", "32")
        blueprint.set_attribute("points_per_second", "56000")

        transform = carla.Transform(carla.Location(z=2.5))
        lidar = self.world.spawn_actor(blueprint, transform, attach_to=self.vehicle)
        
        weak_self = weakref.ref(self)
        lidar.listen(lambda data: SensorManager._lidar_callback(weak_self, data))
        self.sensors.append(lidar)

    def attach_radar(self):
        """Attaches a Radar sensor at (x=2.0, z=1.0)."""
        blueprint = self.world.get_blueprint_library().find("sensor.other.radar")
        transform = carla.Transform(carla.Location(x=2.0, z=1.0))
        radar = self.world.spawn_actor(blueprint, transform, attach_to=self.vehicle)
        
        weak_self = weakref.ref(self)
        radar.listen(lambda data: SensorManager._radar_callback(weak_self, data))
        self.sensors.append(radar)

    def attach_ultrasonic(self):
        """Attaches an Obstacle sensor at (x=2.0, z=0.5)."""
        blueprint = self.world.get_blueprint_library().find("sensor.other.obstacle")
        blueprint.set_attribute("distance", "5.0")
        
        transform = carla.Transform(carla.Location(x=2.0, z=0.5))
        ultrasonic = self.world.spawn_actor(blueprint, transform, attach_to=self.vehicle)
        
        weak_self = weakref.ref(self)
        ultrasonic.listen(lambda data: SensorManager._ultrasonic_callback(weak_self, data))
        self.sensors.append(ultrasonic)

    def attach_collision(self):
        """Attaches a Collision sensor."""
        blueprint = self.world.get_blueprint_library().find("sensor.other.collision")
        collision = self.world.spawn_actor(blueprint, carla.Transform(), attach_to=self.vehicle)
        
        weak_self = weakref.ref(self)
        collision.listen(lambda event: SensorManager._collision_callback(weak_self, event))
        self.sensors.append(collision)

    def attach_all(self):
        """Initializes and attaches full perception stack."""
        self.attach_camera()
        self.attach_lidar()
        self.attach_radar()
        self.attach_ultrasonic()
        self.attach_collision()

    # =====================================================
    # CALLBACKS (Static & Weakref Safe)
    # =====================================================

    @staticmethod
    def _camera_callback(weak_self, image):
        self = weak_self()
        if self: self.latest_data["camera"] = image

    @staticmethod
    def _lidar_callback(weak_self, data):
        self = weak_self()
        if self: self.latest_data["lidar"] = data

    @staticmethod
    def _radar_callback(weak_self, data):
        self = weak_self()
        if self: self.latest_data["radar"] = data

    @staticmethod
    def _ultrasonic_callback(weak_self, data):
        self = weak_self()
        if self: self.latest_data["ultrasonic"] = data

    @staticmethod
    def _collision_callback(weak_self, event):
        self = weak_self()
        if self: self.latest_data["collision"] = True

    # =====================================================
    # DATA RETRIEVAL
    # =====================================================

    def get_min_obstacle_distance(self):
        """Returns distance to nearest obstacle found by ultrasonic sensor."""
        if self.latest_data["ultrasonic"]:
            return float(self.latest_data["ultrasonic"].distance)
        return 100.0

    def get_collision_flag(self):
        """Returns True if collision happened since last read, then resets."""
        flag = self.latest_data["collision"]
        self.latest_data["collision"] = False
        return float(flag)

    # =====================================================
    # CLEANUP
    # =====================================================

    def destroy_all(self):
        """Safely stops and destroys all sensor actors."""
        for sensor in self.sensors:
            if sensor.is_alive:
                sensor.stop()
                sensor.destroy()
        self.sensors.clear()
        self.latest_data = {k: None if k != "collision" else False for k in self.latest_data}
        logger.info("All sensors destroyed safely.")
