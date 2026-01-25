import unittest
from unittest.mock import patch, Mock
from nvr_agent.publisher import HomeAssistantPublisher
from nvr_agent.config import HomeAssistantConfig

class TestPublisher(unittest.TestCase):
    def setUp(self):
        self.config = HomeAssistantConfig(
            url="http://mock-ha:8123",
            token="secret-token",
            sensor_entity="sensor.test_digest"
        )
        self.publisher = HomeAssistantPublisher(self.config)

    @patch('nvr_agent.publisher.requests.post')
    def test_publish_success(self, mock_post):
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        attributes = {"events_count": 5}
        self.publisher.publish("Active", attributes)

        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        self.assertEqual(kwargs['headers']['Authorization'], "Bearer secret-token")
        self.assertEqual(kwargs['json']['state'], "Active")
        self.assertEqual(kwargs['json']['attributes'], attributes)
        self.assertTrue(args[0].endswith("/api/states/sensor.test_digest"))

if __name__ == '__main__':
    unittest.main()
