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
    @patch('aegis_analyst.publisher.MqttPublisher._load_cache', return_value=set())
    @patch('aegis_analyst.publisher.MqttPublisher._save_cache')
    def test_connect_and_discovery(self, mock_save, mock_load, mock_client_cls):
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
    @patch('aegis_analyst.publisher.MqttPublisher._load_cache', return_value=set())
    @patch('aegis_analyst.publisher.MqttPublisher._save_cache')
    def test_publish_run(self, mock_save, mock_load, mock_client_cls):
        mock_client = Mock()
        mock_client_cls.return_value = mock_client
        
        publisher = MqttPublisher(self.config)
        
        report = "Report content"
        global_stats = {"person": 5}
        camera_stats = {"front_door": {"person": 2}}
        publisher.publish_run(report, global_stats, camera_stats, 10)
        
        # Check Availability
        mock_client.publish.assert_any_call("aegis_test/status", "online", retain=True)
        
        # Check Global Statistics State
        mock_client.publish.assert_any_call("aegis_test/person_count/state", "5", retain=True)
        
        # Check Camera Statistics State
        mock_client.publish.assert_any_call("aegis_test/front_door_person_count/state", "2", retain=True)
        
        # Check Discovery for global person
        person_discovery = "homeassistant/sensor/aegis_analyst/person_count/config"
        mock_client.publish.assert_any_call(person_discovery, unittest.mock.ANY, retain=True)

        # Check Discovery for camera person
        cam_person_discovery = "homeassistant/sensor/aegis_analyst/front_door_person_count/config"
        mock_client.publish.assert_any_call(cam_person_discovery, unittest.mock.ANY, retain=True)

    @patch('aegis_analyst.publisher.mqtt.Client')
    @patch('aegis_analyst.publisher.MqttPublisher._load_cache', return_value={"dog_count"})
    @patch('aegis_analyst.publisher.MqttPublisher._save_cache')
    def test_cleanup_orphaned_stats(self, mock_save, mock_load, mock_client_cls):
        mock_client = Mock()
        mock_client_cls.return_value = mock_client
        
        publisher = MqttPublisher(self.config)
        # publisher._discovered_keys is {"dog_count"} thanks to mock_load
        
        # Run with only "person"
        publisher.publish_run("report", {"person": 1}, {}, 1)
        
        # Verify "dog" was cleared (empty discovery payload)
        dog_discovery_topic = "homeassistant/sensor/aegis_analyst/dog_count/config"
        mock_client.publish.assert_any_call(dog_discovery_topic, "", retain=True)
        
        # Verify "person" was discovered
        person_discovery_topic = "homeassistant/sensor/aegis_analyst/person_count/config"
        mock_client.publish.assert_any_call(person_discovery_topic, unittest.mock.ANY, retain=True)
        
        # Verify cache was saved
        assert "dog_count" not in publisher._discovered_keys
        assert "person_count" in publisher._discovered_keys
        mock_save.assert_called()

if __name__ == '__main__':
    unittest.main()
