from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


ALLOWED_CATEGORIES = [
    "D00 - Longitudinal Crack",
    "D10 - Transverse Crack",
    "D20 - Alligator Crack",
    "D40 - Pothole",
    "Unclassified",
]
ALLOWED_SEVERITIES = ["Low", "Medium", "High", "Critical"]
ALLOWED_STATUSES = ["Pending", "Under Review", "In Progress", "Resolved", "Rejected"]


class BoundingBoxOut(BaseModel):
    class_id: int
    label: str
    damage_code: str
    confidence: float
    bbox_xyxy: List[float]


class DetectionResponse(BaseModel):
    detection_id: str
    model_status: str
    model_name: str
    is_custom_road_model: bool
    message: str
    image_width: int
    image_height: int
    raw_image_url: str
    annotated_image_url: str
    primary_category: str
    max_confidence: Optional[float] = None
    detections: List[BoundingBoxOut] = []


class ReportCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=3000)
    damage_category: str = Field(default="Unclassified")
    severity: str = Field(default="Medium")
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    address: Optional[str] = Field(default=None, max_length=255)
    ward: Optional[str] = Field(default=None, max_length=120)
    detection_id: Optional[str] = None


class ReportStatusUpdate(BaseModel):
    status: str
    comment: Optional[str] = Field(default=None, max_length=1000)


class MunicipalNoteCreate(BaseModel):
    note: str = Field(..., min_length=2, max_length=2000)
    is_internal: bool = False


class ReportImageOut(BaseModel):
    id: int
    image_type: str
    file_path: str
    url: str
    storage_provider: str
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class StatusHistoryOut(BaseModel):
    id: int
    old_status: Optional[str] = None
    new_status: str
    changed_by: Optional[int] = None
    comment: Optional[str] = None
    changed_at: datetime

    model_config = {"from_attributes": True}


class MunicipalNoteOut(BaseModel):
    id: int
    author_id: int
    author_name: Optional[str] = None
    note: str
    is_internal: bool
    created_at: datetime


class ReportOut(BaseModel):
    id: int
    report_code: str
    citizen_id: int
    citizen_name: Optional[str] = None
    title: str
    description: str
    damage_category: str
    severity: str
    status: str
    latitude: float
    longitude: float
    address: Optional[str] = None
    ward: Optional[str] = None
    ai_confidence: Optional[float] = None
    ai_model_used: Optional[str] = None
    ai_prediction_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    images: List[ReportImageOut] = []
    status_history: List[StatusHistoryOut] = []
    municipal_notes: List[MunicipalNoteOut] = []
    ai_metadata: Optional[Dict[str, Any]] = None


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: Optional[str] = None


class ChatSource(BaseModel):
    document: str
    title: str
    score: float
    snippet: str


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    provider: str
    sources: List[ChatSource] = []

