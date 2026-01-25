import unittest
from unittest.mock import patch, Mock
import json
from aegis_analyst.publisher import MqttPublisher
from aegis_analyst.config import MqttConfig

class TestPublisher(unittest.TestCase):
    def setUp(self):
        self.config = MqttConfig(
            broker="mock-broker",
            port=1883,
            username="user",
            password="password",
            topic_prefix="aegis_test"
        )

    @patch('aegis_analyst.publisher.mqtt.Client')
    def test_connect_and_discovery(self, mock_client_cls):
        mock_client = Mock()
        mock_client_cls.return_value = mock_client
        
        MqttPublisher(self.config)
        
        # Check connection
        mock_client.username_pw_set.assert_called_with("user", "password")
        mock_client.connect.assert_called_with("mock-broker", 1883, 60)
        
        # Check Discovery for Status
        status_topic = "homeassistant/sensor/aegis_analyst/status/config"
        mock_client.publish.assert_any_call(status_topic, unittest.mock.ANY, retain=True)

    @patch('aegis_analyst.publisher.mqtt.Client')
    def test_publish_run(self, mock_client_cls):
        mock_client = Mock()
        mock_client_cls.return_value = mock_client
        
        publisher = MqttPublisher(self.config)
        
        report = "Report content"
        stats = {"person": 5, "car": 2}
        publisher.publish_run(report, stats, 10)
        
        # Check Availability
        mock_client.publish.assert_any_call("aegis_test/status", "online", retain=True)
        
        # Check Report Attributes
        mock_client.publish.assert_any_call(
            "aegis_test/daily_security_report/attributes", 
            json.dumps({"content": "Report content"}), 
            retain=True
        )
        
        # Check Statistics State
        mock_client.publish.assert_any_call("aegis_test/person_count/state", "5", retain=True)
        mock_client.publish.assert_any_call("aegis_test/car_count/state", "2", retain=True)
        
        # Check Dynamic Discovery for person (should happen once)
        person_discovery = "homeassistant/sensor/aegis_analyst/person_count/config"
        mock_client.publish.assert_any_call(person_discovery, unittest.mock.ANY, retain=True)

if __name__ == '__main__':
    unittest.main()