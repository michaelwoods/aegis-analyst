import unittest
import threading
from unittest.mock import MagicMock, patch

from agent import run_agent, run_iteration, process_review


class TestAgent(unittest.TestCase):
    def test_process_review(self):
        # Setup mocks
        mock_config = MagicMock()
        mock_frigate = MagicMock()
        mock_inference = MagicMock()
        mock_ha = MagicMock()
        mock_analyst = MagicMock()
        mock_persistence = MagicMock()
        mock_persistence.is_review_processed.return_value = False
        enriched_reviews = []
        global_stats = {}
        camera_stats = {}
        lock = threading.Lock()

        review = {
            "id": "rev1", 
            "severity": "alert", 
            "camera": "front_door", 
            "start_time": 1600000000.0,
            "data": {"objects": ["person"]}
        }
        mock_frigate.get_review_snapshot.return_value = b'\xff\xd8JFIF'
        mock_inference.analyze.return_value = "vision desc"
        mock_ha.get_context.return_value = {"ctx": []}
        mock_analyst.analyze_event.return_value = "narrative"
        mock_publisher = MagicMock()

        process_review(1, 1, review, mock_config, mock_frigate, mock_inference, mock_ha, mock_analyst, mock_persistence, mock_publisher, enriched_reviews, global_stats, camera_stats, lock)

        self.assertEqual(global_stats["alert"], 1)
        self.assertEqual(camera_stats["front_door"]["alert"], 1)
        mock_persistence.mark_review_processed.assert_called_once()

    def test_process_review_skips_processed(self):
        # Setup mocks
        mock_config = MagicMock()
        mock_frigate = MagicMock()
        mock_inference = MagicMock()
        mock_ha = MagicMock()
        mock_analyst = MagicMock()
        mock_persistence = MagicMock()
        mock_persistence.is_review_processed.return_value = True
        enriched_reviews = []
        global_stats = {}
        camera_stats = {}
        lock = threading.Lock()
        mock_publisher = MagicMock()

        review = {"id": "rev1"}

        process_review(1, 1, review, mock_config, mock_frigate, mock_inference, mock_ha, mock_analyst, mock_persistence, mock_publisher, enriched_reviews, global_stats, camera_stats, lock)

        mock_inference.analyze.assert_not_called()

    def test_process_review_with_existing_description(self):
        # Setup mocks
        mock_config = MagicMock()
        mock_frigate = MagicMock()
        mock_inference = MagicMock()
        mock_ha = MagicMock()
        mock_analyst = MagicMock()
        mock_persistence = MagicMock()
        mock_persistence.is_review_processed.return_value = False
        enriched_reviews = []
        global_stats = {}
        camera_stats = {}
        lock = threading.Lock()

        review = {
            "id": "rev1", 
            "severity": "detection", 
            "camera": "cam", 
            "start_time": 1600000000.0,
            "data": {"description": "External AI description"}
        }
        mock_ha.get_context.return_value = {}
        mock_analyst.analyze_event.return_value = "correlated"
        mock_publisher = MagicMock()

        process_review(1, 1, review, mock_config, mock_frigate, mock_inference, mock_ha, mock_analyst, mock_persistence, mock_publisher, enriched_reviews, global_stats, camera_stats, lock)

        mock_inference.analyze.assert_not_called()
        mock_persistence.mark_review_processed.assert_called_once()

    def test_run_iteration(self):
        # Setup Config Mock
        mock_config = MagicMock()
        mock_config.system.max_catchup_hours = 24
        mock_config.system.batch_limit = 10
        mock_config.system.max_concurrent_tasks = 2

        # Setup Component Mocks
        mock_frigate = MagicMock()
        mock_inference = MagicMock()
        mock_ha = MagicMock()
        mock_analyst = MagicMock()
        mock_persistence = MagicMock()
        mock_persistence.is_review_processed.return_value = False
        mock_persistence.get_recent_descriptions.return_value = [
            {"review_id": "rev1", "camera": "front_door", "severity": "alert", "timestamp": 1600000000.0, "ai_description": "narrative"}
        ]
        mock_persistence.get_stats.return_value = {
            "global": {"alert": 1},
            "camera": {"front_door": {"alert": 1}}
        }
        mock_publisher = MagicMock()

        # Setup Frigate Mock Data
        real_review = {
            "id": "rev1",
            "severity": "alert",
            "camera": "front_door",
            "start_time": 1600000000.0,
            "data": {"description": "vision"}
        }
        mock_frigate.get_reviews.return_value = [real_review]

        # Run one iteration
        run_iteration(
            mock_config,
            mock_frigate,
            mock_inference,
            mock_ha,
            mock_analyst,
            mock_persistence,
            mock_publisher,
        )

        # Assertions
        mock_frigate.get_reviews.assert_called_once()
        mock_analyst.generate_report.assert_called_once()
        mock_publisher.publish_run.assert_called_once()

    @patch("agent.load_config")
    @patch("agent.PersistenceManager")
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
        MockPersistence,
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
        MockPersistence.assert_called_once()
        MockFrigate.assert_called_once()
        MockPublisher.assert_called_once()
        mock_sleep.assert_called_once()


if __name__ == "__main__":
    unittest.main()