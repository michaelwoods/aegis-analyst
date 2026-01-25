from typing import List, Optional
from pydantic import BaseModel, Field
import yaml
import os

class FrigateConfig(BaseModel):
    url: str
    cameras: Optional[List[str]] = None
    zones: Optional[List[str]] = None

class OllamaConfig(BaseModel):
    url: str
    vision_model: str = Field(..., description="VLM for image analysis (e.g. llava)")
    text_model: str = Field(..., description="LLM for report synthesis (e.g. llama3)")
    fallback_model: str

class HomeAssistantConfig(BaseModel):
    url: str
    token: str
    context_entities: List[str] = Field(default_factory=list)

class MqttConfig(BaseModel):
    broker: str
    port: int = 1883
    username: Optional[str] = None
    password: Optional[str] = None
    discovery_prefix: str = "homeassistant"
    topic_prefix: str = "nvr_agent"

class SystemConfig(BaseModel):
    max_catchup_hours: int = 48
    batch_limit: int = 50
    frames_per_event: int = 1

class AppConfig(BaseModel):
    frigate: FrigateConfig
    ollama: OllamaConfig
    mqtt: MqttConfig
    home_assistant: HomeAssistantConfig
    system: SystemConfig

def load_config(config_path: str = "config.yaml") -> AppConfig:
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found at {config_path}")
    
    with open(config_path, "r") as f:
        raw_config = yaml.safe_load(f)
    
    return AppConfig(**raw_config)
