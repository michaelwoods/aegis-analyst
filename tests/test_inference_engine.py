import unittest
from unittest.mock import patch, Mock
import requests
from nvr_agent.inference_engine import InferenceEngine
from nvr_agent.config import OllamaConfig

class TestInferenceEngine(unittest.TestCase):
    def setUp(self):
        self.config = OllamaConfig(
            url="http://mock-ollama:11434",
            vision_model="llava:7b",
            text_model="llama3",
            fallback_model="moondream"
        )
        self.engine = InferenceEngine(self.config)

    @patch('nvr_agent.inference_engine.requests.post')
    def test_analyze_primary_success(self, mock_post):
        mock_response = Mock()
        mock_response.json.return_value = {"response": "A person walking"}
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        # Pass a list of bytes
        result = self.engine.analyze([b'image_data'], "Describe this")
        
        self.assertEqual(result, "A person walking")
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        self.assertEqual(kwargs['json']['model'], "llava:7b")
        # Check that images are base64 encoded
        self.assertEqual(kwargs['json']['images'][0], "aW1hZ2VfZGF0YQ==")

    @patch('nvr_agent.inference_engine.requests.post')
    def test_analyze_fallback(self, mock_post):
        # Setup mock to fail first call, succeed second call
        # 1. Primary fails
        # 2. Fallback succeeds
        
        success_response = Mock()
        success_response.json.return_value = {"response": "Fallback description"}
        success_response.raise_for_status.return_value = None
        
        mock_post.side_effect = [requests.RequestException("Connection Error"), success_response]

        result = self.engine.analyze([b'image_data'], "Describe this")
        
        self.assertEqual(result, "Fallback description")
        self.assertEqual(mock_post.call_count, 2)
        
        # Check first call (primary)
        args1, kwargs1 = mock_post.call_args_list[0]
        self.assertEqual(kwargs1['json']['model'], "llava:7b")
        
        # Check second call (fallback)
        args2, kwargs2 = mock_post.call_args_list[1]
        self.assertEqual(kwargs2['json']['model'], "moondream")

if __name__ == '__main__':
    unittest.main()