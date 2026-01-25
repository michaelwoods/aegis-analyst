import unittest
from unittest.mock import patch, MagicMock
from agent import run_agent

from nvr_agent.models import FrigateEvent

class TestAgent(unittest.TestCase):
    @patch('agent.load_config')
    @patch('agent.FrigateClient')
    @patch('agent.InferenceEngine')
    @patch('agent.HomeAssistantClient')
    @patch('agent.SecurityAnalyst')
    @patch('agent.MqttPublisher')
    def test_run_agent(self, MockPublisher, MockAnalyst, MockHA, MockEngine, MockFrigate, mock_load_config):
        # Setup Config
        mock_config = MagicMock()
        mock_config.system.max_catchup_hours = 24
        mock_config.system.batch_limit = 10
        mock_config.frigate = MagicMock()
        mock_config.ollama = MagicMock()
        mock_config.mqtt = MagicMock()
        mock_config.home_assistant = MagicMock()
        mock_load_config.return_value = mock_config

        # Setup Frigate Mock
        frigate_instance = MockFrigate.return_value
        # Use a real FrigateEvent object
        real_event = FrigateEvent(
            id="evt1",
            label="person",
            camera="front_door",
            start_time=1600000000.0,
            has_snapshot=True
        )
        
        frigate_instance.get_events.return_value = [real_event]
        frigate_instance.get_snapshot.return_value = b'snapshot_data'

        # Setup Inference Mock
        engine_instance = MockEngine.return_value
        engine_instance.analyze.return_value = "A person in a red jacket."
        
        # Setup HA Mock
        ha_instance = MockHA.return_value
        ha_instance.get_context.return_value = {}

        # Setup Analyst Mock
        analyst_instance = MockAnalyst.return_value
        analyst_instance.generate_report.return_value = "Daily Report Summary"

        # Setup Publisher Mock
        publisher_instance = MockPublisher.return_value

        # Run
        run_agent()

        # Assertions
        frigate_instance.get_events.assert_called_once()
        frigate_instance.get_snapshot.assert_called_with("evt1")
        engine_instance.analyze.assert_called_with([b'snapshot_data'], "Describe this person detected on front_door camera. Focus on security relevant details like clothing, activity, or vehicle type.")
        analyst_instance.generate_report.assert_called_once()
        publisher_instance.publish.assert_called_once()
        
        args, kwargs = publisher_instance.publish.call_args
        self.assertEqual(kwargs['state'], "Processed 1 events")
        self.assertEqual(kwargs['attributes']['total_events_scanned'], 1)
        self.assertEqual(kwargs['attributes']['statistics']['person'], 1)
        self.assertEqual(kwargs['attributes']['daily_report'], "Daily Report Summary")

if __name__ == '__main__':
    unittest.main()
