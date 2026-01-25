import os
from typing import Optional

import yaml
from pydantic import BaseModel, Field


class FrigateConfig(BaseModel):
    url: str
    cameras: Optional[list[str]] = None
    zones: Optional[list[str]] = None
    write_back_enabled: bool = Field(default=False)
    write_back_target: str = Field(default="sub_label", description="Target field: 'sub_label' or 'description'")


class OllamaConfig(BaseModel):
    url: str
    vision_model: str = Field(..., description="VLM for image analysis (e.g. llava)")
    text_model: str = Field(..., description="LLM for report synthesis (e.g. llama3)")
    fallback_model: str


class HomeAssistantConfig(BaseModel):
    url: str
    token: str
    context_entities: list[str] = Field(default_factory=list)


class MqttConfig(BaseModel):
    broker: str
    port: int = 1883
    username: Optional[str] = None
    password: Optional[str] = None
    discovery_prefix: str = "homeassistant"
    topic_prefix: str = "aegis_analyst"


class SystemConfig(BaseModel):
    max_catchup_hours: int = 48
    batch_limit: int = 100
    frames_per_event: int = 1
    polling_interval_minutes: int = Field(2, gt=0)
    max_concurrent_tasks: int = 3


class AppConfig(BaseModel):
    frigate: FrigateConfig
    ollama: OllamaConfig
    mqtt: MqttConfig
    home_assistant: HomeAssistantConfig
    system: SystemConfig


def load_config(config_path: str = "config.yaml") -> AppConfig:
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found at {config_path}")

    with open(config_path) as f:
        raw_config = yaml.safe_load(f)

    return AppConfig(**raw_config)
