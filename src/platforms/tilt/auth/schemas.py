from pydantic import BaseModel


class AccessTokenSchema(BaseModel):
    token: str
    expires_in: int


class RefreshTokenSchema(BaseModel):
    token: str
