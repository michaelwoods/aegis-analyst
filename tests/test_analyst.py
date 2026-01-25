import pytest
from unittest.mock import patch
from datetime import datetime
from aegis_analyst.analyst import SecurityAnalyst
from aegis_analyst.config import OllamaConfig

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
    with patch('aegis_analyst.analyst.OllamaLLM'):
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
    report = analyst.generate_report(
        events, 
        start_time=datetime(2026, 1, 24, 0, 0), 
        end_time=datetime(2026, 1, 24, 23, 59)
    )
    assert report == "Summary: All good."

    # Verify format
    if not analyst.llm.invoke.called:
        call_args = analyst.llm.call_args
    else:
        call_args = analyst.llm.invoke.call_args

    invoked_arg = call_args[0][0]
    if hasattr(invoked_arg, "text"):
        invoked_text = invoked_arg.text
    else:
        invoked_text = str(invoked_arg)

    assert "Timeframe: 2026-01-24 00:00:00 to 2026-01-24 23:59:00" in invoked_text
    assert "[2026-01-24 12:00:00]" in invoked_text
    assert "front_door: person" in invoked_text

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

    report = analyst.generate_report(
        events,
        start_time=datetime(2026, 1, 24, 0, 0), 
        end_time=datetime(2026, 1, 24, 23, 59)
    )
    assert report == "Final Daily Report"
    assert analyst.llm.call_count == 3