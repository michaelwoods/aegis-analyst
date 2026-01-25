import json
import logging
import os

import paho.mqtt.client as mqtt

from aegis_analyst.config import MqttConfig

logger = logging.getLogger(__name__)

CACHE_FILE = ".mqtt_discovery_cache.json"


class MqttPublisher:
    def __init__(self, config: MqttConfig):
        self.config = config
        self.client = mqtt.Client()
        self._discovered_keys: set[str] = self._load_cache()

        if config.username and config.password:
            self.client.username_pw_set(config.username, config.password)

        try:
            self.client.connect(config.broker, config.port, 60)
            self.client.loop_start()
            logger.info(f"Connected to MQTT broker at {config.broker}:{config.port}")
            self._publish_main_sensors()
        except Exception as e:
            logger.error(f"Failed to connect to MQTT broker: {e}")

    def _load_cache(self) -> set[str]:
        if os.path.exists(CACHE_FILE):
            try:
                with open(CACHE_FILE, "r") as f:
                    return set(json.load(f))
            except Exception as e:
                logger.warning(f"Failed to load MQTT discovery cache: {e}")
        return set()

    def _save_cache(self):
        try:
            with open(CACHE_FILE, "w") as f:
                json.dump(list(self._discovered_keys), f)
        except Exception as e:
            logger.warning(f"Failed to save MQTT discovery cache: {e}")

    def _get_device_info(self):
        return {
            "identifiers": ["aegis_analyst_service"],
            "name": "Aegis Analyst",
            "model": "Frigate LLM Bridge",
            "manufacturer": "NVR Agent",
            "sw_version": "1.0.0",
        }

    def _publish_main_sensors(self):
        """Publish discovery for the static sensors (Status, Report)."""
        # 1. Main Status Sensor
        self._publish_discovery_payload(
            component="sensor",
            object_id="status",
            name="Status",
            icon="mdi:eye-check",
        )
        
        # 2. Daily Report Sensor (Attributes contain the text)
        self._publish_discovery_payload(
            component="sensor",
            object_id="daily_security_report",
            name="Daily Security Report",
            icon="mdi:script-text",
        )

    def _publish_stat_sensor(self, label: str, camera: str | None = None):
        """
        Dynamically publish discovery for a statistic (e.g. person count).
        
        This allows Home Assistant to automatically create a sensor for every new object type
        detected by the agent without manual configuration.
        """
        if camera:
            object_id = f"{camera}_{label}_count"
            name = f"{camera.replace('_', ' ').capitalize()} {label.capitalize()} Count"
        else:
            object_id = f"{label}_count"
            name = f"{label.capitalize()} Count"

        if object_id in self._discovered_keys:
            return
        
        self._publish_discovery_payload(
            component="sensor",
            object_id=object_id,
            name=name,
            icon="mdi:counter",
            state_class="measurement", # Allows long-term statistics graphing in HA
        )
        self._discovered_keys.add(object_id)
        self._save_cache()

    def _publish_discovery_payload(self, component: str, object_id: str, name: str, icon: str, state_class: str | None = None):
        """Generic discovery publisher."""
        topic = f"{self.config.discovery_prefix}/{component}/aegis_analyst/{object_id}/config"
        
        payload = {
            "name": name,
            "state_topic": f"{self.config.topic_prefix}/{object_id}/state",
            "unique_id": f"aegis_analyst_{object_id}",
            "device": self._get_device_info(),
            "icon": icon,
            "availability_topic": f"{self.config.topic_prefix}/status",
        }
        
        if object_id == "daily_security_report":
             payload["json_attributes_topic"] = f"{self.config.topic_prefix}/{object_id}/attributes"

        if state_class:
            payload["state_class"] = state_class

        self.client.publish(topic, json.dumps(payload), retain=True)

    def _clear_discovery_payload(self, component: str, object_id: str):
        """Clear discovery payload to remove entity from Home Assistant."""
        topic = f"{self.config.discovery_prefix}/{component}/aegis_analyst/{object_id}/config"
        logger.info(f"Clearing discovery payload for {object_id} (Topic: {topic})")
        self.client.publish(topic, "", retain=True)

    def cleanup_orphaned_stats(self, current_ids: set[str]):
        """
        Identify and remove sensors for labels/cameras that are no longer being tracked.
        """
        # We only cleanup dynamically created stat sensors
        static_ids = {"status", "daily_security_report"}
        
        dynamic_keys = self._discovered_keys - static_ids
        orphaned = dynamic_keys - current_ids
        
        if not orphaned:
            return

        logger.info(f"Cleaning up {len(orphaned)} orphaned MQTT entities: {orphaned}")
        for object_id in orphaned:
            self._clear_discovery_payload("sensor", object_id)
            self._discovered_keys.remove(object_id)
        
        self._save_cache()

    def publish_run(self, report: str, global_stats: dict[str, int], camera_stats: dict[str, dict[str, int]], total_events: int):
        """
        Publish the results of a run to multiple entities.
        """
        # Mark as Available
        self.client.publish(f"{self.config.topic_prefix}/status", "online", retain=True)

        # 1. Prepare set of current valid IDs for cleanup
        current_ids = set()
        for label in global_stats.keys():
            current_ids.add(f"{label}_count")
        for camera, labels in camera_stats.items():
            for label in labels.keys():
                current_ids.add(f"{camera}_{label}_count")

        # 2. Cleanup orphaned entities BEFORE publishing new ones
        self.cleanup_orphaned_stats(current_ids)

        # 3. Update Status
        self.client.publish(
            f"{self.config.topic_prefix}/status/state", 
            f"Processed {total_events} events", 
            retain=True
        )

        # 4. Update Report
        self.client.publish(
            f"{self.config.topic_prefix}/daily_security_report/state", 
            "Available", 
            retain=True
        )
        self.client.publish(
            f"{self.config.topic_prefix}/daily_security_report/attributes", 
            json.dumps({"content": report}), 
            retain=True
        )

        # 5. Update Global Statistics
        for label, count in global_stats.items():
            self._publish_stat_sensor(label)
            self.client.publish(
                f"{self.config.topic_prefix}/{label}_count/state", 
                str(count), 
                retain=True
            )
            
        # 6. Update Camera Statistics
        for camera, labels in camera_stats.items():
            for label, count in labels.items():
                self._publish_stat_sensor(label, camera=camera)
                self.client.publish(
                    f"{self.config.topic_prefix}/{camera}_{label}_count/state", 
                    str(count), 
                    retain=True
                )

    def disconnect(self):
        self.client.publish(f"{self.config.topic_prefix}/status", "offline", retain=True)
        self.client.loop_stop()
        self.client.disconnect()