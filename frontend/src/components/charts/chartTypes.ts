export type ChartType = "bar" | "line" | "area";

export type ChartSeries = {
  name: string;
  data: Array<number | null>;
  color?: string;
};

export type ChartBucket = {
  label: string;
  rangeLabel?: string;
};
