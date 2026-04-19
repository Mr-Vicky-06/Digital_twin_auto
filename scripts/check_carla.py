import carla
import yaml
import sys

def check_connection():
    try:
        with open('config/config.yaml', 'r') as f:
            config = yaml.safe_load(f)
        
        host = config['carla']['host']
        port = config['carla']['port']
        timeout = config['carla']['timeout']
        
        print(f"Attempting to connect to CARLA server at {host}:{port}...")
        client = carla.Client(host, port)
        client.set_timeout(timeout)
        
        world = client.get_world()
        print(f"Successfully connected! Current Map: {world.get_map().name}")
        return True
    except Exception as e:
        print(f"Error connecting to CARLA: {e}")
        print("\nMake sure the CARLA simulator is running and the host/port in config.yaml are correct.")
        return False

if __name__ == "__main__":
    if check_connection():
        sys.exit(0)
    else:
        sys.exit(1)
