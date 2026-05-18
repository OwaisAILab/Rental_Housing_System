import re
from pydantic import BaseModel, ConfigDict, field_validator

class PasswordMixin(BaseModel):
    password: str

    @field_validator("password")
    @classmethod
    def validate_password(cls, v):
        if not (8 <= len(v) <= 16):
            raise ValueError("Password must be 8–16 characters long.")
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter.")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter.")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit.")
        if not re.search(r"[@$!%*?&#^_~]", v):
            raise ValueError("Password must contain at least one special character from (@$!%*?&#^_~).")
        return v
    
class House(BaseModel):
    id: int
    status: str
    model_config = ConfigDict(from_attributes=True)
