from pydantic import BaseModel, Field
from typing import Literal, Optional

Source = Literal["email", "website", "reception", "engineer"]
Category = Literal["new_enquiry", "existing_service", "emergency_non_customer",
                   "supplier_marketing", "tender", "job_application", "other", "uncertain"]

class EnquiryIn(BaseModel):
    source: Source = "email"
    sender_name: Optional[str] = None
    sender_email: Optional[str] = None
    sender_phone: Optional[str] = None
    subject: str = ""
    body: str = Field(min_length=3)
    site_address: Optional[str] = None
    site_postcode: Optional[str] = None
    site_distance_miles: Optional[float] = Field(default=None, ge=0)
    estimated_value_gbp: Optional[float] = Field(default=None, ge=0)
    existing_customer_id: Optional[str] = None

class Classification(BaseModel):
    category: Category
    service_type: Optional[str] = None
    urgency: Literal["routine", "urgent", "emergency", "unknown"] = "unknown"
    confidence: float = Field(ge=0, le=1)
    extracted: dict = {}
    missing_fields: list[str] = []
    rationale: str = ""

class EnquiryOut(BaseModel):
    id: int
    category: str
    service_type: Optional[str]
    urgency: str
    assigned_to: Optional[str]
    status: str
    customer_match_id: Optional[str]
    service_area_status: str
    missing_fields: list[str]
    draft_status: Optional[str]
    created_at: str
