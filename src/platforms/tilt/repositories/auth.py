from src.database.redis.repositories.base_auth import BaseAuthRepository


class TiltAuthRepository(BaseAuthRepository):
    __prefix__ = "tilt"
