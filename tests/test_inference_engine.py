import unittest
from unittest.mock import Mock, patch

import requests

from aegis_analyst.config import OllamaConfig
from aegis_analyst.inference_engine import InferenceEngine


class TestInferenceEngine(unittest.TestCase):
    def setUp(self):
        self.config = OllamaConfig(
            url="http://mock-ollama:11434",
            vision_model="llava:7b",
            text_model="llama3",
            fallback_model="moondream",
        )
        self.engine = InferenceEngine(self.config)

    @patch("aegis_analyst.inference_engine.requests.post")
    def test_analyze_primary_success(self, mock_post):
        mock_response = Mock()
        mock_response.json.return_value = {"response": "A person walking"}
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        # Pass a list of bytes with valid JPEG data
        jpeg_data = b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"image_data"
        # Also test WebP (RIFF)
        webp_data = b"RIFF\x00\x00\x00\x00WEBPVP8"

        # Check if PIL is available
        try:
            import PIL.Image  # noqa: F401
            has_pil = True
        except ImportError:
            has_pil = False

        if has_pil:
            with patch("PIL.Image.open") as mock_open:
                # Mock PIL conversion
                mock_img_instance = Mock()
                mock_open.return_value.__enter__.return_value = mock_img_instance
                # Simulate saving to bytes
                def save_side_effect(fp, format):
                    fp.write(b"\xff\xd8\xff\xe0\x00\x10JFIF_CONVERTED")

                mock_img_instance.convert.return_value.save.side_effect = save_side_effect

                result = self.engine.analyze([jpeg_data, webp_data], "Describe this")
                mock_open.assert_called()
        else:
            # If PIL is missing, we just verify it doesn't crash and skips conversion
            result = self.engine.analyze([jpeg_data, webp_data], "Describe this")

        self.assertEqual(result, "A person walking")
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        self.assertEqual(kwargs["json"]["model"], "llava:7b")
        # Check that images are base64 encoded
        self.assertEqual(len(kwargs["json"]["images"]), 2)

    @patch("aegis_analyst.inference_engine.requests.post")
    def test_analyze_fallback(self, mock_post):
        # Setup mock to fail first call, succeed second call
        # 1. Primary fails
        # 2. Fallback succeeds

        success_response = Mock()
        success_response.json.return_value = {"response": "Fallback description"}
        success_response.raise_for_status.return_value = None

        mock_post.side_effect = [
            requests.RequestException("Connection Error"),
            success_response,
        ]

        jpeg_data = b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"image_data"
        result = self.engine.analyze([jpeg_data], "Describe this")

        self.assertEqual(result, "Fallback description")
        self.assertEqual(mock_post.call_count, 2)

        # Check first call (primary)
        args1, kwargs1 = mock_post.call_args_list[0]
        self.assertEqual(kwargs1["json"]["model"], "llava:7b")

        # Check second call (fallback)
        args2, kwargs2 = mock_post.call_args_list[1]
        self.assertEqual(kwargs2["json"]["model"], "moondream")

    def test_analyze_no_valid_snapshots(self):
        # Test with empty list
        result = self.engine.analyze([], "Describe this")
        self.assertEqual(result, "No valid snapshots provided.")

        # Test with invalid data (too short)
        result = self.engine.analyze([b"too_short"], "Describe this")
        self.assertEqual(result, "No valid snapshots provided.")

        # Test with invalid header
        result = self.engine.analyze([b"not_an_image_header_long_enough"], "Describe this")
        self.assertEqual(result, "No valid snapshots provided.")


if __name__ == "__main__":
    unittest.main()
