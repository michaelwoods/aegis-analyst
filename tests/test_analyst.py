import pytest
from unittest.mock import Mock, patch
from nvr_agent.analyst import SecurityAnalyst
from nvr_agent.config import OllamaConfig

@pytest.fixture
def ollama_config():
    return OllamaConfig(
        url="http://mock-ollama:11434",
        vision_model="llava",
        text_model="llama3",
        fallback_model="moondream"
    )

@pytest.fixture
def analyst(ollama_config):
    # Patch the LLMChain initialization or the LLM itself
    with patch('nvr_agent.analyst.Ollama'), patch('nvr_agent.analyst.LLMChain'):
        return SecurityAnalyst(ollama_config)

def test_generate_report(analyst):
    events = [
        {
            "time": "2026-01-24 12:00:00",
            "camera": "front_door",
            "label": "person",
            "description": "A person in a red jacket",
            "ha_context": {"binary_sensor.front_door": [{"state": "on"}]}
        }
    ]
    
    with patch.object(analyst.summary_chain, 'run', return_value="Summary: All good.") as mock_run:
        report = analyst.generate_report(events)
        assert report == "Summary: All good."
        mock_run.assert_called_once()
