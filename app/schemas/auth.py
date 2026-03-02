from pydantic import BaseModel

class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    message: str
    full_name: str | None = None
    email: str | None = None
    access_token: str | None = None
    token_type: str | None = None
