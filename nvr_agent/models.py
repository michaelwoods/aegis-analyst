from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class FrigateEvent(BaseModel):
    id: str
    label: str
    camera: str
    start_time: float
    end_time: Optional[float] = None
    top_score: Optional[float] = None
    false_positive: Optional[bool] = None
    zones: List[str] = Field(default_factory=list)
    thumbnail: Optional[str] = None
    has_snapshot: bool = False
    has_clip: bool = False

class HaContext(BaseModel):
    entity_id: str
    state: str
    last_changed: str
    attributes: Optional[Dict[str, Any]] = None

class EnrichedEvent(BaseModel):
    event: FrigateEvent
    description: str
    context: Dict[str, List[Dict[str, Any]]] # Keeping context raw for now as HA history structure is complex
    time_str: str
