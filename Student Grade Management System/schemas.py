# se231114 sabahat arshad

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    full_name: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    role: str
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None


class ItemCreate(BaseModel):
    student_name: str
    student_id: str
    subject: str
    marks: int = Field(..., ge=0, le=100)
    grade: str
    semester: str
    academic_year: str


class ItemResponse(ItemCreate):
    id: int
    owner_id: int
    created_at: datetime

    class Config:
        from_attributes = True
