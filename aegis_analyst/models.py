from typing import Any, Optional

from pydantic import BaseModel, Field, ConfigDict


class FrigateEvent(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    label: str
    sub_label: Optional[str] = None
    frigate_description: Optional[str] = Field(None, alias="description")
    camera: str
    start_time: float
    end_time: Optional[float] = None
    top_score: Optional[float] = None
    false_positive: Optional[bool] = None
    zones: list[str] = Field(default_factory=list)
    thumbnail: Optional[str] = None
    has_snapshot: bool = False
    has_clip: bool = False


class HaContext(BaseModel):
    entity_id: str
    state: str
    last_changed: str
    attributes: Optional[dict[str, Any]] = None


class EnrichedEvent(BaseModel):
    event: FrigateEvent
    description: str
    context: dict[
        str, list[dict[str, Any]]
    ]  # Keeping context raw for now as HA history structure is complex
    time_str: str
