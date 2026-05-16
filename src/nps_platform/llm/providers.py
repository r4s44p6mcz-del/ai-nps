from __future__ import annotations

from uuid import uuid4

from nps_platform.schemas.llm import LlmSemanticOutput, LlmTaskInput, SemanticItem


class FakeLlmProvider:
    model_id = "fake-rule-provider"

    def run(self, task: LlmTaskInput) -> LlmSemanticOutput:
        items = []
        for text in task.texts:
            if "高速" in text or "续航" in text:
                subtheme = "高速续航衰减"
                affected_object = "电池续航"
            elif "充电" in text:
                subtheme = "补能效率"
                affected_object = "充电体验"
            else:
                subtheme = "其他续航补能问题"
                affected_object = "续航补能"

            items.append(
                SemanticItem(
                    text=text,
                    theme="续航补能",
                    subtheme=subtheme,
                    affected_object=affected_object,
                    journey_stage="日常用车/长途补能",
                    sentiment="negative",
                    severity="high" if "不稳定" in text or "打折" in text else "medium",
                    user_need="获得稳定、可信、可预期的续航与补能体验",
                    evidence_span=text[:80],
                    suggested_action_seed="按车型、场景和温度复核续航表现，并核查充电速度波动原因",
                    confidence=0.8,
                    taxonomy_status="existing",
                )
            )

        return LlmSemanticOutput(
            model_id=self.model_id,
            prompt_version="subjective_semantic_v1",
            run_id=str(uuid4()),
            items=items,
        )
