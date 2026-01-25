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

def test_generate_report_with_stats(analyst):
    events = [
        {
            "time_str": "2026-01-24 12:00:00",
            "event": {"camera": "front_door", "label": "person"},
            "description": "A person",
            "context": {},
        }
    ]
    stats = {"person": 1, "car": 0}

    analyst.llm.return_value = "Summary with stats."
    report = analyst.generate_report(events, stats=stats)

    assert report == "Summary with stats."
    
    # Verify stats were in the prompt
    if not analyst.llm.invoke.called:
        call_args = analyst.llm.call_args
    else:
        call_args = analyst.llm.invoke.call_args
    
    invoked_arg = call_args[0][0]
    invoked_text = str(invoked_arg)
    assert "- person: 1" in invoked_text
    assert "- car: 0" in invoked_text

def test_format_events_to_text(analyst):
    events = [
        {
            "time_str": "2026-01-24 12:00:00",
            "event": {"camera": "front_door", "label": "person"},
            "description": "A person",
            "context": {
                "binary_sensor.front_door": [{"state": "on"}],
                "sensor.nothing": []
            },
        },
        {
            "time_str": "2026-01-24 12:05:00",
            "event": {"camera": "driveway", "label": "car"},
            "description": "A car",
            "context": {},
        }
    ]
    
    formatted = analyst._format_events_to_text(events)
    assert "- [2026-01-24 12:00:00] front_door: person - A person [Ctx: front_door=on]" in formatted
    assert "- [2026-01-24 12:05:00] driveway: car - A car" in formatted

def test_summarize_description(analyst):

    analyst.llm.return_value = "A short summary"

    summary = analyst.summarize_description("A very long and detailed AI description")

    assert summary == "A short summary"



def test_analyze_event(analyst):

    # Mock LLM for correlation

    analyst.llm.return_value = "Correlated narrative."

    

    vision_desc = "A person at the door."

    ha_context = {"binary_sensor.front_door": [{"state": "on"}]}

    

    result = analyst.analyze_event(vision_desc, ha_context)

    assert result == "Correlated narrative."

    

    # Verify HA context formatting

    if not analyst.llm.invoke.called:

        call_args = analyst.llm.call_args

    else:

        call_args = analyst.llm.invoke.call_args

    

    invoked_text = str(call_args[0][0])

    assert "front_door=on" in invoked_text

    assert vision_desc in invoked_text
