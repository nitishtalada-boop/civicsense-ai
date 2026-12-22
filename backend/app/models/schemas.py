from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator

from app.config import CATEGORIES, URGENCY_LEVELS


class ComplaintCreate(BaseModel):
    citizen_name: Optional[str] = Field(default=None, max_length=120)
    title: str = Field(..., min_length=4, max_length=180)
    description: str = Field(..., min_length=10, max_length=2500)
    category: str = Field(..., max_length=60)
    location: str = Field(..., min_length=2, max_length=120)
    landmark: Optional[str] = Field(default=None, max_length=160)
    submitted_date: Optional[str] = None
    urgency: str = Field(default="Medium")
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    image_path: Optional[str] = None

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        v = v.strip()
        if v not in CATEGORIES:
            return "Other civic issues"
        return v

    @field_validator("urgency")
    @classmethod
    def validate_urgency(cls, v: str) -> str:
        v = v.strip().capitalize()
        if v not in URGENCY_LEVELS:
            raise ValueError(f"Urgency must be one of {URGENCY_LEVELS}")
        return v


class SemanticCompareRequest(BaseModel):
    complaint_a_title: Optional[str] = ""
    complaint_a_description: str = Field(..., min_length=5, max_length=2500)
    complaint_a_location: Optional[str] = ""
    complaint_a_lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    complaint_a_lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    complaint_b_title: Optional[str] = ""
    complaint_b_description: str = Field(..., min_length=5, max_length=2500)
    complaint_b_location: Optional[str] = ""
    complaint_b_lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    complaint_b_lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    threshold: float = Field(default=0.75, ge=0.30, le=0.98)
    geo_enabled: bool = True
    geo_same_radius_m: float = Field(default=400.0, ge=50.0, le=10000.0)
    geo_max_radius_m: float = Field(default=1500.0, ge=100.0, le=50000.0)


class ClusteringRunRequest(BaseModel):
    threshold: float = Field(default=0.75, ge=0.40, le=0.95)
    geo_enabled: Optional[bool] = None
    geo_same_radius_m: Optional[float] = Field(default=None, ge=50.0, le=10000.0)
    geo_max_radius_m: Optional[float] = Field(default=None, ge=100.0, le=50000.0)
    dataset_id: Optional[int] = None


class PriorityConfigUpdate(BaseModel):
    frequency_weight: float = Field(..., ge=0.0, le=1.0)
    urgency_weight: float = Field(..., ge=0.0, le=1.0)
    geographic_impact_weight: float = Field(..., ge=0.0, le=1.0)
    critical_min: float = Field(default=75.0, ge=50.0, le=99.0)
    high_min: float = Field(default=55.0, ge=25.0, le=90.0)
    medium_min: float = Field(default=35.0, ge=10.0, le=75.0)
    geo_enabled: bool = True
    geo_same_radius_m: float = Field(default=400.0, ge=50.0, le=10000.0)
    geo_max_radius_m: float = Field(default=1500.0, ge=100.0, le=50000.0)


class EvaluationRunRequest(BaseModel):
    run_id: Optional[int] = None
    eval_mode: str = Field(default="cluster_co_membership")

    @field_validator("eval_mode")
    @classmethod
    def validate_mode(cls, v: str) -> str:
        allowed = {"cluster_co_membership", "pairwise_threshold"}
        if v not in allowed:
            raise ValueError(f"eval_mode must be one of {sorted(allowed)}")
        return v


class GenericResponse(BaseModel):
    status: str = "ok"
    data: Any
    meta: Dict[str, Any] = Field(default_factory=dict)
