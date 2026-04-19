import time
import logging
import os
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
from .gym_env import CarlaGymEnv

logger = logging.getLogger(__name__)

class InferenceEngine:
    def __init__(self, model_path, config, route_override=None):
        self.config = config
        self.route_override = route_override
        
        # Phase 1: Stability Layer - Load Normalization stats
        base_env = CarlaGymEnv(config, route_override=route_override)
        self.base_env = base_env # Expose base_env for ScenarioBuilder access
        self.env = DummyVecEnv([lambda: base_env])
        
        stats_path = os.path.join(os.path.dirname(model_path), "vec_normalize.pkl")
        if os.path.exists(stats_path):
            logger.info(f"Loading normalization stats from {stats_path}")
            self.env = VecNormalize.load(stats_path, self.env)
            # Disable reward normalization during inference
            self.env.norm_reward = False
            # Ensure observations are still normalized
            self.env.training = False
        else:
            logger.warning("No normalization stats found. Proceeding with raw environment.")
        
        self.model_path = model_path
        
        # SPACE VALIDATION
        print("\n" + "-"*40)
        print("ENVIRONMENT SPACE VALIDATION")
        print(f"Observation Space: {self.env.observation_space}")
        print(f"Action Space:      {self.env.action_space}")
        print("-" * 40 + "\n")

        self.model = self.load_model(model_path)

    @property
    def world(self):
        """Exposes the CARLA world from the base environment."""
        return self.base_env.world

    @property
    def client(self):
        """Exposes the CARLA client from the base environment."""
        return self.base_env.carla_client.client

    def load_model(self, path):
        """Loads the trained PPO model."""
        try:
            logger.info(f"Loading model from {path}...")
            return PPO.load(path, env=self.env)
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise

    def run_loop(self):
        """Runs the autonomous driving inference loop with stability and limits."""
        logger.info("Starting autonomous driving inference loop (Limited to 5 episodes).")
        max_steps = 3000
        
        try:
            for episode in range(5):
                logger.info(f"Starting Episode {episode + 1}/5")
                
                try:
                    obs = self.env.reset()
                except Exception as e:
                    logger.warning(f"Reset failed in episode {episode + 1}: {e}")
                    break # Break inference loop safely
                
                done = False
                step_count = 0
                
                while not (done or (isinstance(done, np.ndarray) and done.all())):
                    if step_count >= max_steps:
                        logger.info(f"Episode {episode + 1} reached max steps ({max_steps})")
                        break
                        
                    # 1. state -> model.predict()
                    action, _states = self.model.predict(obs, deterministic=True)
                    
                    # 2. action -> apply control
                    try:
                        obs, reward, done, info = self.env.step(action)
                    except Exception as e:
                        logger.error(f"Runtime error during step: {e}")
                        break # Break inner loop
                        
                    step_count += 1
                    
                logger.info(f"Episode {episode + 1} finished after {step_count} steps.")
                
        except KeyboardInterrupt:
            logger.info("Inference stopped by user.")
        except Exception as e:
            logger.error(f"Unexpected error in inference loop: {e}")
        finally:
            logger.info("Cleaning up environment...")
            self.env.close()

def run_inference(model_path, config):
    engine = InferenceEngine(model_path, config)
    engine.run_loop()
