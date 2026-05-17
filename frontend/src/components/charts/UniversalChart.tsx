import { useMemo } from "react";
import ReactECharts from "echarts-for-react";
import type { EChartsOption } from "echarts";
import type { ChartBucket, ChartSeries, ChartType } from "./chartTypes";

type UniversalChartProps = {
  buckets: ChartBucket[];
  series: ChartSeries[];
  chartType?: ChartType;
  height?: number;
  smooth?: boolean;
};

export function UniversalChart({
  buckets,
  series,
  chartType = "bar",
  height = 320,
  smooth = false,
}: UniversalChartProps) {
  const option = useMemo<EChartsOption>(() => {
    const labels = buckets.map((bucket) => bucket.label);

    return {
      tooltip: { trigger: "axis", confine: true },
      legend: { bottom: 0, type: "scroll" },
      grid: {
        left: 36,
        right: 20,
        top: 28,
        bottom: 54,
        containLabel: true,
      },
      xAxis: {
        type: "category",
        data: labels,
        axisLabel: { hideOverlap: true },
      },
      yAxis: { type: "value" },
      toolbox: {
        right: 8,
        feature: {
          saveAsImage: {
            title: "导出图片",
            type: "png",
            backgroundColor: "#ffffff",
            pixelRatio: 2,
          },
        },
      },
      series: series.map((item) => ({
        name: item.name,
        type: chartType === "area" ? "line" : chartType,
        data: item.data,
        smooth,
        areaStyle: chartType === "area" ? { opacity: 0.22 } : undefined,
        itemStyle: item.color ? { color: item.color } : undefined,
        barMaxWidth: 44,
      })),
    };
  }, [buckets, chartType, series, smooth]);

  return (
    <ReactECharts
      option={option}
      style={{ height, width: "100%" }}
      notMerge
    />
  );
}
