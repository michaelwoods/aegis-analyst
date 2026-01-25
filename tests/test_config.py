import unittest
import os
import yaml
from nvr_agent.config import load_config, AppConfig

class TestConfig(unittest.TestCase):
    def setUp(self):
        self.test_config_path = "test_config.yaml"
        self.config_data = {
            "frigate": {
                "url": "http://test-frigate:5000",
                "cameras": ["cam1"],
                "zones": ["zone1"]
            },
            "ollama": {
                "url": "http://test-ollama:11434",
                "vision_model": "llava:7b",
                "text_model": "llama3",
                "fallback_model": "moondream"
            },
            "mqtt": {
                "broker": "test-broker",
                "port": 1883,
                "username": "user",
                "password": "pass"
            },
            "home_assistant": {
                "url": "http://test-ha:8123",
                "token": "test-token",
                "context_entities": ["binary_sensor.door"]
            },
            "system": {
                "max_catchup_hours": 24,
                "batch_limit": 10
            }
        }
        with open(self.test_config_path, "w") as f:
            yaml.dump(self.config_data, f)

    def tearDown(self):
        if os.path.exists(self.test_config_path):
            os.remove(self.test_config_path)

    def test_load_config(self):
        config = load_config(self.test_config_path)
        self.assertIsInstance(config, AppConfig)
        self.assertEqual(config.frigate.url, "http://test-frigate:5000")
        self.assertEqual(config.mqtt.broker, "test-broker")
        self.assertEqual(config.system.batch_limit, 10)

if __name__ == '__main__':
    unittest.main()