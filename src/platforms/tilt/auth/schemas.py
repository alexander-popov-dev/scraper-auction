from pydantic import BaseModel


class AccessTokenSchema(BaseModel):
    token: str
    expires_in: int | None = None


class RefreshTokenSchema(BaseModel):
    token: str
    expires_in: int | None = None

class AuthSchema(BaseModel):
    access_token: AccessTokenSchema
    refresh_token: RefreshTokenSchema
    storage_state: dict | None = None