from unittest.mock import patch

import pytest

from nvr_agent.analyst import SecurityAnalyst
from nvr_agent.config import OllamaConfig


@pytest.fixture
def ollama_config():
    return OllamaConfig(
        url="http://mock-ollama:11434",
        vision_model="llava",
        text_model="llama3",
        fallback_model="moondream",
    )


@pytest.fixture
def analyst(ollama_config):
    # Patch the OllamaLLM initialization
    with patch("nvr_agent.analyst.OllamaLLM"):
        return SecurityAnalyst(ollama_config)


def test_generate_report(analyst):
    events = [
        {
            "time": "2026-01-24 12:00:00",
            "camera": "front_door",
            "label": "person",
            "description": "A person in a red jacket",
            "ha_context": {"binary_sensor.front_door": [{"state": "on"}]},
        }
    ]

    analyst.llm.invoke.return_value = "Summary: All good."
    analyst.llm.return_value = "Summary: All good."
    report = analyst.generate_report(events)
    assert report == "Summary: All good."
