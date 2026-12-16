"""Register every ORM model so ``Base.metadata`` is complete for alembic."""

from src.platforms.tilt.scrapers import models as tilt_models  # noqa: F401
