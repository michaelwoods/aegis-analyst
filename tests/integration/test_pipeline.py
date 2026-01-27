import json
import os
from unittest.mock import patch

import pytest

from agent import run_agent
from aegis_analyst.config import (
    AppConfig,
    FrigateConfig,
    HomeAssistantConfig,
    MqttConfig,
    OllamaConfig,
    SystemConfig,
)
from aegis_analyst.persistence import PersistenceManager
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
        frigate=FrigateConfig(
            url="http://localhost:9090", 
            cameras=["front_door"],
            write_back_enabled=True,
            write_back_target="sub_label"
        ),
        ollama=OllamaConfig(
            url="http://localhost:9090",
            vision_model="llava",
            text_model="llama3",
            fallback_model="moondream",
        ),
        mqtt=MqttConfig(broker="localhost", topic_prefix="aegis_test"),
        home_assistant=HomeAssistantConfig(
            url="http://localhost:9090",
            token="test",
            context_entities=["binary_sensor.front_door"],
        ),
        system=SystemConfig(max_catchup_hours=1, batch_limit=10, frames_per_event=3, polling_interval_minutes=2),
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
    db_path = "tests/integration_test.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    
    real_persistence = PersistenceManager(db_path)

    with (
        patch("aegis_analyst.publisher.mqtt.Client") as MockMqttClass,
        patch("agent.load_config", return_value=integration_config),
        patch("agent.PersistenceManager", return_value=real_persistence),
    ):
        # Setup the mock MQTT instance
        mock_mqtt_instance = MockMqttClient()
        MockMqttClass.return_value = mock_mqtt_instance

        # EXECUTE THE AGENT
        # We patch time.sleep to break the infinite loop after one iteration
        with patch("time.sleep", side_effect=KeyboardInterrupt):
            try:
                run_agent()
            except KeyboardInterrupt:
                pass

        # VERIFY OUTPUT
        messages = mock_mqtt_instance.published_messages
        assert len(messages) > 0, "Agent did not publish any MQTT messages"
        
        # Verify event was persisted
        assert real_persistence.is_review_processed("rev_1")

        # Find the report attributes payload
        report_msg = next((m for m in messages if m["topic"].endswith("/daily_security_report/attributes")), None)
        assert report_msg is not None
        
        report_data = json.loads(report_msg["payload"])
        assert "Door opened" in report_data["content"] or "Summary" in report_data["content"]

        # Find statistics payload (now based on severity: alert, detection, etc)
        stat_msg = next((m for m in messages if m["topic"].endswith("/alert_count/state")), None)
        assert stat_msg is not None
        assert stat_msg["payload"] == "1"

        # VERIFY HIGHLIGHT CAMERA (GIF or WebP)
        highlight_msg = next((m for m in messages if m["topic"].endswith("/highlight/image")), None)
        assert highlight_msg is not None
        assert len(highlight_msg["payload"]) > 0
        # Verify it's either a GIF (GIF8) or a WebP (RIFF....WEBP)
        payload = highlight_msg["payload"]
        is_gif = payload.startswith(b"GIF8")
        is_webp = payload.startswith(b"RIFF") and b"WEBP" in payload[8:16]
        assert is_gif or is_webp, f"Payload was neither GIF nor WebP: {payload[:20]!r}"
        
        print("\n--- Integration Test Success! ---")
        print(f"Report Generated: {report_data['content']}")
