import os
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
from .gym_env import CarlaGymEnv

class Trainer:
    def __init__(self, config):
        self.config = config
        # Phase 1: Stability Layer - Wrap environment with Normalization
        base_env = CarlaGymEnv(config)
        self.env = DummyVecEnv([lambda: base_env])
        self.env = VecNormalize(self.env, norm_obs=True, norm_reward=True)
        self.model = self.initialize_model()

    def initialize_model(self):
        """Initializes the PPO model with specific stabilization parameters."""
        model = PPO(
            "MlpPolicy",
            self.env,
            learning_rate=3e-4,
            n_steps=2048,
            batch_size=64,
            gamma=0.99,
            gae_lambda=0.95,
            clip_range=0.2,
            ent_coef=0.01,
            vf_coef=0.5,
            max_grad_norm=0.5,
            verbose=1,
            tensorboard_log="./tensorboard/"
        )
        return model

    def train_model(self, total_timesteps=None):
        """Trains the PPO model."""
        if total_timesteps is None:
            total_timesteps = self.config['training']['total_timesteps']
        
        print(f"Starting training for {total_timesteps} timesteps...")
        self.model.learn(total_timesteps=total_timesteps)
        print("Training complete.")

    def save_model(self, path=None):
        """Saves the trained model and normalization statistics."""
        if path is None:
            path = os.path.join(self.config['training']['model_dir'], "ppo_carla_model")
        
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.model.save(path)
        
        # Save VecNormalize statistics
        stats_path = os.path.join(os.path.dirname(path), "vec_normalize.pkl")
        self.env.save(stats_path)
        print(f"Model saved to {path}")
        print(f"Normalization stats saved to {stats_path}")

    def load_model(self, path):
        """Loads a PPO model from the specified path."""
        self.model = PPO.load(path, env=self.env)
        print(f"Model loaded from {path}")

def train_agent(config):
    """Legacy helper for main_train.py consistency."""
    trainer = Trainer(config)
    trainer.train_model()
    trainer.save_model()
