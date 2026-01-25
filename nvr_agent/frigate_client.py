import requests
from typing import List, Dict, Optional
from nvr_agent.config import FrigateConfig

class FrigateClient:
    def __init__(self, config: FrigateConfig):
        self.config = config
        self.base_url = config.url.rstrip('/')

    def get_events(self, limit: int = 50, after: Optional[float] = None) -> List[Dict]:
        """
        Fetch recent events from Frigate.
        """
        url = f"{self.base_url}/api/events"
        params = {"limit": limit}
        if after:
            params["after"] = after
        if self.config.cameras:
            params["cameras"] = ",".join(self.config.cameras)
        if self.config.zones:
            params["zones"] = ",".join(self.config.zones)

        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            # Log error properly in real app
            print(f"Error fetching events from Frigate: {e}")
            return []

    def get_snapshot(self, event_id: str) -> Optional[bytes]:
        """
        Fetch the best snapshot for an event.
        """
        url = f"{self.base_url}/api/events/{event_id}/snapshot.jpg"
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            return response.content
        except requests.RequestException as e:
            print(f"Error fetching snapshot for event {event_id}: {e}")
            return None

    def get_thumbnails(self, event_id: str) -> Optional[bytes]:
        """
        Fetch the thumbnail for an event.
        """
        url = f"{self.base_url}/api/events/{event_id}/thumbnail.jpg"
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            return response.content
        except requests.RequestException as e:
            print(f"Error fetching thumbnail for event {event_id}: {e}")
            return None
