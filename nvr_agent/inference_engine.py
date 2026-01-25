import base64
import requests
from typing import List, Optional
from nvr_agent.config import OllamaConfig

class InferenceEngine:
    def __init__(self, config: OllamaConfig):
        self.config = config
        self.url = f"{config.url.rstrip('/')}/api/generate"

    def analyze(self, snapshots: List[bytes], prompt: str) -> str:
        """
        Analyze one or more snapshots using Ollama vision model.
        """
        if not snapshots:
            return "No snapshots provided."

        images_b64 = [base64.b64encode(s).decode('utf-8') for s in snapshots]
        
        payload = {
            "model": self.config.vision_model,
            "prompt": prompt,
            "images": images_b64,
            "stream": False
        }

        try:
            response = requests.post(self.url, json=payload, timeout=60)
            response.raise_for_status()
            return response.json().get("response", "No description generated.")
        except requests.RequestException as e:
            print(f"Primary model {self.config.vision_model} failed: {e}. Attempting fallback...")
            return self._fallback_analyze(images_b64, prompt)

    def _fallback_analyze(self, images_b64: List[str], prompt: str) -> str:
        payload = {
            "model": self.config.fallback_model,
            "prompt": prompt,
            "images": images_b64,
            "stream": False
        }
        try:
            response = requests.post(self.url, json=payload, timeout=60)
            response.raise_for_status()
            return response.json().get("response", "No description generated.")
        except requests.RequestException as e:
            return f"Error: Both primary and fallback models failed. {e}"
