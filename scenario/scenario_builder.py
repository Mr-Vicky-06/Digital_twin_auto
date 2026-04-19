import carla
from .weather import apply_rain, apply_fog
from .npc import spawn_npc, clear_npc
from .traffic import spawn_dense_traffic

class ScenarioBuilder:
    def __init__(self, engine, route_data, 
                 weather=None, 
                 npc=False, 
                 traffic=False):
        """
        Orchestrates scenario parameters on top of an existing InferenceEngine.
        
        :param engine: Instance of InferenceEngine (containing world, vehicle_manager, etc.)
        :param route_data: Dictionary from RouteManager.get_route()
        :param weather: 'rain' or 'fog' or None
        :param npc: Boolean to spawn standard NPCs
        :param traffic: Boolean for dense traffic
        """
        self.engine = engine
        self.world = engine.world
        self.client = engine.client
        self.route_data = route_data
        self.weather_type = weather
        self.npc_enabled = npc
        self.traffic_enabled = traffic

    def apply(self):
        """Applies scenario overrides and prints summary."""
        print("\n" + "="*40)
        print("BUILDING SCENARIO")
        print("-" * 40)
        
        # 1) Override engine spawn transform
        # The engine will pick this up in its reset() if we've modified its 
        # internal route_override attribute (to be added in next step).
        self.engine.route_override = self.route_data
        print(f"Scenario: Route selected (Length: {self.route_data['route_length']:.2f}m)")

        # 2) Apply weather
        if self.weather_type == 'rain':
            apply_rain(self.world)
        elif self.weather_type == 'fog':
            apply_fog(self.world)
        else:
            print("Scenario: Weather set to Clear.")

        # 3) Clear existing NPCs first to be safe
        clear_npc(self.world, self.client)

        # 4) Spawn NPC / Traffic
        if self.traffic_enabled:
            spawn_dense_traffic(self.world, self.client)
        elif self.npc_enabled:
            spawn_npc(self.world, self.client)

        print("="*40 + "\n")
