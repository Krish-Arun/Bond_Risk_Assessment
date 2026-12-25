import { fmt } from "./shared";
import { useEffect, useRef } from "react";
import * as ec from "echarts/core";
import { LineChart, BarChart } from "echarts/charts";
import { GridComponent, TooltipComponent } from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
ec.use([LineChart, BarChart, GridComponent, TooltipComponent, CanvasRenderer]);
export default function Chart({
  title,
  labels,
  values,
  unit,
  bar = false,
  select,
  color,
  percent = false,
  x,
}: {
  title: string;
  labels: string[];
  values: (number | null)[];
  unit: string;
  bar?: boolean;
  select?: (i: number) => void;
  color?: string;
  percent?: boolean;
  x?: number[];
}) {
  const el = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!el.current) return;
    const node = el.current,
      chart = ec.init(node);
    const render = () => {
      const css = getComputedStyle(node),
        v = (key: string) => css.getPropertyValue("--" + key).trim(),
        ink = color || v("accent");
      const sum = values.reduce<number>((a, b) => a + (b || 0), 0);
      chart.setOption({
        animation: false,
        grid: { left: 6, right: 20, top: 24, bottom: 6, containLabel: true },
        tooltip: {
          trigger: "axis",
          confine: true,
          renderMode: "richText",
          valueFormatter: (n: number) =>
            n == null
              ? "Unavailable"
              : (bar ? n : fmt(n)) +
                " " +
                unit +
                (percent && sum ? " · " + fmt((n * 100) / sum, "%") : ""),
        },
        xAxis: {
          type: x ? "value" : "category",
          data: labels,
          boundaryGap: bar,
          axisTick: { show: false },
          axisLine: { show: false },
          splitLine: { show: false },
          axisLabel: {
            color: v("muted"),
            hideOverlap: !bar,
            interval: bar ? 0 : undefined,
            rotate: percent ? 42 : 0,
            formatter: x ? "{value}y" : undefined,
          },
        },
        yAxis: {
          type: "value",
          scale: !bar,
          minInterval: bar ? 1 : undefined,
          axisLabel: { color: v("muted") },
          splitLine: { lineStyle: { color: v("line"), type: "dashed" } },
        },
        series: [
          {
            type: bar ? "bar" : "line",
            data: x ? x.map((n, i) => [n, values[i]]) : values,
            barMaxWidth: 48,
            itemStyle: { color: ink, borderRadius: [5, 5, 0, 0] },
            lineStyle: { width: 2.5 },
            showSymbol: labels.length < 20,
            symbolSize: 6,
            areaStyle: bar
              ? undefined
              : {
                  color: new ec.graphic.LinearGradient(0, 0, 0, 1, [
                    { offset: 0, color: ink + "40" },
                    { offset: 1, color: ink + "02" },
                  ]),
                },
            label: { show: bar, position: "top", color: v("muted") },
          },
        ],
      });
    };
    render();
    if (select) chart.on("click", (p) => select(p.dataIndex));
    const observer = new ResizeObserver(() => chart.resize());
    observer.observe(node);
    const theme = new MutationObserver(render);
    theme.observe(document.querySelector("#root > div")!, {
      attributes: true,
      attributeFilter: ["class"],
    });
    return () => {
      theme.disconnect();
      observer.disconnect();
      chart.dispose();
    };
  }, [labels, values, unit, bar, select, color, percent, x]);
  return (
    <section className="card">
      <div className="flex justify-between items-center gap-2">
        <h2>{title}</h2>
        <small>{unit} · Demo</small>
      </div>
      {values.some((n) => n !== null) ? (
        <div ref={el} role="img" aria-label={title} className="h-56 mt-3" />
      ) : (
        <p className="muted py-12">No observations in this range.</p>
      )}
    </section>
  );
}
