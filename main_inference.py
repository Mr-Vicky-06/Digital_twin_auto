import yaml
import logging
import os
from rl_agent.inference import InferenceEngine

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    # Load configuration
    logger.info("Loading configuration...")
    try:
        with open('config/config.yaml', 'r') as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        logger.error("Configuration file not found. Please ensure config/config.yaml exists.")
        return

    # Automatic Model Detection
    model_dir = "models"
    available_models = [f for f in os.listdir(model_dir) if f.endswith(".zip")]
    
    if not available_models:
        logger.error(f"No trained models found in {model_dir} directory.")
        raise RuntimeError("No trained model found. Please train a model or provide one in models/.")
    
    # Select first model and strip .zip for SB3 compatibility
    selected_model = available_models[0]
    model_path = os.path.join(model_dir, selected_model[:-4])
    logger.info(f"Automatically detected model: {selected_model}")

    logger.info("Initializing Inference Pipeline...")

    try:
        # 1. Load trained model & Initialize Environment
        engine = InferenceEngine(model_path, config)

        # 2. Run inference loop (Autonomous Driving)
        engine.run_loop()

    except Exception as e:
        logger.error(f"Inference failed: {e}")

if __name__ == "__main__":
    main()
