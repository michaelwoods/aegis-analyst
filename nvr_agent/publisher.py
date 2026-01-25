import requests
from typing import Dict, Any
from nvr_agent.config import HomeAssistantConfig

class HomeAssistantPublisher:
    def __init__(self, config: HomeAssistantConfig):
        self.config = config
        self.base_url = config.url.rstrip('/')
        self.headers = {
            "Authorization": f"Bearer {config.token}",
            "Content-Type": "application/json"
        }

    def publish(self, state: str, attributes: Dict[str, Any]):
        """
        Publish state and attributes to Home Assistant entity.
        """
        url = f"{self.base_url}/api/states/{self.config.sensor_entity}"
        payload = {
            "state": state,
            "attributes": attributes
        }
        
        try:
            response = requests.post(url, json=payload, headers=self.headers, timeout=10)
            response.raise_for_status()
        except requests.RequestException as e:
            print(f"Error publishing to Home Assistant: {e}")
