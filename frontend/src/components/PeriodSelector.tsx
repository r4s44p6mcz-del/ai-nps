export function PeriodSelector({ periodKey = "2026-04" }: { periodKey?: string }) {
  return (
    <section className="toolbar" id="period">
      <label htmlFor="period-select">月份</label>
      <select id="period-select" name="period" value={periodKey} onChange={() => undefined}>
        <option value={periodKey}>{periodKey}</option>
        <option value="90d">90天滚动窗口</option>
      </select>
      <span className="statusPill">续航补能垂直切片</span>
    </section>
  );
}
