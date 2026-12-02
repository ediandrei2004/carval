from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterInput(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=10, max_length=128)  # length beats complexity rules (NIST SP 800-63B)
    display_name: str = Field(..., min_length=2, max_length=80)


class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(..., max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    display_name: str
    created_at: datetime
