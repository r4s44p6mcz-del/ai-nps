# NPS Business Data Model Refactor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the new `nps_business` schema, config-driven domain importer, and thin inspection CLI/API for the AVATR 90-day NPS business model.

**Architecture:** A YAML config defines business attributes, groups, fields, options, and route rules. The importer validates the config against the Excel source, builds in-memory business domain objects, then persists self-contained metadata and facts into the new `nps_business` schema. CLI/API inspection services read only the new schema.

**Tech Stack:** Python 3.12, Typer, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, PostgreSQL JSONB, openpyxl-derived workbook profiles, pytest, uv with `UV_PROJECT_ENVIRONMENT=$HOME/.base-env`.

---

## File Structure

- Create `configs/nps_business/avatr_90day_v1.yaml`: canonical business model config for `90天NPS源数据`.
- Create `src/nps_platform/models/business.py`: SQLAlchemy models for `nps_business`.
- Modify `src/nps_platform/models/__init__.py`: register the business models with Base metadata.
- Create `alembic/versions/20260517_0004_nps_business_schema.py`: migration for the new schema.
- Create `src/nps_platform/business/__init__.py`: package marker.
- Create `src/nps_platform/business/column_refs.py`: Excel column letter/index helpers.
- Create `src/nps_platform/business/config.py`: YAML loading, typed config dataclasses, config hash.
- Create `src/nps_platform/business/domain.py`: in-memory `BusinessModel` and `BusinessResponse` dataclasses.
- Create `src/nps_platform/business/validation.py`: strict config and workbook validation.
- Create `src/nps_platform/business/builder.py`: model and response builder, parser, routing, state calculation.
- Create `src/nps_platform/business/persistence.py`: reset/upsert writer for `nps_business`.
- Create `src/nps_platform/services/business.py`: read-only inspection service.
- Create `src/nps_platform/schemas/business.py`: API response schemas.
- Create `src/nps_platform/api/routes_business.py`: `/api/business/*` routes.
- Modify `src/nps_platform/api/app.py`: include business router.
- Modify `src/nps_platform/cli.py`: add `business-validate-config`, `business-init`, and `business-inspect` commands.
- Modify `pyproject.toml` and `uv.lock`: add `PyYAML`.
- Create tests:
  - `tests/test_business_config.py`
  - `tests/test_business_builder.py`
  - `tests/test_business_persistence.py`
  - `tests/test_business_api.py`

## Task 1: Config Loading And Validation

**Files:**
- Create: `configs/nps_business/avatr_90day_v1.yaml`
- Create: `src/nps_platform/business/column_refs.py`
- Create: `src/nps_platform/business/config.py`
- Create: `src/nps_platform/business/validation.py`
- Create: `tests/test_business_config.py`
- Modify: `pyproject.toml`

- [ ] **Step 1: Write failing tests for column references and config validation**

Add tests that assert `A -> 0`, `BQ -> 68`, `BT -> 71`, that the canonical config loads, and that `问卷下发ID` is not accepted as a group field.

Run:

```bash
UV_PROJECT_ENVIRONMENT=$HOME/.base-env uv run pytest tests/test_business_config.py -q
```

Expected: FAIL because the `nps_platform.business` package does not exist.

- [ ] **Step 2: Add PyYAML dependency**

Add `pyyaml>=6.0` to `pyproject.toml`, then run:

```bash
UV_PROJECT_ENVIRONMENT=$HOME/.base-env uv lock
```

Expected: `uv.lock` updates successfully.

- [ ] **Step 3: Implement config loading helpers**

Implement:

```python
def column_letter_to_index(letter: str) -> int: ...
def column_index_to_letter(index: int) -> str: ...
def load_business_config(path: Path) -> BusinessConfig: ...
def business_config_hash(path: Path) -> str: ...
```

Use `yaml.safe_load` and typed dataclasses or Pydantic models.

- [ ] **Step 4: Add the canonical config**

Create `configs/nps_business/avatr_90day_v1.yaml` with:

- `model: avatr_nps_90day/v1`
- identity field `A 问卷下发ID`
- all confirmed ResponseAttributes
- all confirmed Groups and Fields
- after-sales route rules
- product-quality route rules
- product-experience product attribute and basis Groups

- [ ] **Step 5: Implement strict validation**

Implement `validate_business_config(config, workbook)` so it checks:

- source sheet exists
- every configured column letter/index/name matches workbook headers
- one root Group exists
- group codes are unique and acyclic
- field roles match answer types
- route source and targets exist
- `问卷下发ID` is not a group field
- sensitive/high-cardinality attribute flags are present for IP and customer number

- [ ] **Step 6: Verify tests pass**

Run:

```bash
UV_PROJECT_ENVIRONMENT=$HOME/.base-env uv run pytest tests/test_business_config.py -q
```

Expected: PASS.

## Task 2: SQLAlchemy Models And Migration

**Files:**
- Create: `src/nps_platform/models/business.py`
- Modify: `src/nps_platform/models/__init__.py`
- Modify: `alembic/env.py`
- Create: `alembic/versions/20260517_0004_nps_business_schema.py`
- Create: `tests/test_business_persistence.py`

- [ ] **Step 1: Write failing metadata tests**

Add tests that inspect `Base.metadata` and assert these tables exist under schema `nps_business`:

```text
business_model
attribute_field
business_group
group_field
field_option
route_rule
route_rule_target
response
response_attribute
response_group_state
response_field_state
answer
answer_choice_item
```

Run:

```bash
UV_PROJECT_ENVIRONMENT=$HOME/.base-env uv run pytest tests/test_business_persistence.py::test_business_tables_are_registered -q
```

Expected: FAIL because the models do not exist.

- [ ] **Step 2: Implement business models**

Create SQLAlchemy models matching the design spec. Use `UUID(as_uuid=False)` string IDs, `JSONB`, unique constraints for `survey_dispatch_id`, and indexes on:

- `response_attribute.submitted_month`
- `business_group.group_kind`
- `business_group.parent_group_id`
- `response_group_state.group_id`
- `answer.field_id`

- [ ] **Step 3: Register models**

Import `business` in `src/nps_platform/models/__init__.py` and `alembic/env.py`.

- [ ] **Step 4: Add migration**

Create migration `20260517_0004` after `20260516_0003`. It creates `nps_business` and calls `Base.metadata.create_all()` or explicit `op.create_table` for the new tables only.

- [ ] **Step 5: Verify metadata tests pass**

Run:

```bash
UV_PROJECT_ENVIRONMENT=$HOME/.base-env uv run pytest tests/test_business_persistence.py::test_business_tables_are_registered -q
```

Expected: PASS.

## Task 3: Domain Builder

**Files:**
- Create: `src/nps_platform/business/domain.py`
- Create: `src/nps_platform/business/builder.py`
- Modify: `tests/test_business_builder.py`

- [ ] **Step 1: Write failing domain builder tests**

Add tests using the real workbook and canonical config:

- model has one root Group named `综合`
- `产品体验` has 8 `product_attribute` children
- `续航补能` has basis children `续航` and `能耗`
- `品牌形象` fields include W/X/Y/BQ in one Group
- a sample response has `survey_dispatch_id`
- `问卷下发ID` is absent from fields

Run:

```bash
UV_PROJECT_ENVIRONMENT=$HOME/.base-env uv run pytest tests/test_business_builder.py -q
```

Expected: FAIL because builder functions do not exist.

- [ ] **Step 2: Build `BusinessModel`**

Implement:

```python
def build_business_model(config: BusinessConfig, sheet: SheetProfile) -> BusinessModel: ...
```

It should produce groups, fields, options, and route rules from config and source values.

- [ ] **Step 3: Build `BusinessResponse`**

Implement:

```python
def build_business_response(model: BusinessModel, row: dict[str, Any], row_no: int) -> BusinessResponse: ...
```

It should parse attributes, compute group states, compute field states, create answers, and split multi-select values.

- [ ] **Step 4: Implement parser semantics**

Implement score, text, single enum, enum array parsing. Multi-select uses comma split and preserves raw values.

- [ ] **Step 5: Implement route semantics**

Support condition operations needed by the canonical config:

```text
equals
contains
score_between
submitted_at_between
all
```

Use these to model after-sales and product-quality reach states.

- [ ] **Step 6: Verify domain builder tests pass**

Run:

```bash
UV_PROJECT_ENVIRONMENT=$HOME/.base-env uv run pytest tests/test_business_builder.py -q
```

Expected: PASS.

## Task 4: Persistence And `business-init`

**Files:**
- Create: `src/nps_platform/business/persistence.py`
- Modify: `src/nps_platform/cli.py`
- Modify: `tests/test_business_persistence.py`

- [ ] **Step 1: Write failing persistence tests**

Add tests that call `initialize_business_data(settings, config_path, excel_path, reset=True)` against the configured test database and assert:

- 8601 responses
- `survey_dispatch_id` is unique
- `问卷下发ID` is absent from `group_field`
- `submitted_month` has expected months
- product-experience basis Groups exist

Run:

```bash
UV_PROJECT_ENVIRONMENT=$HOME/.base-env uv run pytest tests/test_business_persistence.py -q
```

Expected: FAIL because persistence does not exist.

- [ ] **Step 2: Implement reset**

Implement `reset_business_data(session)` using one truncate statement over all `nps_business` tables in dependency order.

- [ ] **Step 3: Persist metadata**

Persist business model, attributes, groups, fields, options, route rules, and route targets before facts.

- [ ] **Step 4: Persist facts**

Upsert `response` by `survey_dispatch_id`, write `response_attribute`, then delete and rebuild response-level states and answers.

- [ ] **Step 5: Add CLI commands**

Add:

```bash
nps business-validate-config --config configs/nps_business/avatr_90day_v1.yaml
nps business-init --reset --config configs/nps_business/avatr_90day_v1.yaml
```

Commands print JSON summaries.

- [ ] **Step 6: Verify persistence tests pass**

Run:

```bash
UV_PROJECT_ENVIRONMENT=$HOME/.base-env uv run pytest tests/test_business_persistence.py -q
```

Expected: PASS.

## Task 5: Inspection Service, API, And CLI

**Files:**
- Create: `src/nps_platform/services/business.py`
- Create: `src/nps_platform/schemas/business.py`
- Create: `src/nps_platform/api/routes_business.py`
- Modify: `src/nps_platform/api/app.py`
- Modify: `src/nps_platform/cli.py`
- Create: `tests/test_business_api.py`

- [ ] **Step 1: Write failing API tests**

Add tests that initialize business data and assert:

- `GET /api/business/months` returns `2026-04`
- `GET /api/business/groups?kind=product_attribute` includes `续航补能`
- `GET /api/business/groups/{group_id}/children` returns children
- `GET /api/business/groups/{group_id}/parent` returns parent
- `GET /api/business/responses/{survey_dispatch_id}/trace` includes attributes, group states, field states, and answers

Run:

```bash
UV_PROJECT_ENVIRONMENT=$HOME/.base-env uv run pytest tests/test_business_api.py -q
```

Expected: FAIL because routes do not exist.

- [ ] **Step 2: Implement read-only service**

Implement `BusinessInspectionService` with:

```python
list_months()
list_groups(month=None, kind=None)
get_group(group_id)
list_children(group_id)
get_parent(group_id)
list_fields(group_id)
list_group_responses(group_id, month=None, state=None, limit=100, offset=0)
trace_response(survey_dispatch_id)
```

- [ ] **Step 3: Implement schemas and routes**

Expose the service via `/api/business/*`. Return Pydantic models with stable field names.

- [ ] **Step 4: Add CLI inspection**

Add `business-inspect` subcommands for months, groups, group, fields, responses, trace.

- [ ] **Step 5: Verify API tests pass**

Run:

```bash
UV_PROJECT_ENVIRONMENT=$HOME/.base-env uv run pytest tests/test_business_api.py -q
```

Expected: PASS.

## Task 6: Final Verification

**Files:**
- All changed files.

- [ ] **Step 1: Run focused business tests**

```bash
UV_PROJECT_ENVIRONMENT=$HOME/.base-env uv run pytest \
  tests/test_business_config.py \
  tests/test_business_builder.py \
  tests/test_business_persistence.py \
  tests/test_business_api.py \
  -q
```

Expected: PASS.

- [ ] **Step 2: Run existing regression tests touched by imports/routes**

```bash
UV_PROJECT_ENVIRONMENT=$HOME/.base-env uv run pytest \
  tests/test_db_metadata.py \
  tests/test_initialization.py \
  tests/test_workbench_api.py \
  -q
```

Expected: PASS.

- [ ] **Step 3: Run lint**

```bash
UV_PROJECT_ENVIRONMENT=$HOME/.base-env uv run ruff check src tests
```

Expected: PASS.

- [ ] **Step 4: Review git diff**

```bash
git status --short
git diff --stat
```

Expected: only planned files changed.

- [ ] **Step 5: Commit**

```bash
git add configs src tests alembic pyproject.toml uv.lock docs/superpowers/plans/2026-05-17-nps-business-data-model-refactor-implementation.md
git commit -m "feat: add nps business data model"
```
