from datetime import datetime
from unittest.mock import Mock, patch

import pytest
import requests

from aegis_analyst.config import HomeAssistantConfig
from aegis_analyst.ha_client import HomeAssistantClient


@pytest.fixture
def ha_config():
    return HomeAssistantConfig(
        url="http://mock-ha:8123",
        token="mock-token",
        context_entities=["binary_sensor.front_door", "lock.front_door"],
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
            {
                "entity_id": entity_id,
                "state": "off",
                "last_changed": "2026-01-24T12:00:00+00:00",
            },
            {
                "entity_id": entity_id,
                "state": "on",
                "last_changed": "2026-01-24T12:00:30+00:00",
            },
        ]
    ]

    requests_mock.get(
        f"http://mock-ha:8123/api/history/period/{start.isoformat()}",
        json=mock_response,
    )

    history = ha_client.get_history(entity_id, start, end)

    assert len(history) == 2
    assert history[1]["state"] == "on"


def test_get_context(ha_client, requests_mock):
    start = datetime(2026, 1, 24, 12, 0, 0)
    end = datetime(2026, 1, 24, 12, 1, 0)

    requests_mock.get(
        "http://mock-ha:8123/api/history/period/" + start.isoformat(),
        json=[[{"state": "mock_state"}]],
    )

    context = ha_client.get_context(start, end)

    assert "binary_sensor.front_door" in context
    assert "lock.front_door" in context
    assert context["binary_sensor.front_door"][0]["state"] == "mock_state"


def test_get_history_retry_logic(ha_client):
    start = datetime(2026, 1, 24, 12, 0, 0)
    end = datetime(2026, 1, 24, 12, 1, 0)
    entity_id = "binary_sensor.front_door"

    # We patch requests.get to simulate failures
    with patch("requests.get") as mock_get:
        # Side effect: 2 failures, then 1 success
        mock_response = Mock()
        mock_response.json.return_value = [[{"state": "on"}]]
        mock_response.raise_for_status.return_value = None

        mock_get.side_effect = [
            requests.RequestException("Fail 1"),
            requests.RequestException("Fail 2"),
            mock_response,
        ]

        # To speed up test, we can patch time.sleep or wait config,
        # but tenacity wait_fixed is hard to patch without changing the decorator.
        # Alternatively, we rely on the fact that 2s is short enough for a test,
        # or we accept it slows down the suite by 4s.
        # Ideally, we'd configure retry wait time in the class init to make it testable.

        # For now, let's just verify it recovers.
        history = ha_client.get_history(entity_id, start, end)

        assert len(history) == 1
        assert history[0]["state"] == "on"
        assert mock_get.call_count == 3

def test_get_history_empty_response(ha_client, requests_mock):
    start = datetime(2026, 1, 24, 12, 0, 0)
    end = datetime(2026, 1, 24, 12, 1, 0)
    entity_id = "binary_sensor.front_door"

    requests_mock.get(
        f"http://mock-ha:8123/api/history/period/{start.isoformat()}",
        json=[],
    )

    history = ha_client.get_history(entity_id, start, end)
    assert history == []
