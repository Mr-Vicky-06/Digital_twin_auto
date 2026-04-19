import yaml
import logging
from rl_agent.train import Trainer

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

    # 1. Pipeline Start
    logger.info("Initializing Training Pipeline...")

    try:
        # 2. Initialize Trainer (Handles CARLA Client and Gym Environment)
        logger.info("Step 1/4: Initializing CARLA Client and Gym Environment...")
        trainer = Trainer(config)

        # 3. Model Initialization
        logger.info("Step 2/4: PPO Model initialized within Trainer.")

        # 4. Train model
        logger.info("Step 3/4: Starting PPO Model Training...")
        trainer.train_model()

        # 5. Save Model
        logger.info("Step 4/4: Saving trained model...")
        trainer.save_model()

        logger.info("Pipeline completed successfully.")

    except Exception as e:
        logger.error(f"Pipeline failed: {e}")
    finally:
        # Cleanup
        if 'trainer' in locals():
            logger.info("Cleaning up environment...")
            trainer.env.close()

if __name__ == "__main__":
    main()
