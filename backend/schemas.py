from typing import Optional
from pydantic import BaseModel


class ChatRequest(BaseModel):
    session_id: Optional[int] = None
    message: str
    context: Optional[str] = None
    context_id: Optional[str] = None
    content_type: Optional[str] = None
    analysis_depth: Optional[str] = "Detailed"
    include_differential: Optional[bool] = True
    patient_friendly: Optional[bool] = False


class SessionCreate(BaseModel):
    title: Optional[str] = None


class ProfileUpdate(BaseModel):
    name: str
