import os
import csv
import time
import logging
from torch.utils.tensorboard import SummaryWriter

logger = logging.getLogger(__name__)

class MetricsLogger:
    def __init__(self, log_dir="logs/", tb_log_dir="./tensorboard/"):
        self.log_dir = log_dir
        self.tb_log_dir = tb_log_dir
        
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
            
        # CSV initialization
        self.csv_file = os.path.join(log_dir, f"metrics_{int(time.time())}.csv")
        self.csv_headers = ["episode", "reward", "length", "collisions", "success"]
        with open(self.csv_file, mode='w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(self.csv_headers)
            
        # TensorBoard initialization
        self.writer = SummaryWriter(log_dir=tb_log_dir)
        
        # Internal state
        self.episode_count = 0

    def log_episode(self, reward, length, collision_count, success):
        """Logs metrics at the end of an episode."""
        self.episode_count += 1
        success_flag = 1.0 if success else 0.0
        
        # 1. Log to Console
        print(f"\n--- Episode {self.episode_count} Summary ---")
        print(f"Reward: {reward:.2f}")
        print(f"Length: {length}")
        print(f"Collisions: {collision_count}")
        print(f"Success: {success}")
        print("---------------------------\n")
        
        # 2. Log to CSV
        with open(self.csv_file, mode='a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([self.episode_count, reward, length, collision_count, success_flag])
            
        # 3. Log to TensorBoard
        self.writer.add_scalar("Episode/Reward", reward, self.episode_count)
        self.writer.add_scalar("Episode/Length", length, self.episode_count)
        self.writer.add_scalar("Episode/Collisions", collision_count, self.episode_count)
        self.writer.add_scalar("Episode/SuccessRate", success_flag, self.episode_count)
        
        self.writer.flush()

    def close(self):
        """Closes the TensorBoard writer."""
        self.writer.close()
