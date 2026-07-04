from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1)


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=50, pattern=r"^[a-zA-Z0-9_\u4e00-\u9fff]+$")
    password: str = Field(..., min_length=6, max_length=128)
    confirm_password: str = Field(..., min_length=6)
    real_name: str = Field(default="", max_length=100)
    role: str = Field(default="user")


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class UserInfo(BaseModel):
    user_id: int
    username: str
    real_name: str
    role: str

    class Config:
        from_attributes = True
