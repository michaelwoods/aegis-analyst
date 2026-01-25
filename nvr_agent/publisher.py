import json
import paho.mqtt.client as mqtt
from typing import Dict, Any
from nvr_agent.config import MqttConfig

class MqttPublisher:
    def __init__(self, config: MqttConfig):
        self.config = config
        self.client = mqtt.Client()
        
        if config.username and config.password:
            self.client.username_pw_set(config.username, config.password)
            
        try:
            self.client.connect(config.broker, config.port, 60)
            self.client.loop_start()
            print(f"Connected to MQTT broker at {config.broker}:{config.port}")
            self._publish_discovery()
        except Exception as e:
            print(f"Failed to connect to MQTT broker: {e}")

    def _publish_discovery(self):
        """
        Publishes Home Assistant MQTT Discovery payloads.
        """
        base_topic = f"{self.config.discovery_prefix}/sensor/nvr_agent"
        
        # Main Digest Sensor
        digest_config = {
            "name": "NVR AI Digest",
            "state_topic": f"{self.config.topic_prefix}/digest/state",
            "json_attributes_topic": f"{self.config.topic_prefix}/digest/attributes",
            "unique_id": "nvr_agent_digest",
            "icon": "mdi:cctv-off",
            "device": self._get_device_info()
        }
        
        self.client.publish(
            f"{base_topic}/digest/config",
            json.dumps(digest_config),
            retain=True
        )

    def _get_device_info(self):
        return {
            "identifiers": ["nvr_agent_service"],
            "name": "NVR AI Agent",
            "model": "Frigate LLM Bridge",
            "manufacturer": "NVR Agent",
            "sw_version": "1.0.0"
        }

    def publish(self, state: str, attributes: Dict[str, Any]):
        """
        Publish state and attributes to MQTT topics.
        """
        # Publish State
        self.client.publish(
            f"{self.config.topic_prefix}/digest/state",
            state,
            retain=True
        )
        
        # Publish Attributes
        self.client.publish(
            f"{self.config.topic_prefix}/digest/attributes",
            json.dumps(attributes),
            retain=True
        )

    def disconnect(self):
        self.client.loop_stop()
        self.client.disconnect()