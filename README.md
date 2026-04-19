# 🏎️ Digital Twin Autonomous Driving (CARLA RL)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/downloads/)
[![CARLA 0.9.12](https://img.shields.io/badge/CARLA-0.9.12-orange.svg)](https://carla.org/)
[![Stable-Baselines3](https://img.shields.io/badge/SB3-Framework-green.svg)](https://stable-baselines3.readthedocs.io/en/master/)

![Project Hero](docs/images/hero.png)

## 🌟 Overview

This project implements a sophisticated **Digital Twin-based Reinforcement Learning** autonomous driving system. Leveraging the **CARLA Simulator (0.9.12)** and **Stable-Baselines3 (PPO)**, it creates an environment where an AI agent learns to navigate complex highway scenarios, manage traffic, and optimize driving performance in a high-fidelity virtual environment.

---

## 🚀 Key Features

- **Digital Twin Architecture**: Real-time synchronization between the simulation and the RL agent's state space.
- **PPO RL Agent**: Utilizes Proximal Policy Optimization for robust and stable learning.
- **Advanced State Extraction**: Includes position, velocity, signed lane offset, heading, and collision status.
- **Custom Reward Function**: Optimized for safety, speed, and lane centering.
- **Synchronous Mode**: Ensures deterministic behavior and high-performance training loops.
- **Rich Sensor Suite**: Integrated support for Camera, LiDAR, Radar, and Ultrasonic sensors.

---

## 🏗️ Architecture

```mermaid
graph TB
    subgraph Environment ["Virtual Environment (CARLA)"]
        World["<b>World Simulation</b><br/>Weather, Traffic, Laws"]
        Sensors["<b>Sensor Array</b><br/>LiDAR, RGB, IMU"]
    end

    subgraph Agent ["Digital Twin RL Agent"]
        State["<b>State Extractor</b><br/>Kinematics & Perception"]
        Policy["<b>PPO Policy</b><br/>Action Selection"]
        Reward["<b>Reward Engine</b><br/>Performance Analysis"]
    end

    subgraph Control ["Vehicle Control"]
        Actuators["<b>High-Level Control</b><br/>Steer, Throttle, Brake"]
    end

    World --> Sensors
    Sensors --> State
    State --> Policy
    Policy --> Actuators
    Actuators --> World
    World -- feedback --> Reward
    Reward -- optimization --> Policy

    classDef env fill:#f0f4ff,stroke:#5c7aff,stroke-width:2px,color:#00359e;
    classDef agent fill:#f5fff0,stroke:#66bb6a,stroke-width:2px,color:#1b5e20;
    classDef control fill:#fff8f0,stroke:#ffa726,stroke-width:2px,color:#e65100;
    
    class World,Sensors env;
    class State,Policy,Reward agent;
    class Actuators control;
```

---

## 🛠️ Installation & Setup

### 1. Prerequisites
- **CARLA 0.9.12**: Download from the [official website](https://carla.org/).
- **Conda/Python**: Python 3.8 or 3.9 recommended.

### 2. Setup Environment
```bash
# Clone the repository
git clone https://github.com/Mr-Vicky-06/Digital_twin_auto.git
cd Digital_twin_auto

# Install dependencies
pip install -r requirements.txt
```

### 3. Launch CARLA
Start the simulator in a separate terminal:
```bash
./CarlaUE4.sh -opengl # or CarlaUE4.exe on Windows
```

---

## 🏎️ Usage

### 🚆 Training the Agent
Kickstart the learning process using the PPO algorithm:
```bash
python main_train.py
```
*Progress is tracked in real-time. Checkpoints are saved in `models/`.*

### 🔍 Inference & Evaluation
Run the trained autonomous model in the simulation:
```bash
python main_inference.py
```

### 📊 Monitoring
Check performance metrics via TensorBoard:
```bash
tensorboard --logdir=tensorboard/
```

---

## ⚙️ Configuration
Fine-tune the system via `config/config.yaml`:
- **Server Settings**: Host/Port configuration.
- **Hyperparameters**: Learning rate, batch size, entropy.
- **Reward Weights**: Balance between speed, safety, and lane-keeping.

---

## 📄 License
This project is licensed under the **MIT License**. See the [LICENSE](LICENSE) file for details.

---

<p align="center">
  Developed with ❤️ for the future of Autonomous Driving.
</p>
