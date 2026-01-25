import json
from unittest.mock import patch

import pytest

from agent import run_agent
from nvr_agent.config import (
    AppConfig,
    FrigateConfig,
    HomeAssistantConfig,
    MqttConfig,
    OllamaConfig,
    SystemConfig,
)
from tests.integration.mock_server import MockServer

# --- MQTT Mock (In-Memory for Integration Test) ---
# Since we don't want to spin up a real Mosquitto broker for this python-level integration test,
# we will patch the MQTT client in the app to just store messages in a list we can inspect.
# Ideally, for a "True" integration test, we'd use docker-compose with a real mosquitto container.
# But here we want to verify the Logic Pipeline (HTTP -> Logic -> MQTT Publish).


class MockMqttClient:
    def __init__(self):
        self.published_messages = []

    def username_pw_set(self, u, p):
        pass

    def connect(self, h, p, k):
        pass

    def loop_start(self):
        pass

    def loop_stop(self):
        pass

    def disconnect(self):
        pass

    def publish(self, topic, payload, retain=False):
        self.published_messages.append({"topic": topic, "payload": payload})


@pytest.fixture
def mock_infrastructure():
    # Start HTTP Mock Server
    server = MockServer(port=9090)
    server.start()
    yield server
    server.stop()


@pytest.fixture
def integration_config():
    # Config that points to our local MockServer
    return AppConfig(
        frigate=FrigateConfig(url="http://localhost:9090", cameras=["front_door"]),
        ollama=OllamaConfig(
            url="http://localhost:9090",
            vision_model="llava",
            text_model="llama3",
            fallback_model="moondream",
        ),
        mqtt=MqttConfig(broker="localhost", topic_prefix="test_agent"),
        home_assistant=HomeAssistantConfig(
            url="http://localhost:9090",
            token="test",
            context_entities=["binary_sensor.front_door"],
        ),
        system=SystemConfig(max_catchup_hours=1, batch_limit=1),
    )


def test_end_to_end_pipeline(mock_infrastructure, integration_config):
    """
    Simulates a full run:
    1. Agent starts.
    2. Fetches event from Mock Frigate.
    3. Fetches snapshot from Mock Frigate.
    4. Calls Mock Ollama (Vision) to describe snapshot.
    5. Calls Mock HA to get context.
    6. Calls Mock Ollama (Analyst) to generate report.
    7. Publishes result to Mock MQTT.
    """

    # We patch the MQTT Client to capture output, and load_config to inject our test config
    with (
        patch("nvr_agent.publisher.mqtt.Client") as MockMqttClass,
        patch("agent.load_config", return_value=integration_config),
    ):
        # Setup the mock MQTT instance
        mock_mqtt_instance = MockMqttClient()
        MockMqttClass.return_value = mock_mqtt_instance

        # EXECUTE THE AGENT
        run_agent()

        # VERIFY OUTPUT
        messages = mock_mqtt_instance.published_messages
        assert len(messages) > 0, "Agent did not publish any MQTT messages"

        # Find the main attributes payload
        attr_msg = next(
            (m for m in messages if m["topic"].endswith("/digest/attributes")), None
        )
        assert attr_msg is not None

        data = json.loads(attr_msg["payload"])

        # Check Core Pipeline Results
        assert data["total_events_scanned"] == 1
        assert "person" in data["statistics"]

        # Check Reasoning/Analyst Output
        # Our mock server returns specific text when it sees the Analyst prompt
        assert (
            "Door opened" in data["daily_report"] or "Summary" in data["daily_report"]
        )

        print("\n--- Integration Test Success! ---")
        print(f"Report Generated: {data['daily_report']}")
