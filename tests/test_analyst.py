import pytest
from unittest.mock import patch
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
    # Patch the OllamaLLM initialization
    with patch('nvr_agent.analyst.OllamaLLM'):
        return SecurityAnalyst(ollama_config)

def test_generate_report_single_chunk(analyst):
    # Test case with few events (single chunk)
    events = [
        {
            "time_str": "2026-01-24 12:00:00",
            "event": {"camera": "front_door", "label": "person"},
            "description": "A person in a red jacket",
            "context": {"binary_sensor.front_door": [{"state": "on"}]},
        }
    ]

    analyst.llm.return_value = "Summary: All good."
    report = analyst.generate_report(events)
    assert report == "Summary: All good."

def test_generate_report_multi_chunk(analyst):
    # Test case with 25 events (requires 2 chunks)
    events = [
        {
            "time_str": f"2026-01-24 12:00:{i:02d}",
            "event": {"camera": "front_door", "label": "person"},
            "description": f"Person {i}",
            "context": {},
        } for i in range(25)
    ]

    # Mock responses for 2 chunks + 1 final summary
    analyst.llm.side_effect = [
        "Chunk 1 Summary", 
        "Chunk 2 Summary", 
        "Final Daily Report"
    ]

    report = analyst.generate_report(events)
    assert report == "Final Daily Report"
    assert analyst.llm.call_count == 3
