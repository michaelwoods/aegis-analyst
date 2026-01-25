import requests
from typing import List, Dict, Any, Optional
from datetime import datetime
from nvr_agent.config import HomeAssistantConfig

class HomeAssistantClient:
    def __init__(self, config: HomeAssistantConfig):
        self.config = config
        self.base_url = config.url.rstrip('/')
        self.headers = {
            "Authorization": f"Bearer {config.token}",
            "Content-Type": "application/json"
        }

    def get_history(self, entity_id: str, start_time: datetime, end_time: datetime) -> List[Dict[str, Any]]:
        """
        Fetch history for a specific entity between start_time and end_time.
        """
        start_iso = start_time.isoformat()
        end_iso = end_time.isoformat()
        
        url = f"{self.base_url}/api/history/period/{start_iso}"
        params = {
            "filter_entity_id": entity_id,
            "end_time": end_iso,
            "minimal_response": ""
        }
        
        try:
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            # HA returns a list of lists (one per entity)
            if data and isinstance(data, list) and len(data) > 0:
                return data[0]
            return []
        except requests.RequestException as e:
            print(f"Error fetching history from Home Assistant for {entity_id}: {e}")
            return []

    def get_context(self, start_time: datetime, end_time: datetime) -> Dict[str, List[Dict[str, Any]]]:
        """
        Fetch history for all configured context entities.
        """
        context = {}
        for entity_id in self.config.context_entities:
            history = self.get_history(entity_id, start_time, end_time)
            if history:
                context[entity_id] = history
        return context
