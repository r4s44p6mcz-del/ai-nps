from fastapi.testclient import TestClient

from nps_platform.api.app import create_app


def test_health_endpoint():
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_endurance_demo_endpoint():
    client = TestClient(create_app())

    response = client.get("/analysis/demo/endurance")

    assert response.status_code == 200
    body = response.json()
    assert body["subject"] == "续航补能"
    assert body["issue_card"]["title"] == "续航补能体验短板"


def test_survey_path_endpoint_exposes_branch_conditions():
    client = TestClient(create_app())

    response = client.get("/survey/demo/path")

    assert response.status_code == 200
    body = response.json()
    assert [edge["label"] for edge in body["edges"]] == [
        "0-8",
        "选择 产品体验",
        "0-8",
        "选择 续航补能",
        "0-8",
    ]
