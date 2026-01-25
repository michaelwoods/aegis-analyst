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
                "model": "llava:7b",
                "fallback_model": "moondream"
            },
            "home_assistant": {
                "url": "http://test-ha:8123",
                "token": "test-token",
                "sensor_entity": "sensor.test_digest"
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
        self.assertEqual(config.ollama.fallback_model, "moondream")
        self.assertEqual(config.system.batch_limit, 10)

if __name__ == '__main__':
    unittest.main()
