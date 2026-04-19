import yaml
import os
import sys

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from rl_agent.inference import InferenceEngine
from routes.route_manager import RouteManager
from scenario.scenario_builder import ScenarioBuilder

def main():
    # 1. Load config
    with open('config/config.yaml', 'r') as f:
        config = yaml.safe_load(f)

    # 2. Select Route
    # We must ensure world is Town04 (handled by InferenceEngine/__init__)
    # AUTOMATIC MODEL DETECTION
    model_dir = "models"
    available_models = [f for f in os.listdir(model_dir) if f.endswith(".zip")]
    
    if not available_models:
        print(f"Error: No trained models found in {model_dir}")
        return

    selected_model = available_models[0]
    model_path = os.path.join(model_dir, selected_model[:-4])
    print(f"Detected model: {selected_model}")
    
    # Initialize Engine (will connect to CARLA and load map)
    engine = InferenceEngine(model_path, config)
    
    # Get structured route from RouteManager
    route_data = RouteManager.get_route(engine.world.get_map(), "long_highway")

    # 3. Build Scenario
    scenario = ScenarioBuilder(
        engine=engine,
        route_data=route_data,
        weather='rain',
        npc=True,
        traffic=False
    )
    
    # 4. Apply Scenario
    scenario.apply()

    # 5. Run Inference
    print("Starting Inference for Highway Rain Scenario...")
    engine.run_loop()

if __name__ == "__main__":
    main()
