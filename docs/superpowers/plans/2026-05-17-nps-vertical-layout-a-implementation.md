# NPS Vertical Layout A Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Convert the active P0 frontend pages to the selected single-column analysis flow so vertical space carries the NPS analysis sequence and horizontal space is reserved for charts/tables.

**Architecture:** Keep all backend/API/data semantics unchanged. Update the three active React pages to use a shared vertical `analysis-stack`, adjust chart/grid heights, and tune responsive CSS so desktop pages avoid side-by-side core panels and narrow pages wrap naturally.

**Tech Stack:** React, TypeScript, Vite, ECharts, AG Grid, CSS.

---

## File Structure

- Modify `frontend/src/components/MonthDashboardPage.tsx`
  - Replace the side-by-side split layout with a vertical stack: same-level board chart first, board object grid second.
  - Increase chart/grid heights to use vertical space.
- Modify `frontend/src/components/BoardWorkbenchPage.tsx`
  - Replace the side-by-side split layout with a vertical stack: drilldown grid first, same-level reference chart second.
  - Keep direct-child drilldown semantics unchanged.
- Modify `frontend/src/components/RawDataBrowserPage.tsx`
  - Keep the existing page structure, but give the raw answer grid a little more vertical space.
- Modify `frontend/src/styles.css`
  - Add `analysis-stack`.
  - Make metric and raw context sections more responsive.
  - Keep `split-layout` definitions for legacy compatibility, but active P0 pages should no longer use them.

## Task 1: Convert Month Dashboard To Single-Column Flow

**Files:**
- Modify: `frontend/src/components/MonthDashboardPage.tsx`

- [ ] **Step 1: Replace split layout wrapper**

Change the wrapper around the two dashboard panels from:

```tsx
<section className="split-layout">
```

to:

```tsx
<section className="analysis-stack" aria-label="月度分析主线">
```

- [ ] **Step 2: Increase full-width chart height**

Change the same-level board chart from:

```tsx
<UniversalChart buckets={chartBuckets} series={chartSeries} height={340} />
```

to:

```tsx
<UniversalChart buckets={chartBuckets} series={chartSeries} height={380} />
```

- [ ] **Step 3: Increase board grid height**

Change the board objects grid from:

```tsx
<AnalyticsGrid rows={boardRows} columns={columns} height={340} onRowClick={onSelectBoard} />
```

to:

```tsx
<AnalyticsGrid rows={boardRows} columns={columns} height={460} onRowClick={onSelectBoard} />
```

- [ ] **Step 4: Run frontend build**

Run:

```bash
cd frontend
npm run build
```

Expected: `tsc && vite build` exits 0. Vite chunk size warning is acceptable.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/MonthDashboardPage.tsx
git commit -m "feat: stack month dashboard panels vertically"
```

## Task 2: Convert Board Workbench To Single-Column Flow

**Files:**
- Modify: `frontend/src/components/BoardWorkbenchPage.tsx`

- [ ] **Step 1: Replace split layout wrapper**

Change the wrapper around drilldown and reference panels from:

```tsx
<section className="split-layout split-layout--wide-left">
```

to:

```tsx
<section className="analysis-stack" aria-label="板块分析主线">
```

- [ ] **Step 2: Increase drilldown grid height**

Keep the existing direct-child row logic unchanged. Change the drilldown grid height from:

```tsx
height={520}
```

to:

```tsx
height={560}
```

- [ ] **Step 3: Increase same-level reference chart height**

Change the reference chart height from:

```tsx
height={300}
```

to:

```tsx
height={360}
```

- [ ] **Step 4: Run frontend build**

Run:

```bash
cd frontend
npm run build
```

Expected: `tsc && vite build` exits 0. Vite chunk size warning is acceptable.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/BoardWorkbenchPage.tsx
git commit -m "feat: stack board workbench panels vertically"
```

## Task 3: Tune Layout CSS For Vertical Flow

**Files:**
- Modify: `frontend/src/styles.css`

- [ ] **Step 1: Add vertical analysis stack**

Add this CSS near the existing `.split-layout` block:

```css
.analysis-stack {
  align-items: stretch;
  display: grid;
  gap: 14px;
}
```

- [ ] **Step 2: Make metric cards wrap earlier**

Change:

```css
.metric-strip {
  display: grid;
  gap: 10px;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  margin-bottom: 12px;
}
```

to:

```css
.metric-strip {
  display: grid;
  gap: 10px;
  grid-template-columns: repeat(auto-fit, minmax(176px, 1fr));
  margin-bottom: 12px;
}
```

- [ ] **Step 3: Make raw context cards wrap instead of forcing five columns**

Change:

```css
.nps-raw-context {
  border: 1px solid rgba(24, 24, 24, 0.1);
  border-radius: 8px;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  margin-bottom: 12px;
}
```

to:

```css
.nps-raw-context {
  border: 1px solid rgba(24, 24, 24, 0.1);
  border-radius: 8px;
  grid-template-columns: repeat(auto-fit, minmax(156px, 1fr));
  margin-bottom: 12px;
}
```

- [ ] **Step 4: Improve page vertical rhythm**

Change:

```css
.page-shell {
  padding: 18px 24px 28px;
}
```

to:

```css
.page-shell {
  padding: 18px 24px 36px;
}
```

- [ ] **Step 5: Run frontend build**

Run:

```bash
cd frontend
npm run build
```

Expected: `tsc && vite build` exits 0. Vite chunk size warning is acceptable.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/styles.css
git commit -m "style: tune vertical analysis layout"
```

## Task 4: Tune Raw Data Grid Height

**Files:**
- Modify: `frontend/src/components/RawDataBrowserPage.tsx`

- [ ] **Step 1: Increase raw answer grid height**

Change:

```tsx
<AnalyticsGrid rows={rows} columns={columns} height={620} />
```

to:

```tsx
<AnalyticsGrid rows={rows} columns={columns} height={680} />
```

- [ ] **Step 2: Run frontend build**

Run:

```bash
cd frontend
npm run build
```

Expected: `tsc && vite build` exits 0. Vite chunk size warning is acceptable.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/RawDataBrowserPage.tsx
git commit -m "style: expand raw data workspace height"
```

## Task 5: Browser Validation

**Files:**
- No source changes expected.

- [ ] **Step 1: Ensure services are running**

Backend should respond:

```bash
curl -sS http://127.0.0.1:8000/api/months
```

Frontend should be open at the current Vite URL, normally:

```text
http://127.0.0.1:5175/
```

- [ ] **Step 2: Validate Month Dashboard**

In browser, verify:

- Page shows `2025-09` to `2026-05`.
- Overall metric and board objects render.
- The board chart appears above the board grid, not beside it.
- No page-level horizontal overflow at 1200px width.

- [ ] **Step 3: Validate Board Workbench**

Click `产品体验评分` from the board grid. Verify:

- Drilldown grid appears above same-level board reference chart.
- Direct child objects include `续航补能评分`.
- No page-level horizontal overflow at 1200px width.

- [ ] **Step 4: Validate Raw Data**

Open raw data page. Verify:

- Raw context cards wrap naturally.
- Answer long table remains full width.
- CSV button remains available.
- No mojibake or runtime errors.

- [ ] **Step 5: Commit validation note if needed**

If validation results need to be preserved, update:

```text
docs/p0_redesign_validation.md
```

Otherwise do not add docs churn for a pure layout pass.

## Self-Review Checklist

- Spec coverage: Tasks cover Month Dashboard, Board Workbench, Raw Data Browser, vertical layout CSS, and browser validation.
- Placeholder scan: No TODO/TBD placeholders are present.
- Type consistency: No API payload or data type changes are introduced.
- Scope check: Backend, importer, model logic, and questionnaire inference are out of scope.
