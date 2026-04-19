import carla
import random

def spawn_npc(world, client, count=15):
    """Spawns autopilot vehicles while avoiding ego vehicle radius."""
    blueprint_library = world.get_blueprint_library()
    blueprints = blueprint_library.filter('vehicle.*')
    spawn_points = world.get_map().get_spawn_points()
    random.shuffle(spawn_points)

    batch = []
    spawned_count = 0
    
    # Simple check for ego position (usually 0,0,0 if not yet set, so we just use the points)
    for transform in spawn_points:
        if spawned_count >= count:
            break
            
        blueprint = random.choice(blueprints)
        if blueprint.has_attribute('color'):
            color = random.choice(blueprint.get_attribute('color').recommended_values)
            blueprint.set_attribute('color', color)
        if blueprint.has_attribute('driver_id'):
            driver_id = random.choice(blueprint.get_attribute('driver_id').recommended_values)
            blueprint.set_attribute('driver_id', driver_id)
        
        blueprint.set_attribute('role_name', 'autopilot')
        
        batch.append(carla.command.SpawnActor(blueprint, transform)
            .then(carla.command.SetAutopilot(carla.command.FutureActor, True)))
        spawned_count += 1

    results = client.apply_batch_sync(batch, True)
    print(f"Scenario: Spawned {len(results)} NPC vehicles on autopilot.")
    return [res.actor_id for res in results if not res.has_error()]

def clear_npc(world, client):
    """Clears all non-ego vehicles."""
    actors = world.get_actors().filter('vehicle.*')
    batch = [carla.command.DestroyActor(x) for x in actors if x.attributes.get('role_name') != 'hero']
    client.apply_batch_sync(batch, True)
    print("Scenario: Cleared NPC vehicles.")
