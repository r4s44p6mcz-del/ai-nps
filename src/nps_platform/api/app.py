from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from nps_platform.api.routes_ai import router as ai_router
from nps_platform.api.routes_analysis import router as analysis_router
from nps_platform.api.routes_business import router as business_router
from nps_platform.api.routes_survey import router as survey_router
from nps_platform.api.routes_workbench import router as workbench_router
from nps_platform.schemas.api import HealthResponse


def create_app() -> FastAPI:
    app = FastAPI(title="AI Native NPS Platform", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(status="ok")

    app.include_router(survey_router)
    app.include_router(analysis_router)
    app.include_router(ai_router)
    app.include_router(workbench_router)
    app.include_router(business_router)
    return app


app = create_app()
