import carla
from .npc import spawn_npc

def spawn_dense_traffic(world, client, count=40):
    """Spawns a larger number of autopilot vehicles for dense traffic scenarios."""
    print("Scenario: Building dense traffic...")
    return spawn_npc(world, client, count=count)
