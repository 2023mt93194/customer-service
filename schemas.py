from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime

class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    phone: str = Field(..., pattern=r'^\+?[1-9]\d{9,14}$')
    kyc_status: Optional[str] = Field(default="PENDING", pattern="^(PENDING|VERIFIED|REJECTED)$")

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Om Patel",
                "email": "om.patel2@example.com",
                "phone": "9211755002",
                "kyc_status": "PENDING"
            }
        }

class CustomerUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, pattern=r'^\+?[1-9]\d{9,14}$')
    kyc_status: Optional[str] = Field(None, pattern="^(PENDING|VERIFIED|REJECTED)$")

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Om Patel Updated",
                "kyc_status": "VERIFIED"
            }
        }

class CustomerResponse(BaseModel):
    customer_id: str
    name: str
    email: str
    phone: str
    kyc_status: str
    created_at: datetime

    class Config:
        from_attributes = True

class CustomerListResponse(BaseModel):
    customers: List[CustomerResponse]
    total: int
    skip: int
    limit: int

class HealthResponse(BaseModel):
    status: str
    service: str
    timestamp: str