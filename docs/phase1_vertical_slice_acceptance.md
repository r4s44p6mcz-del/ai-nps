# Phase 1 Vertical Slice Acceptance

## Acceptance path

The MVP acceptance path is:

`2026-04 -> 产品体验模块 -> 产品体验改进方向 -> 续航补能评分 -> 续航补能不满意原因 -> LLM语义拆解 -> 证据矩阵 -> 问题卡片`

## Verified commands

Backend tests:

```bash
cd /Users/yr/ai/nps
source "$HOME/.base-env/bin/activate"
PYTHONPATH=src pytest -q
```

Frontend build:

```bash
cd /Users/yr/ai/nps/frontend
npm run build
```

Offline dbt parse, using temporary profile, target, and log paths so generated files stay outside the repository:

```bash
rm -rf /tmp/nps_dbt_profiles /tmp/nps_dbt_target /tmp/nps_dbt_logs
mkdir -p /tmp/nps_dbt_profiles
cp /Users/yr/ai/nps/dbt_nps/profiles.example.yml /tmp/nps_dbt_profiles/profiles.yml
source "$HOME/.base-env/bin/activate"
cd /Users/yr/ai/nps/dbt_nps
dbt parse \
  --profiles-dir /tmp/nps_dbt_profiles \
  --target-path /tmp/nps_dbt_target \
  --log-path /tmp/nps_dbt_logs
```

## Expected UI

The workbench displays:

- 月份选择。
- 续航补能问卷路径。
- 续航补能节点评分指标。
- 统计、LLM、驱动证据矩阵。
- 标准化问题卡片。
- LLM Harness 透明字段。

## Boundary

This phase proves the architecture and vertical slice. Broader monthly imports, complete model persistence, real DeepSeek execution, advanced causal models, and production permissions are implemented in follow-up plans.

Generated artifacts and dependency caches are not core deliverables. Local `frontend/node_modules`, `frontend/dist`, `frontend/package-lock.json`, and temporary `/tmp/nps_*` verification directories may exist during development; dbt `target/` and `logs/` should be kept out of `dbt_nps/` by using the temporary parse paths above.

## P0 redesign acceptance update

The P0 redesign expands the original vertical slice from a single endurance/charging example into a month-first NPS analysis system:

- Month is the primary analysis axis, sourced from Excel column `提交月份`, not from sheet name.
- The first sheet of `npx.xlsx` imports as one multi-month source with 8601 samples, 72 questionnaire fields, and 9 detected business months from `2025-09` to `2026-05`.
- Questionnaire context is available in multiple UI forms: original answer-like rendering, path graph, and change-history placeholder.
- Analysis objects are level-aware: overall, board, sub-domain, question, and text-question objects are not compared across incompatible hierarchy levels.
- Dashboard focuses on same-level board metrics, while board workbench handles drilldown from board to direct child objects.
- Raw answer browsing is a verification surface: it reorganizes Excel facts into readable long-table records without changing the underlying data semantics.
- Harness is treated as an analysis transparency pattern and component, not as a standalone navigation page.

Fresh P0 validation is recorded in `docs/p0_redesign_validation.md`.
