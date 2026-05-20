from __future__ import annotations

from collections.abc import Mapping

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
    BusinessChildNpsRow,
    BusinessFieldSummary,
    BusinessFilterSection,
    BusinessGroupNpsSummary,
    BusinessGroupSummary,
    BusinessMonthSummary,
    BusinessNpsCatalog,
    BusinessNpsMetric,
    BusinessResponseTrace,
)

FILTER_LABELS = {
    "vehicle_model": "车型",
    "region": "区域",
    "platform_type": "平台",
    "gender": "性别",
}
FILTER_OPTION_LIMIT = 12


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

    def list_filter_options(self, *, month: str | None = None) -> list[BusinessFilterSection]:
        with self.session_factory() as session:
            sections: list[BusinessFilterSection] = []
            for key, label in FILTER_LABELS.items():
                column = self._filter_column(key)
                statement = (
                    select(column, func.count(ResponseAttribute.response_id))
                    .where(column.is_not(None), column != "")
                    .group_by(column)
                    .order_by(func.count(ResponseAttribute.response_id).desc(), column)
                    .limit(FILTER_OPTION_LIMIT)
                )
                if month:
                    statement = statement.where(ResponseAttribute.submitted_month == month)
                rows = session.execute(statement).all()
                sections.append(
                    BusinessFilterSection(
                        key=key,
                        label=label,
                        options=[
                            {"value": str(value), "count": int(count or 0)}
                            for value, count in rows
                        ],
                    )
                )
            return sections

    def list_groups(
        self,
        *,
        month: str | None = None,
        kind: str | None = None,
        filters: Mapping[str, str | None] | None = None,
    ) -> list[BusinessGroupSummary]:
        with self.session_factory() as session:
            model_id = self._active_model_id(session)
            if model_id is None:
                return []
            statement = select(BusinessGroup).where(BusinessGroup.model_id == model_id)
            if kind:
                statement = statement.where(BusinessGroup.group_kind == kind)
            groups = session.scalars(
                statement.order_by(BusinessGroup.ordinal, BusinessGroup.group_code)
            ).all()
            groups = self._tree_order_groups(groups)
            stats = self._group_stats(session, month, self._clean_filters(filters))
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
        filters: Mapping[str, str | None] | None = None,
        include_answers: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict]:
        with self.session_factory() as session:
            self._group(session, group_id)
            active_filters = self._clean_filters(filters)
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
            statement = self._apply_attribute_filters(statement, active_filters)
            rows = session.execute(statement).all()
            field_values = (
                self._field_values_by_response(
                    session,
                    group_id,
                    [response.id for response, _, _ in rows],
                )
                if include_answers
                else {}
            )
            response_rows = []
            for response, attribute, group_state in rows:
                row = {
                    "survey_dispatch_id": response.survey_dispatch_id,
                    "submitted_month": attribute.submitted_month,
                    "reach_state": group_state.reach_state,
                    "answer_state": group_state.answer_state,
                }
                if include_answers:
                    row["field_values"] = field_values.get(response.id, {})
                response_rows.append(row)
            return response_rows

    def get_group_nps_summary(
        self,
        group_id: str,
        *,
        month: str,
        filters: Mapping[str, str | None] | None = None,
    ) -> BusinessGroupNpsSummary:
        with self.session_factory() as session:
            group = self._group(session, group_id)
            active_filters = self._clean_filters(filters)
            months = self._period_keys(session)
            children = session.scalars(
                select(BusinessGroup)
                .where(BusinessGroup.parent_group_id == group_id)
                .order_by(BusinessGroup.ordinal, BusinessGroup.group_code)
            ).all()
            groups_to_score = [group, *children]
            metrics = self._nps_metrics_by_group_month(
                session,
                [item.id for item in groups_to_score],
                active_filters,
            )
            selected_month = month or months[-1] if months else month
            return self._group_nps_summary(group, selected_month, months, children, metrics)

    def list_nps_catalog(
        self,
        *,
        month: str,
        filters: Mapping[str, str | None] | None = None,
    ) -> BusinessNpsCatalog:
        with self.session_factory() as session:
            model_id = self._active_model_id(session)
            if model_id is None:
                return BusinessNpsCatalog(selected_month=month, months=[], groups=[])
            groups = session.scalars(
                select(BusinessGroup)
                .where(BusinessGroup.model_id == model_id)
                .order_by(BusinessGroup.ordinal, BusinessGroup.group_code)
            ).all()
            groups = self._tree_order_groups(groups)
            months = self._period_keys(session)
            selected_month = month or months[-1] if months else month
            active_filters = self._clean_filters(filters)
            metrics = self._nps_metrics_by_group_month(
                session,
                [group.id for group in groups],
                active_filters,
            )
            children_by_parent: dict[str | None, list[BusinessGroup]] = {}
            for group in groups:
                children_by_parent.setdefault(group.parent_group_id, []).append(group)
            summaries = [
                self._group_nps_summary(
                    group,
                    selected_month,
                    months,
                    children_by_parent.get(group.id, []),
                    metrics,
                )
                for group in groups
            ]
            return BusinessNpsCatalog(
                selected_month=selected_month,
                months=months,
                groups=summaries,
            )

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
            ).all()
            group_states = self._tree_order_group_rows(group_states)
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

    def _group_stats(
        self,
        session,
        month: str | None,
        filters: Mapping[str, str] | None = None,
    ) -> dict[str, dict[str, int]]:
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
        statement = self._apply_attribute_filters(statement, filters or {})
        return {
            group_id: {"reached_count": int(reached or 0), "answered_count": int(answered or 0)}
            for group_id, reached, answered in session.execute(statement).all()
        }

    def _tree_order_groups(self, groups: list[BusinessGroup]) -> list[BusinessGroup]:
        groups_by_id = {group.id: group for group in groups}
        children_by_parent: dict[str | None, list[BusinessGroup]] = {}
        for group in groups:
            parent_id = group.parent_group_id if group.parent_group_id in groups_by_id else None
            children_by_parent.setdefault(parent_id, []).append(group)
        for children in children_by_parent.values():
            children.sort(key=lambda group: (group.ordinal, group.group_code))

        ordered: list[BusinessGroup] = []
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(group: BusinessGroup) -> None:
            if group.id in visited or group.id in visiting:
                return
            visiting.add(group.id)
            ordered.append(group)
            for child in children_by_parent.get(group.id, []):
                visit(child)
            visiting.remove(group.id)
            visited.add(group.id)

        for root in children_by_parent.get(None, []):
            visit(root)
        for group in sorted(groups, key=lambda item: (item.depth, item.ordinal, item.group_code)):
            visit(group)
        return ordered

    def _tree_order_group_rows(self, rows):
        groups = [group for _, group in rows]
        ordered_group_ids = {
            group.id: index for index, group in enumerate(self._tree_order_groups(groups))
        }
        return sorted(rows, key=lambda row: ordered_group_ids.get(row[1].id, len(rows)))

    def _period_keys(self, session) -> list[str]:
        return [
            period_key
            for (period_key,) in session.execute(
                select(ResponseAttribute.submitted_month)
                .group_by(ResponseAttribute.submitted_month)
                .order_by(ResponseAttribute.submitted_month)
            ).all()
        ]

    def _group_nps_summary(
        self,
        group: BusinessGroup,
        selected_month: str,
        months: list[str],
        children: list[BusinessGroup],
        metrics: dict[tuple[str, str], BusinessNpsMetric],
    ) -> BusinessGroupNpsSummary:
        current = metrics.get((group.id, selected_month), self._empty_nps_metric(selected_month))
        trend = [
            metrics.get((group.id, period_key), self._empty_nps_metric(period_key))
            for period_key in months
        ]
        child_rows = [
            BusinessChildNpsRow(
                group_id=child.id,
                group_code=child.group_code,
                name=child.name,
                group_kind=child.group_kind,
                business_domain=child.business_domain,
                months=[
                    metrics.get((child.id, period_key), self._empty_nps_metric(period_key))
                    for period_key in months
                ],
            )
            for child in children
        ]
        return BusinessGroupNpsSummary(
            group_id=group.id,
            group_code=group.group_code,
            name=group.name,
            selected_month=selected_month,
            current=current,
            trend=trend,
            children=child_rows,
        )

    def _field_values_by_response(
        self,
        session,
        group_id: str,
        response_ids: list[str],
    ) -> dict[str, dict[str, str | float | None]]:
        if not response_ids:
            return {}
        field_ids = session.scalars(
            select(GroupField.id)
            .where(GroupField.group_id == group_id)
            .order_by(GroupField.ordinal)
        ).all()
        if not field_ids:
            return {}
        answers = session.scalars(
            select(Answer)
            .where(Answer.response_id.in_(response_ids), Answer.field_id.in_(field_ids))
            .order_by(Answer.response_id, Answer.field_id)
        ).all()
        choice_items = self._choice_items_by_answer(session, [answer.id for answer in answers])
        values: dict[str, dict[str, str | float | None]] = {}
        for answer in answers:
            values.setdefault(answer.response_id, {})[answer.field_id] = self._answer_value(
                answer,
                choice_items.get(answer.id, []),
            )
        return values

    def _nps_metrics_by_group_month(
        self,
        session,
        group_ids: list[str],
        filters: Mapping[str, str],
    ) -> dict[tuple[str, str], BusinessNpsMetric]:
        if not group_ids:
            return {}
        statement = (
            select(
                Answer.group_id,
                ResponseAttribute.submitted_month,
                func.count(Answer.id),
                func.count().filter(Answer.numeric_value >= 9),
                func.count().filter(Answer.numeric_value >= 7, Answer.numeric_value < 9),
                func.count().filter(Answer.numeric_value < 7),
                func.avg(Answer.numeric_value),
            )
            .join(GroupField, GroupField.id == Answer.field_id)
            .join(ResponseAttribute, ResponseAttribute.response_id == Answer.response_id)
            .where(
                Answer.group_id.in_(group_ids),
                GroupField.field_role == "nps",
                GroupField.answer_type == "NPS_SCORE",
                Answer.numeric_value.is_not(None),
            )
            .group_by(Answer.group_id, ResponseAttribute.submitted_month)
        )
        statement = self._apply_attribute_filters(statement, filters)
        rows = session.execute(statement).all()
        metrics: dict[tuple[str, str], BusinessNpsMetric] = {}
        for (
            row_group_id,
            row_month,
            sample_count,
            promoter_count,
            passive_count,
            detractor_count,
            mean_score,
        ) in rows:
            metric = self._nps_metric(
                row_month,
                int(sample_count or 0),
                int(promoter_count or 0),
                int(passive_count or 0),
                int(detractor_count or 0),
                float(mean_score) if mean_score is not None else None,
            )
            metrics[(row_group_id, row_month)] = metric
        return metrics

    def _nps_metric(
        self,
        month: str,
        sample_count: int,
        promoter_count: int,
        passive_count: int,
        detractor_count: int,
        mean_score: float | None,
    ) -> BusinessNpsMetric:
        if sample_count <= 0:
            return self._empty_nps_metric(month)
        promoter_rate = promoter_count / sample_count
        passive_rate = passive_count / sample_count
        detractor_rate = detractor_count / sample_count
        return BusinessNpsMetric(
            month=month,
            sample_count=sample_count,
            promoter_count=promoter_count,
            passive_count=passive_count,
            detractor_count=detractor_count,
            promoter_rate=round(promoter_rate, 4),
            passive_rate=round(passive_rate, 4),
            detractor_rate=round(detractor_rate, 4),
            nps=round((promoter_rate - detractor_rate) * 100),
            mean_score=round(mean_score, 2) if mean_score is not None else None,
        )

    def _empty_nps_metric(self, month: str) -> BusinessNpsMetric:
        return BusinessNpsMetric(month=month)

    def _answer_value(self, answer: Answer, choice_items: list[dict]) -> str | float | None:
        if choice_items:
            return "、".join(
                item.get("display_label") or item.get("normalized_option_value") or ""
                for item in choice_items
            )
        if answer.numeric_value is not None:
            return answer.numeric_value
        if answer.text_value:
            return answer.text_value
        if answer.normalized_value:
            return answer.normalized_value
        return answer.raw_value or None

    def _clean_filters(
        self,
        filters: Mapping[str, str | None] | None,
    ) -> dict[str, str]:
        cleaned: dict[str, str] = {}
        for key, value in (filters or {}).items():
            if key not in FILTER_LABELS or value is None or value == "":
                continue
            cleaned[key] = value
        return cleaned

    def _apply_attribute_filters(self, statement, filters: Mapping[str, str]):
        for key, value in filters.items():
            statement = statement.where(self._filter_column(key) == value)
        return statement

    def _filter_column(self, key: str):
        columns = {
            "vehicle_model": ResponseAttribute.vehicle_model,
            "region": ResponseAttribute.region,
            "platform_type": ResponseAttribute.platform_type,
            "gender": ResponseAttribute.gender,
        }
        return columns[key]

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
