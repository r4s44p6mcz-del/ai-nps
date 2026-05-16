export type ChartType = "bar" | "line" | "area";

export type ChartSeries = {
  name: string;
  data: number[];
  color?: string;
};

export type ChartBucket = {
  label: string;
  rangeLabel?: string;
};
