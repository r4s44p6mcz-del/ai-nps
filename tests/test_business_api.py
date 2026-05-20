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
    april_count = next(item["response_count"] for item in months if item["period_key"] == "2026-04")

    filter_response = client.get("/api/business/filter-options?month=2026-04")
    assert filter_response.status_code == 200
    filter_sections = {item["key"]: item for item in filter_response.json()}
    assert {"vehicle_model", "region", "platform_type", "gender"} <= set(filter_sections)
    assert "customer_number" not in filter_sections
    vehicle_option = next(
        option
        for option in filter_sections["vehicle_model"]["options"]
        if 0 < option["count"] < april_count
    )

    product_groups_response = client.get("/api/business/groups?kind=product_attribute")
    assert product_groups_response.status_code == 200
    product_groups = product_groups_response.json()
    endurance = next(item for item in product_groups if item["name"] == "续航补能")
    assert endurance["group_kind"] == "product_attribute"

    all_groups_response = client.get("/api/business/groups?month=2026-04")
    assert all_groups_response.status_code == 200
    group_codes = [item["group_code"] for item in all_groups_response.json()]
    assert group_codes.index("after_sales") < group_codes.index("maintenance_service")
    assert group_codes.index("after_sales_support") < group_codes.index("brand_image")
    assert group_codes.index("product_quality") < group_codes.index("actual_quality_issue")
    assert group_codes.index("quality_concern") < group_codes.index("product_experience")

    april_groups_response = client.get(
        "/api/business/groups",
        params={"kind": "product_attribute", "month": "2026-04"},
    )
    assert april_groups_response.status_code == 200
    filtered_groups_response = client.get(
        "/api/business/groups",
        params={
            "kind": "product_attribute",
            "month": "2026-04",
            "vehicle_model": vehicle_option["value"],
        },
    )
    assert filtered_groups_response.status_code == 200
    april_groups = {item["group_id"]: item for item in april_groups_response.json()}
    filtered_groups = {item["group_id"]: item for item in filtered_groups_response.json()}
    assert filtered_groups.keys() == april_groups.keys()
    assert all(
        filtered_groups[group_id]["reached_count"] <= april_groups[group_id]["reached_count"]
        for group_id in april_groups
    )
    assert any(
        filtered_groups[group_id]["reached_count"] < april_groups[group_id]["reached_count"]
        for group_id in april_groups
    )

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

    responses_response = client.get(
        f"/api/business/groups/{endurance['group_id']}/responses",
        params={
            "month": "2026-04",
            "vehicle_model": vehicle_option["value"],
            "include_answers": "true",
            "limit": 20,
        },
    )
    assert responses_response.status_code == 200
    response_rows = responses_response.json()
    assert response_rows
    assert "field_values" in response_rows[0]
    assert fields_response.json()[0]["field_id"] in response_rows[0]["field_values"]

    nps_response = client.get(
        f"/api/business/groups/{endurance['group_id']}/nps",
        params={"month": "2026-04", "vehicle_model": vehicle_option["value"]},
    )
    assert nps_response.status_code == 200
    nps_payload = nps_response.json()
    assert nps_payload["group_id"] == endurance["group_id"]
    assert nps_payload["selected_month"] == "2026-04"
    assert nps_payload["current"]["month"] == "2026-04"
    assert nps_payload["current"]["sample_count"] > 0
    assert (
        nps_payload["current"]["promoter_count"]
        + nps_payload["current"]["passive_count"]
        + nps_payload["current"]["detractor_count"]
        == nps_payload["current"]["sample_count"]
    )
    assert -100 <= nps_payload["current"]["nps"] <= 100
    assert any(item["month"] == "2026-04" for item in nps_payload["trend"])
    assert {item["name"] for item in nps_payload["children"]} >= {"续航", "能耗"}
    child_month = nps_payload["children"][0]["months"][0]
    assert {"nps", "promoter_rate", "passive_rate", "detractor_rate"} <= set(child_month)

    catalog_response = client.get(
        "/api/business/nps-catalog",
        params={"month": "2026-04", "vehicle_model": vehicle_option["value"]},
    )
    assert catalog_response.status_code == 200
    catalog_payload = catalog_response.json()
    assert catalog_payload["selected_month"] == "2026-04"
    assert "2026-04" in catalog_payload["months"]
    summaries_by_code = {item["group_code"]: item for item in catalog_payload["groups"]}
    assert {"overall", "sales_service", endurance["group_code"]} <= set(summaries_by_code)
    assert summaries_by_code[endurance["group_code"]]["current"]["month"] == "2026-04"
    assert {item["name"] for item in summaries_by_code["overall"]["children"]} >= {
        "销售服务",
        "产品体验",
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
