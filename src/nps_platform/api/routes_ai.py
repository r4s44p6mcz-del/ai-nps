from __future__ import annotations

from fastapi import APIRouter

from nps_platform.api.db_readers import harness_from_db, harness_from_settings
from nps_platform.config import Settings
from nps_platform.schemas.api import AiHarnessDemoResponse

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/demo/harness", response_model=AiHarnessDemoResponse)
def demo_harness() -> AiHarnessDemoResponse:
    settings = Settings()
    try:
        db_response = harness_from_db(settings)
        if db_response is not None:
            return db_response
    except Exception:
        pass
    return harness_from_settings(settings)
