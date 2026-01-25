import unittest
from unittest.mock import patch, Mock
import json
from nvr_agent.publisher import MqttPublisher
from nvr_agent.config import MqttConfig

class TestPublisher(unittest.TestCase):
    def setUp(self):
        self.config = MqttConfig(
            broker="mock-broker",
            port=1883,
            username="user",
            password="password",
            topic_prefix="nvr_test"
        )

    @patch('nvr_agent.publisher.mqtt.Client')
    def test_connect_and_discovery(self, mock_client_cls):
        mock_client = Mock()
        mock_client_cls.return_value = mock_client
        
        publisher = MqttPublisher(self.config)
        
        # Check connection
        mock_client.username_pw_set.assert_called_with("user", "password")
        mock_client.connect.assert_called_with("mock-broker", 1883, 60)
        mock_client.loop_start.assert_called_once()
        
        # Check Discovery Publish
        expected_topic = "homeassistant/sensor/nvr_agent/digest/config"
        mock_client.publish.assert_any_call(
            expected_topic,
            json.dumps({
                "name": "NVR AI Digest",
                "state_topic": "nvr_test/digest/state",
                "json_attributes_topic": "nvr_test/digest/attributes",
                "unique_id": "nvr_agent_digest",
                "icon": "mdi:cctv-off",
                "device": {
                    "identifiers": ["nvr_agent_service"],
                    "name": "NVR AI Agent",
                    "model": "Frigate LLM Bridge",
                    "manufacturer": "NVR Agent",
                    "sw_version": "1.0.0"
                }
            }),
            retain=True
        )

    @patch('nvr_agent.publisher.mqtt.Client')
    def test_publish_update(self, mock_client_cls):
        mock_client = Mock()
        mock_client_cls.return_value = mock_client
        
        publisher = MqttPublisher(self.config)
        
        attributes = {"events_count": 5}
        publisher.publish("Active", attributes)
        
        # Check State Publish
        mock_client.publish.assert_any_call(
            "nvr_test/digest/state",
            "Active",
            retain=True
        )
        
        # Check Attributes Publish
        mock_client.publish.assert_any_call(
            "nvr_test/digest/attributes",
            json.dumps(attributes),
            retain=True
        )

if __name__ == '__main__':
    unittest.main()