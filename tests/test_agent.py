import unittest
from unittest.mock import MagicMock, patch

from agent import run_agent, run_iteration
from aegis_analyst.models import FrigateEvent


class TestAgent(unittest.TestCase):
    def test_run_iteration(self):
        # Setup Config Mock
        mock_config = MagicMock()
        mock_config.system.max_catchup_hours = 24
        mock_config.system.batch_limit = 10
        mock_config.system.frames_per_event = 1

        # Setup Component Mocks
        mock_frigate = MagicMock()
        mock_inference = MagicMock()
        mock_ha = MagicMock()
        mock_analyst = MagicMock()
        mock_publisher = MagicMock()

        # Setup Frigate Mock Data
        real_event = FrigateEvent(
            id="evt1",
            label="person",
            camera="front_door",
            start_time=1600000000.0,
            has_snapshot=True,
        )
        mock_frigate.get_events.return_value = [real_event]
        mock_frigate.get_snapshot.return_value = (
            b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"snapshot_data"
        )

        # Setup Inference Mock
        mock_inference.analyze.return_value = "A person in a red jacket."

        # Setup HA Mock
        mock_ha.get_context.return_value = {}

        # Setup Analyst Mock
        mock_analyst.generate_report.return_value = "Daily Report Summary"

        # Run one iteration
        run_iteration(
            mock_config,
            mock_frigate,
            mock_inference,
            mock_ha,
            mock_analyst,
            mock_publisher,
        )

        # Assertions
        mock_frigate.get_events.assert_called_once()
        mock_frigate.get_snapshot.assert_called_with("evt1")

        # Check that analyze was called with the byte array
        analyze_args = mock_inference.analyze.call_args[0]
        self.assertTrue(analyze_args[0][0].startswith(b"\xff\xd8"))

        mock_analyst.generate_report.assert_called_once()
        mock_publisher.publish_run.assert_called_once()

        args, kwargs = mock_publisher.publish_run.call_args
        self.assertEqual(kwargs["report"], "Daily Report Summary")
        self.assertEqual(kwargs["stats"]["person"], 1)
        self.assertEqual(kwargs["total_events"], 1)

    @patch("agent.load_config")
    @patch("agent.FrigateClient")
    @patch("agent.InferenceEngine")
    @patch("agent.HomeAssistantClient")
    @patch("agent.SecurityAnalyst")
    @patch("agent.MqttPublisher")
    @patch("time.sleep", side_effect=KeyboardInterrupt)
    def test_run_agent_loop(
        self,
        mock_sleep,
        MockPublisher,
        MockAnalyst,
        MockHA,
        MockEngine,
        MockFrigate,
        mock_load_config,
    ):
        # Setup mocks
        mock_config = MagicMock()
        mock_config.system.polling_interval_minutes = 60
        mock_load_config.return_value = mock_config

        # Verify run_agent starts and breaks on KeyboardInterrupt
        try:
            run_agent()
        except KeyboardInterrupt:
            pass

        # Verify components initialized
        MockFrigate.assert_called_once()
        MockPublisher.assert_called_once()
        mock_sleep.assert_called_once()


if __name__ == "__main__":
    unittest.main()
