import logging
from datetime import datetime
from typing import Any

import requests
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_fixed

from aegis_analyst.config import HomeAssistantConfig

logger = logging.getLogger(__name__)


class HomeAssistantClient:
    def __init__(self, config: HomeAssistantConfig):
        self.config = config
        self.base_url = config.url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {config.token}",
            "Content-Type": "application/json",
        }

    @retry(
        stop=stop_after_attempt(3), # Stop after 3 failures to prevent infinite loops
        wait=wait_fixed(2),         # Wait 2 seconds between retries to be polite to the API
        retry=retry_if_exception_type(requests.RequestException), # Only retry on network errors
        reraise=True,
    )
    def _fetch_history_api(self, url: str, params: dict) -> Any:
        response = requests.get(url, headers=self.headers, params=params, timeout=10)
        response.raise_for_status()
        return response.json()

    def get_history(
        self, entity_id: str, start_time: datetime, end_time: datetime
    ) -> list[dict[str, Any]]:
        """
        Fetch history for a specific entity between start_time and end_time.
        """
        start_iso = start_time.isoformat()
        end_iso = end_time.isoformat()

        url = f"{self.base_url}/api/history/period/{start_iso}"
        params = {
            "filter_entity_id": entity_id,
            "end_time": end_iso,
            "minimal_response": "",
        }

        try:
            data = self._fetch_history_api(url, params)
            # HA returns a list of lists (one per entity)
            if data and isinstance(data, list) and len(data) > 0:
                return data[0]
            return []
        except Exception as e:
            logger.error(f"Failed to fetch history for {entity_id} after retries: {e}")
            return []

    def get_context(
        self, start_time: datetime, end_time: datetime
    ) -> dict[str, list[dict[str, Any]]]:
        """
        Fetch history for all configured context entities.
        """
        context = {}
        for entity_id in self.config.context_entities:
            history = self.get_history(entity_id, start_time, end_time)
            if history:
                context[entity_id] = history
        return context
