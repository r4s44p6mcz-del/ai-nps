from __future__ import annotations

from sqlalchemy import func, select

from nps_platform.db import make_session_factory
from nps_platform.models.business import (
    Answer,
    AnswerChoiceItem,
    BusinessGroup,
    BusinessModel,
    BusinessResponse,
    FieldOption,
    GroupField,
    ResponseAttribute,
    ResponseFieldState,
    ResponseGroupState,
)
from nps_platform.schemas.business import (
    BusinessFieldSummary,
    BusinessGroupSummary,
    BusinessMonthSummary,
    BusinessResponseTrace,
)


class BusinessInspectionService:
    def __init__(self, database_url: str):
        self.session_factory = make_session_factory(database_url)

    def list_months(self) -> list[BusinessMonthSummary]:
        with self.session_factory() as session:
            rows = session.execute(
                select(
                    ResponseAttribute.submitted_month,
                    func.count(ResponseAttribute.response_id),
                )
                .group_by(ResponseAttribute.submitted_month)
                .order_by(ResponseAttribute.submitted_month)
            ).all()
            return [
                BusinessMonthSummary(period_key=period_key, response_count=response_count)
                for period_key, response_count in rows
            ]

    def list_groups(
        self,
        *,
        month: str | None = None,
        kind: str | None = None,
    ) -> list[BusinessGroupSummary]:
        with self.session_factory() as session:
            model_id = self._active_model_id(session)
            if model_id is None:
                return []
            statement = select(BusinessGroup).where(BusinessGroup.model_id == model_id)
            if kind:
                statement = statement.where(BusinessGroup.group_kind == kind)
            groups = session.scalars(
                statement.order_by(BusinessGroup.depth, BusinessGroup.ordinal)
            ).all()
            stats = self._group_stats(session, month)
            return [self._group_summary(group, stats.get(group.id, {})) for group in groups]

    def get_group(self, group_id: str) -> BusinessGroupSummary:
        with self.session_factory() as session:
            group = self._group(session, group_id)
            stats = self._group_stats(session, None)
            return self._group_summary(group, stats.get(group.id, {}))

    def list_children(self, group_id: str) -> list[BusinessGroupSummary]:
        with self.session_factory() as session:
            self._group(session, group_id)
            children = session.scalars(
                select(BusinessGroup)
                .where(BusinessGroup.parent_group_id == group_id)
                .order_by(BusinessGroup.ordinal)
            ).all()
            stats = self._group_stats(session, None)
            return [self._group_summary(group, stats.get(group.id, {})) for group in children]

    def get_parent(self, group_id: str) -> BusinessGroupSummary:
        with self.session_factory() as session:
            group = self._group(session, group_id)
            if not group.parent_group_id:
                raise ValueError(f"Group {group_id} has no parent")
            parent = self._group(session, group.parent_group_id)
            stats = self._group_stats(session, None)
            return self._group_summary(parent, stats.get(parent.id, {}))

    def list_fields(self, group_id: str) -> list[BusinessFieldSummary]:
        with self.session_factory() as session:
            self._group(session, group_id)
            fields = session.scalars(
                select(GroupField)
                .where(GroupField.group_id == group_id)
                .order_by(GroupField.ordinal)
            ).all()
            return [self._field_summary(field) for field in fields]

    def list_group_responses(
        self,
        group_id: str,
        *,
        month: str | None = None,
        state: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict]:
        with self.session_factory() as session:
            self._group(session, group_id)
            statement = (
                select(BusinessResponse, ResponseAttribute, ResponseGroupState)
                .join(ResponseGroupState, ResponseGroupState.response_id == BusinessResponse.id)
                .join(ResponseAttribute, ResponseAttribute.response_id == BusinessResponse.id)
                .where(ResponseGroupState.group_id == group_id)
                .order_by(BusinessResponse.source_row_no)
                .limit(limit)
                .offset(offset)
            )
            if month:
                statement = statement.where(ResponseAttribute.submitted_month == month)
            if state:
                statement = statement.where(ResponseGroupState.reach_state == state)
            rows = session.execute(statement).all()
            return [
                {
                    "survey_dispatch_id": response.survey_dispatch_id,
                    "submitted_month": attribute.submitted_month,
                    "reach_state": group_state.reach_state,
                    "answer_state": group_state.answer_state,
                }
                for response, attribute, group_state in rows
            ]

    def trace_response(self, survey_dispatch_id: str) -> BusinessResponseTrace:
        with self.session_factory() as session:
            response = session.scalar(
                select(BusinessResponse).where(
                    BusinessResponse.survey_dispatch_id == survey_dispatch_id
                )
            )
            if response is None:
                raise ValueError(f"Unknown survey_dispatch_id: {survey_dispatch_id}")
            attributes = session.get(ResponseAttribute, response.id)
            if attributes is None:
                raise ValueError(f"Response {survey_dispatch_id} has no attributes")

            group_states = session.execute(
                select(ResponseGroupState, BusinessGroup)
                .join(BusinessGroup, BusinessGroup.id == ResponseGroupState.group_id)
                .where(ResponseGroupState.response_id == response.id)
                .order_by(BusinessGroup.depth, BusinessGroup.ordinal)
            ).all()
            field_states = session.execute(
                select(ResponseFieldState, GroupField)
                .join(GroupField, GroupField.id == ResponseFieldState.field_id)
                .where(ResponseFieldState.response_id == response.id)
                .order_by(GroupField.source_column_index)
            ).all()
            answers = session.execute(
                select(Answer, GroupField, BusinessGroup)
                .join(GroupField, GroupField.id == Answer.field_id)
                .join(BusinessGroup, BusinessGroup.id == Answer.group_id)
                .where(Answer.response_id == response.id)
                .order_by(GroupField.source_column_index)
            ).all()
            choice_items = self._choice_items_by_answer(
                session,
                [answer.id for answer, _, _ in answers],
            )

            return BusinessResponseTrace(
                survey_dispatch_id=response.survey_dispatch_id,
                source={
                    "source_file_name": response.source_file_name,
                    "source_file_sha256": response.source_file_sha256,
                    "source_sheet_name": response.source_sheet_name,
                    "source_row_no": response.source_row_no,
                },
                attributes={
                    "submitted_at": attributes.submitted_at,
                    "submitted_month": attributes.submitted_month,
                    "triggered_at": attributes.triggered_at,
                    "answer_duration_seconds": attributes.answer_duration_seconds,
                    "platform_type": attributes.platform_type,
                    "region": attributes.region,
                    "city": attributes.city,
                    "store": attributes.store,
                    "vehicle_model": attributes.vehicle_model,
                    "gender": attributes.gender,
                    "age": attributes.age,
                },
                group_states=[
                    {
                        "group_id": group.id,
                        "group_code": group.group_code,
                        "name": group.name,
                        "group_path": group.group_path_json,
                        "reach_state": state.reach_state,
                        "answer_state": state.answer_state,
                        "reason": state.reason_json,
                    }
                    for state, group in group_states
                ],
                field_states=[
                    {
                        "field_id": field.id,
                        "field_code": field.field_code,
                        "source_column_letter": field.source_column_letter,
                        "source_column_name": field.source_column_name,
                        "state": state.state,
                        "reason": state.reason_json,
                    }
                    for state, field in field_states
                ],
                answers=[
                    {
                        "answer_id": answer.id,
                        "group_code": group.group_code,
                        "field_code": field.field_code,
                        "field_role": field.field_role,
                        "answer_type": answer.answer_type,
                        "raw_value": answer.raw_value,
                        "normalized_value": answer.normalized_value,
                        "numeric_value": answer.numeric_value,
                        "text_value": answer.text_value,
                        "choice_items": choice_items.get(answer.id, []),
                    }
                    for answer, field, group in answers
                ],
            )

    def _group(self, session, group_id: str) -> BusinessGroup:
        group = session.get(BusinessGroup, group_id)
        if group is None:
            raise ValueError(f"Unknown group_id: {group_id}")
        return group

    def _active_model_id(self, session) -> str | None:
        return session.scalar(
            select(BusinessModel.id).order_by(
                BusinessModel.created_at.desc(),
                BusinessModel.id.desc(),
            )
        )

    def _group_stats(self, session, month: str | None) -> dict[str, dict[str, int]]:
        statement = (
            select(
                ResponseGroupState.group_id,
                func.count().filter(ResponseGroupState.reach_state == "reached"),
                func.count().filter(
                    ResponseGroupState.answer_state.in_(["answered", "partial"])
                ),
            )
            .join(
                ResponseAttribute,
                ResponseAttribute.response_id == ResponseGroupState.response_id,
            )
            .group_by(ResponseGroupState.group_id)
        )
        if month:
            statement = statement.where(ResponseAttribute.submitted_month == month)
        return {
            group_id: {"reached_count": int(reached or 0), "answered_count": int(answered or 0)}
            for group_id, reached, answered in session.execute(statement).all()
        }

    def _group_summary(self, group: BusinessGroup, stats: dict[str, int]) -> BusinessGroupSummary:
        return BusinessGroupSummary(
            group_id=group.id,
            group_code=group.group_code,
            name=group.name,
            group_kind=group.group_kind,
            business_domain=group.business_domain,
            parent_group_id=group.parent_group_id,
            parent_group_code=group.parent_group_code,
            group_path=group.group_path_json,
            depth=group.depth,
            ordinal=group.ordinal,
            reached_count=stats.get("reached_count", 0),
            answered_count=stats.get("answered_count", 0),
        )

    def _field_summary(self, field: GroupField) -> BusinessFieldSummary:
        return BusinessFieldSummary(
            field_id=field.id,
            field_code=field.field_code,
            group_id=field.group_id,
            field_collection=field.field_collection,
            field_role=field.field_role,
            question_intent=field.question_intent,
            answer_type=field.answer_type,
            source_column_letter=field.source_column_letter,
            source_column_index=field.source_column_index,
            source_column_name=field.source_column_name,
            parser=field.parser_json,
            ordinal=field.ordinal,
        )

    def _choice_items_by_answer(self, session, answer_ids: list[str]) -> dict[str, list[dict]]:
        if not answer_ids:
            return {}
        rows = session.execute(
            select(AnswerChoiceItem, FieldOption)
            .join(FieldOption, FieldOption.id == AnswerChoiceItem.option_id)
            .where(AnswerChoiceItem.answer_id.in_(answer_ids))
            .order_by(AnswerChoiceItem.ordinal)
        ).all()
        result: dict[str, list[dict]] = {}
        for item, option in rows:
            result.setdefault(item.answer_id, []).append(
                {
                    "option_code": option.option_code,
                    "raw_option_value": item.raw_option_value,
                    "normalized_option_value": item.normalized_option_value,
                    "display_label": option.display_label,
                    "ordinal": item.ordinal,
                }
            )
        return result
