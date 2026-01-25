import pytest
from unittest.mock import Mock, patch
from datetime import datetime
from nvr_agent.ha_client import HomeAssistantClient
from nvr_agent.config import HomeAssistantConfig

@pytest.fixture
def ha_config():
    return HomeAssistantConfig(
        url="http://mock-ha:8123",
        token="mock-token",
        context_entities=["binary_sensor.front_door", "lock.front_door"]
    )

@pytest.fixture
def ha_client(ha_config):
    return HomeAssistantClient(ha_config)

def test_get_history_success(ha_client, requests_mock):
    start = datetime(2026, 1, 24, 12, 0, 0)
    end = datetime(2026, 1, 24, 12, 1, 0)
    entity_id = "binary_sensor.front_door"
    
    mock_response = [
        [
            {"entity_id": entity_id, "state": "off", "last_changed": "2026-01-24T12:00:00+00:00"},
            {"entity_id": entity_id, "state": "on", "last_changed": "2026-01-24T12:00:30+00:00"}
        ]
    ]
    
    requests_mock.get(
        f"http://mock-ha:8123/api/history/period/{start.isoformat()}",
        json=mock_response
    )
    
    history = ha_client.get_history(entity_id, start, end)
    
    assert len(history) == 2
    assert history[1]["state"] == "on"

def test_get_context(ha_client, requests_mock):
    start = datetime(2026, 1, 24, 12, 0, 0)
    end = datetime(2026, 1, 24, 12, 1, 0)
    
    requests_mock.get(
        "http://mock-ha:8123/api/history/period/" + start.isoformat(),
        json=[[{"state": "mock_state"}]]
    )
    
    context = ha_client.get_context(start, end)
    
    assert "binary_sensor.front_door" in context
    assert "lock.front_door" in context
    assert context["binary_sensor.front_door"][0]["state"] == "mock_state"
