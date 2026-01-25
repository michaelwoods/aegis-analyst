import requests
import base64
from nvr_agent.config import OllamaConfig

class InferenceEngine:
    def __init__(self, config: OllamaConfig):
        self.config = config
        self.base_url = config.url.rstrip('/')

    def analyze(self, image_data: bytes, prompt: str) -> str:
        """
        Analyze the image using the configured VLM.
        Attempts primary model first, falls back to secondary model on failure.
        """
        encoded_image = base64.b64encode(image_data).decode('utf-8')
        
        try:
            return self._query_ollama(self.config.model, encoded_image, prompt)
        except Exception as e:
            print(f"Primary model {self.config.model} failed: {e}. Attempting fallback...")
            try:
                return self._query_ollama(self.config.fallback_model, encoded_image, prompt)
            except Exception as e2:
                print(f"Fallback model {self.config.fallback_model} also failed: {e2}")
                return "Analysis failed."

    def _query_ollama(self, model: str, base64_image: str, prompt: str) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": model,
            "prompt": prompt,
            "images": [base64_image],
            "stream": False
        }
        
        response = requests.post(url, json=payload, timeout=60)
        response.raise_for_status()
        
        result = response.json()
        return result.get("response", "")
