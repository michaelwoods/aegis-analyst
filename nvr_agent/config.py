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
    model: str
    fallback_model: str

class HomeAssistantConfig(BaseModel):
    url: str
    token: str
    sensor_entity: str = "sensor.frigate_ai_digest"

class SystemConfig(BaseModel):
    max_catchup_hours: int = 48
    batch_limit: int = 50

class AppConfig(BaseModel):
    frigate: FrigateConfig
    ollama: OllamaConfig
    home_assistant: HomeAssistantConfig
    system: SystemConfig

def load_config(config_path: str = "config.yaml") -> AppConfig:
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found at {config_path}")
    
    with open(config_path, "r") as f:
        raw_config = yaml.safe_load(f)
    
    return AppConfig(**raw_config)
