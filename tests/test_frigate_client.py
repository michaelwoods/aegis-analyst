import unittest
from unittest.mock import Mock, patch

from aegis_analyst.config import FrigateConfig
from aegis_analyst.frigate_client import FrigateClient


class TestFrigateClient(unittest.TestCase):
    def setUp(self):
        self.config = FrigateConfig(
            url="http://mock-frigate:5000", cameras=["front_door"], zones=["driveway"]
        )
        self.client = FrigateClient(self.config)

    @patch("aegis_analyst.frigate_client.requests.get")
    def test_get_events_success(self, mock_get):
        mock_response = Mock()
        # Return complete dictionary satisfying FrigateEvent model
        mock_response.json.return_value = [
            {
                "id": "123",
                "camera": "front_door",
                "label": "person",
                "start_time": 1600000000.0,
                "has_snapshot": True,
            }
        ]
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        events = self.client.get_events(limit=10, after=1600000000)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].id, "123")
        self.assertEqual(events[0].label, "person")

        mock_get.assert_called_once()
        args, kwargs = mock_get.call_args
        self.assertEqual(kwargs["params"]["limit"], 10)
        self.assertEqual(kwargs["params"]["after"], 1600000000)
        self.assertEqual(kwargs["params"]["cameras"], "front_door")
        self.assertEqual(kwargs["params"]["zones"], "driveway")

    @patch("aegis_analyst.frigate_client.requests.get")
    def test_get_snapshot_success(self, mock_get):
        mock_response = Mock()
        mock_response.content = b"image_data"
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        snapshot = self.client.get_snapshot("123")
        self.assertEqual(snapshot, b"image_data")

        mock_get.assert_called_with(
            "http://mock-frigate:5000/api/events/123/snapshot.jpg",
            params={"bbox": 1, "crop": 1, "quality": 100},
            timeout=10,
        )

    @patch("aegis_analyst.frigate_client.requests.get")
    def test_get_frame_from_recording(self, mock_get):
        mock_response = Mock()
        mock_response.content = b"frame_data"
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        # Use a fixed timestamp
        ts = 1769256000.0
        frame = self.client.get_frame_from_recording("front_door", ts)

        self.assertEqual(frame, b"frame_data")

        # Check that we called the correct URL with params
        mock_get.assert_called_with(
            "http://mock-frigate:5000/api/front_door/snapshot.jpg",
            params={"timestamp": 1769256000.0},
            timeout=15,
        )

    @patch("aegis_analyst.frigate_client.requests.get")
    def test_get_thumbnails(self, mock_get):
        mock_response = Mock()
        mock_response.content = b"thumb_data"
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        thumb = self.client.get_thumbnails("123")
        self.assertEqual(thumb, b"thumb_data")
        mock_get.assert_called_with(
            "http://mock-frigate:5000/api/events/123/thumbnail.jpg",
            timeout=10,
        )

    @patch("aegis_analyst.frigate_client.requests.get")
    def test_get_review_preview(self, mock_get):
        mock_response = Mock()
        mock_response.content = b"gif_data"
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        preview = self.client.get_review_preview("rev123")
        self.assertEqual(preview, b"gif_data")
        mock_get.assert_called_with(
            "http://mock-frigate:5000/api/review/rev123/preview",
            params={"format": "gif"},
            timeout=10,
        )

    @patch("aegis_analyst.frigate_client.requests.post")
    def test_set_sub_label(self, mock_post):
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        success = self.client.set_sub_label("123", "front_door", "new_sub_label")
        
        self.assertTrue(success)
        mock_post.assert_called_with(
            "http://mock-frigate:5000/api/events/123/sub_label",
            json={
                "subLabel": "new_sub_label",
                "subLabelScore": 1.0,
                "camera": "front_door"
            },
            timeout=10
        )

    @patch("aegis_analyst.frigate_client.requests.post")
    def test_set_description(self, mock_post):
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        success = self.client.set_description("123", "new_description")
        
        self.assertTrue(success)
        mock_post.assert_called_with(
            "http://mock-frigate:5000/api/events/123/description",
            json={"description": "new_description"},
            timeout=10
        )


if __name__ == "__main__":
    unittest.main()
