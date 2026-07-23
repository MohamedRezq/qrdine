from pydantic import BaseModel, EmailStr


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = 'bearer'


class LoginResponse(TokenPair):
    staff_id: str
    name: str
    role: str
    tenant_id: str


class RefreshRequest(BaseModel):
    refresh_token: str


class OtpRequest(BaseModel):
    phone: str


class OtpVerify(BaseModel):
    phone: str
    otp: str
    tenant_slug: str
    referral_code: str | None = None
