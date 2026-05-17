from fastapi.testclient import TestClient
from sqlalchemy import select

from nps_platform.api.app import create_app
from nps_platform.business.persistence import initialize_business_data
from nps_platform.config import Settings
from nps_platform.db import make_session_factory
from nps_platform.models.business import BusinessResponse

CONFIG_PATH = "configs/nps_business/avatr_90day_v1.yaml"


def test_business_inspection_api_exposes_month_group_and_trace():
    settings = Settings()
    initialize_business_data(settings, config_path=CONFIG_PATH, reset=True)
    client = TestClient(create_app())

    months_response = client.get("/api/business/months")
    assert months_response.status_code == 200
    months = months_response.json()
    assert any(item["period_key"] == "2026-04" for item in months)

    product_groups_response = client.get("/api/business/groups?kind=product_attribute")
    assert product_groups_response.status_code == 200
    product_groups = product_groups_response.json()
    endurance = next(item for item in product_groups if item["name"] == "续航补能")
    assert endurance["group_kind"] == "product_attribute"

    children_response = client.get(f"/api/business/groups/{endurance['group_id']}/children")
    assert children_response.status_code == 200
    assert {item["name"] for item in children_response.json()} >= {"续航", "能耗"}

    parent_response = client.get(f"/api/business/groups/{endurance['group_id']}/parent")
    assert parent_response.status_code == 200
    assert parent_response.json()["name"] == "产品体验"

    fields_response = client.get(f"/api/business/groups/{endurance['group_id']}/fields")
    assert fields_response.status_code == 200
    assert {item["field_role"] for item in fields_response.json()} == {
        "nps",
        "judgment_basis_enum_array",
        "dissatisfaction_feedback_text",
    }

    session_factory = make_session_factory(settings.database_url)
    with session_factory() as session:
        survey_dispatch_id = session.scalars(
            select(BusinessResponse.survey_dispatch_id).limit(1)
        ).one()

    trace_response = client.get(f"/api/business/responses/{survey_dispatch_id}/trace")
    assert trace_response.status_code == 200
    trace = trace_response.json()
    assert trace["survey_dispatch_id"] == survey_dispatch_id
    assert trace["attributes"]["submitted_month"]
    assert "customer_number" not in trace["attributes"]
    assert "ip_address" not in trace["attributes"]
    assert trace["group_states"]
    assert trace["field_states"]
    assert trace["answers"]
