type EmbeddedMetricCellProps = {
  npsLike?: number | null;
  mean?: number | null;
  sample?: number | null;
  promoter?: number | null;
  passive?: number | null;
  detractor?: number | null;
};

export function EmbeddedMetricCell({
  npsLike,
  mean,
  sample,
  promoter,
  passive,
  detractor,
}: EmbeddedMetricCellProps) {
  const value = asNumber(npsLike);
  const percentPoint = value === null ? null : Math.round(value * 100);
  const width = percentPoint === null ? 0 : Math.max(0, Math.min(100, percentPoint + 100) / 2);

  return (
    <div className="embedded-metric">
      <div className="embedded-metric__top">
        <strong>{percentPoint === null ? "-" : percentPoint}</strong>
        <span>
          均值 {formatNumber(mean)} · 样本 {formatNumber(sample)}
        </span>
      </div>
      <div className="embedded-metric__track" aria-hidden="true">
        <span style={{ width: `${width}%` }} />
      </div>
      <div className="embedded-metric__split">
        <span>P {formatNumber(promoter)}</span>
        <span>Pa {formatNumber(passive)}</span>
        <span>D {formatNumber(detractor)}</span>
      </div>
    </div>
  );
}

function asNumber(value: unknown) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function formatNumber(value: unknown) {
  const numberValue = asNumber(value);
  return numberValue === null ? "-" : new Intl.NumberFormat("zh-CN").format(numberValue);
}
