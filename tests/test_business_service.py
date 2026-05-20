from datetime import datetime

from nps_platform.business.persistence import (
    ensure_business_schema,
    initialize_business_data,
    reset_business_data,
)
from nps_platform.config import Settings
from nps_platform.db import session_scope
from nps_platform.models.business import BusinessGroup, BusinessModel
from nps_platform.services.business import BusinessInspectionService


def test_business_inspection_lists_only_latest_business_model_groups():
    settings = Settings()
    try:
        with session_scope(settings.database_url) as session:
            ensure_business_schema(session)
            reset_business_data(session)
            old_model = BusinessModel(
                model_key="avatr_nps_90day",
                version="v1",
                source_sheet_name="90天NPS源数据",
                config_hash="old",
                created_at=datetime(2026, 1, 1),
            )
            new_model = BusinessModel(
                model_key="avatr_nps_90day",
                version="v1",
                source_sheet_name="90天NPS源数据",
                config_hash="new",
                created_at=datetime(2026, 2, 1),
            )
            session.add_all([old_model, new_model])
            session.flush()
            session.add_all(
                [
                    BusinessGroup(
                        model_id=old_model.id,
                        group_code="overall",
                        group_kind="root",
                        name="旧综合",
                        business_domain="综合",
                        group_path_json=["旧综合"],
                        depth=0,
                        ordinal=1,
                        materialization_rule_json={},
                    ),
                    BusinessGroup(
                        model_id=new_model.id,
                        group_code="overall",
                        group_kind="root",
                        name="综合",
                        business_domain="综合",
                        group_path_json=["综合"],
                        depth=0,
                        ordinal=1,
                        materialization_rule_json={},
                    ),
                ]
            )

        groups = BusinessInspectionService(settings.database_url).list_groups()

        assert [group.name for group in groups] == ["综合"]
    finally:
        initialize_business_data(settings, config_path="configs/nps_business/avatr_90day_v1.yaml", reset=True)
