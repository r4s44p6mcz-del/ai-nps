from nps_platform import models as _models  # noqa: F401
from nps_platform.business.persistence import initialize_business_data
from nps_platform.config import Settings
from nps_platform.db import Base, make_session_factory
from nps_platform.models.business import (
    BusinessGroup,
    BusinessResponse,
    FieldOption,
    GroupField,
    ResponseAttribute,
)

CONFIG_PATH = "configs/nps_business/avatr_90day_v1.yaml"


def test_business_tables_are_registered():
    expected_tables = {
        "nps_business.business_model",
        "nps_business.attribute_field",
        "nps_business.business_group",
        "nps_business.group_field",
        "nps_business.field_option",
        "nps_business.route_rule",
        "nps_business.route_rule_target",
        "nps_business.response",
        "nps_business.response_attribute",
        "nps_business.response_group_state",
        "nps_business.response_field_state",
        "nps_business.answer",
        "nps_business.answer_choice_item",
    }

    assert expected_tables.issubset(set(Base.metadata.tables))


def test_initialize_business_data_persists_canonical_90day_model():
    summary = initialize_business_data(
        Settings(),
        config_path=CONFIG_PATH,
        reset=True,
    )

    assert summary["response_count"] == 8601
    assert summary["group_count"] >= 50
    assert summary["field_count"] >= 50

    session_factory = make_session_factory(Settings().database_url)
    with session_factory() as session:
        assert session.query(BusinessResponse).count() == 8601
        assert session.query(BusinessResponse.survey_dispatch_id).distinct().count() == 8601
        assert session.query(GroupField).filter_by(source_column_name="问卷下发ID").count() == 0
        assert session.query(ResponseAttribute.submitted_month).distinct().count() >= 9
        endurance = (
            session.query(BusinessGroup)
            .filter_by(group_code="endurance_recharge")
            .one()
        )
        assert endurance.name == "续航补能"
        basis_count = (
            session.query(BusinessGroup)
            .filter_by(group_kind="product_attribute_basis")
            .count()
        )
        assert basis_count >= 39
        assert session.query(FieldOption).count() > 0
