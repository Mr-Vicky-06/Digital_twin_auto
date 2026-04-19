import carla

def apply_rain(world):
    """Applies moderate rain parameters."""
    weather = world.get_weather()
    weather.precipitation = 40.0
    weather.precipitation_deposits = 50.0
    weather.wetness = 50.0
    weather.cloudiness = 80.0
    world.set_weather(weather)
    print("Scenario: Applied moderate rain.")

def apply_fog(world):
    """Applies moderate fog parameters."""
    weather = world.get_weather()
    weather.fog_density = 30.0
    weather.fog_distance = 15.0
    weather.cloudiness = 90.0
    world.set_weather(weather)
    print("Scenario: Applied moderate fog.")
