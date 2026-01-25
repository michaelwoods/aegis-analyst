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

def test_generate_report(analyst):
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

    # Debugging: Check if invoke was called
    if not analyst.llm.invoke.called:
        # Maybe __call__ was used?
        assert analyst.llm.called, "Neither invoke nor __call__ was used on the LLM mock"
        call_args = analyst.llm.call_args
    else:
        call_args = analyst.llm.invoke.call_args

    invoked_arg = call_args[0][0]
    # Handle StringPromptValue which is passed by LangChain 0.3+
    if hasattr(invoked_arg, "text"):
        invoked_text = invoked_arg.text
    else:
        invoked_text = str(invoked_arg)

    assert "EVENT LOG:" in invoked_text
    assert "[2026-01-24 12:00:00]" in invoked_text
    assert "front_door: person" in invoked_text