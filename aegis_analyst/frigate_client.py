import logging
from typing import Optional, Union

import requests

from aegis_analyst.config import FrigateConfig
from aegis_analyst.models import FrigateEvent

logger = logging.getLogger(__name__)


class FrigateClient:
    def __init__(self, config: FrigateConfig):
        self.config = config
        self.base_url = config.url.rstrip("/")

    def get_events(
        self, limit: int = 50, after: Optional[float] = None
    ) -> list[FrigateEvent]:
        """
        Fetch recent events from Frigate.
        """
        url = f"{self.base_url}/api/events"
        params: dict[str, Union[int, float, str]] = {"limit": limit}
        if after:
            params["after"] = after
        if self.config.cameras:
            params["cameras"] = ",".join(self.config.cameras)
        if self.config.zones:
            params["zones"] = ",".join(self.config.zones)

        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            return [FrigateEvent(**event) for event in data]
        except requests.RequestException as e:
            logger.error(f"Error fetching events from Frigate: {e}")
            return []
        except Exception as e:
            logger.error(f"Error parsing Frigate events: {e}")
            return []

    def get_reviews(
        self, limit: int = 50, after: Optional[float] = None
    ) -> list[dict]:
        """
        Fetch recent review items from Frigate.
        """
        url = f"{self.base_url}/api/review"
        params: dict[str, Union[int, float, str]] = {"limit": limit}
        if after:
            params["after"] = after
        
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Error fetching reviews from Frigate: {e}")
            return []
        except ValueError as e:
            logger.error(f"Error parsing Frigate reviews JSON: {e}")
            return []

    def get_event(self, event_id: str) -> Optional[FrigateEvent]:
        """
        Fetch details for a single event.
        """
        url = f"{self.base_url}/api/events/{event_id}"
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            return FrigateEvent(**data)
        except (requests.RequestException, ValueError, TypeError) as e:
            logger.error(f"Error fetching event {event_id}: {e}")
            return None

    def get_snapshot(self, event_id: str) -> Optional[bytes]:
        """
        Fetch the best snapshot for an event.
        Includes bbox and crop parameters to match UI behavior and improve reliability.
        """
        url = f"{self.base_url}/api/events/{event_id}/snapshot.jpg"
        params = {"bbox": 1, "crop": 1, "quality": 100}
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            if len(response.content) == 0:
                return None
            return response.content
        except requests.RequestException:
            return None

    def get_review_snapshot(self, review_id: str) -> Optional[bytes]:
        """
        Fetch the snapshot for a review item.
        """
        url = f"{self.base_url}/api/review/{review_id}/thumbnail.jpg"
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            return response.content
        except requests.RequestException:
            return None

    def get_review_preview(self, review_id: str) -> Optional[bytes]:
        """
        Fetch the preview animation for a review item.
        Spec: /api/review/:event_id/preview?format=gif
        """
        url = f"{self.base_url}/api/review/{review_id}/preview"
        params = {"format": "gif"}
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.content
        except requests.RequestException:
            return None

    def get_frame_from_recording(
        self, camera: str, timestamp: float
    ) -> Optional[bytes]:
        """
        Extract a frame from a recording at a specific timestamp.

        This method is used as a fallback when 'Event Snapshots' are disabled in Frigate.
        It queries the snapshot endpoint with a 'timestamp' parameter, which forces
        Frigate to extract a frame from the 24/7 recording at that exact time.
        """
        # Endpoint: /api/<camera>/snapshot.jpg?timestamp=<timestamp>
        # Note: This endpoint works even if event snapshots are disabled, as long as
        # recordings exist for that time.
        url = f"{self.base_url}/api/{camera}/snapshot.jpg"
        params = {"timestamp": timestamp}

        try:
            response = requests.post(url, json=params, timeout=15) if False else requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            return response.content
        except requests.RequestException as e:
            logger.error(
                f"Error extracting frame from recording for {camera} at {timestamp}: {e}"
            )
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
            logger.error(f"Error fetching thumbnail for event {event_id}: {e}")
            return None

    def set_sub_label(self, event_id: str, camera: str, sub_label: str) -> bool:
        """
        Set the sub_label for an event.
        Endpoint: POST /api/events/<event_id>/sub_label
        """
        url = f"{self.base_url}/api/events/{event_id}/sub_label"
        # Truncate to 100 chars as sub_label is intended to be short
        truncated_label = (sub_label[:97] + "...") if len(sub_label) > 100 else sub_label
        payload = {
            "subLabel": truncated_label,
            "subLabelScore": 1.0,
            "camera": camera
        }
        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            logger.info(f"Successfully set sub_label for {event_id}")
            return True
        except requests.RequestException as e:
            logger.error(f"Error setting sub_label for {event_id}: {e}")
            return False

    def set_description(self, event_id: str, description: str) -> bool:
        """
        Set the description for an event.
        Endpoint: POST /api/events/<event_id>/description
        """
        url = f"{self.base_url}/api/events/{event_id}/description"
        # Truncate to 1000 chars for safety
        truncated_desc = (description[:997] + "...") if len(description) > 1000 else description
        payload = {"description": truncated_desc}
        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            logger.info(f"Successfully set description for {event_id}")
            return True
        except requests.RequestException as e:
            logger.error(f"Error setting description for {event_id}: {e}")
            return False