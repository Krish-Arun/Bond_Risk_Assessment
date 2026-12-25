import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Chart, Range, State, useData, fmt, date, invalid } from "./shared";
import { ArrowUpRight } from "lucide-react";
type Snapshot<T> = { as_of: string; data: T };
type Summary = {
  total_bonds: number;
  average_yield: number;
  average_spread_bps: number;
  spread_count: number;
  ratings: Record<string, number>;
};
export const grades = [
  "AAA",
  "AA+",
  "AA",
  "AA-",
  "A+",
  "A",
  "A-",
  "BBB+",
  "BBB",
  "BBB-",
];
export function Overview() {
  const [p, set] = useSearchParams();
  return (
    <>
      <div className="heading">
        <div>
          <h1>Market overview</h1>
          <small>Indian corporate bonds · Demonstration data</small>
        </div>
        <Range params={p} set={set} />
      </div>
      {invalid(p) ? (
        <p>Choose an end date on or after the start date.</p>
      ) : (
        <Market p={p} />
      )}
    </>
  );
}
function Market({ p }: { p: URLSearchParams }) {
  const go = useNavigate();
  const url = (key: string) => "dashboard/" + key + "/?" + p;
  const summary = useData<Snapshot<Summary>>(url("overview")),
    curve = useData<Snapshot<{ tenor_months: number; ytm: string }[]>>(
      url("yield-curve"),
    ),
    trend = useData<Snapshot<{ date: string; spread_bps: number }[]>>(
      url("spread-trends"),
    ),
    maturity = useData<Snapshot<Record<string, number>>>(
      url("maturity-distribution"),
    );
  if (!summary.data) return <State q={summary} />;
  const { data: d, as_of: day } = summary.data;
  if (!day)
    return (
      <div className="card">
        No benchmark observations in this period. Reset the dates to see the
        latest demo snapshot.
      </div>
    );
  const link = (extra: Record<string, string>) =>
    "/bonds?" +
    new URLSearchParams({
      as_of: day,
      ...(p.get("start") ? { start: p.get("start")! } : {}),
      ...extra,
    });
  const ratings = Object.keys(d.ratings).sort(
    (a, b) => grades.indexOf(a) - grades.indexOf(b),
  );
  const buckets = ["0-1", "1-3", "3-5", "5-10", "10+"];
  const cards: [string, string, string, Record<string, string>][] = [
    ["Corporate bonds", String(d.total_bonds), "Active securities", {}],
    [
      "Average yield",
      fmt(d.average_yield, "%"),
      "Yield to maturity",
      { ordering: "-latest_yield" },
    ],
    [
      "Average spread",
      fmt(d.average_spread_bps, " bps"),
      d.spread_count + " matched securities",
      { matched: "true" },
    ],
    [
      "Credit ratings",
      String(ratings.length),
      ratings.length ? ratings[0] + " to " + ratings.at(-1) : "No ratings",
      { ordering: "rating" },
    ],
  ];
  return (
    <>
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3 mb-4">
        {cards.map(([title, value, note, extra]) => (
          <Link className="card metric" key={title} to={link(extra)}>
            <div className="flex justify-between muted">
              {title}
              <ArrowUpRight size={16} />
            </div>
            <strong>{value}</strong>
            <div>{note}</div>
            <small>Demo · {date(day)}</small>
          </Link>
        ))}
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        {curve.data ? (
          <Chart
            title="G-Sec yield curve"
            unit="%"
            labels={curve.data.data.map((t) => t.tenor_months + "m")}
            x={curve.data.data.map((t) => t.tenor_months / 12)}
            values={curve.data.data.map((t) => +t.ytm)}
            select={() => go(link({ ordering: "maturity" }))}
          />
        ) : (
          <State q={curve} />
        )}
        {trend.data ? (
          <Chart
            title="Corporate credit spread"
            color="#5483d9"
            unit="bps"
            labels={trend.data.data.map((t) => date(t.date))}
            values={trend.data.data.map((t) => t.spread_bps)}
            select={(i) =>
              go(
                link({
                  as_of: trend.data.data[i].date,
                  start: trend.data.data[i].date,
                  matched: "true",
                }),
              )
            }
          />
        ) : (
          <State q={trend} />
        )}
        <Chart
          title="Credit rating distribution"
          unit="bonds"
          bar
          percent
          labels={ratings}
          values={ratings.map((r) => d.ratings[r])}
          select={(i) => go(link({ rating: ratings[i] }))}
        />
        {maturity.data ? (
          <Chart
            title="Years to maturity"
            unit="bonds"
            color="#5483d9"
            bar
            labels={buckets}
            values={buckets.map((b) => maturity.data.data[b] || 0)}
            select={(i) => go(link({ bucket: buckets[i] }))}
          />
        ) : (
          <State q={maturity} />
        )}
      </div>
      <p className="muted my-4 text-xs">
        Synthetic market · Latest curve {date(day)} ·{" "}
        {p.get("start") ? "From " + date(p.get("start")!) : "Trailing 365 days"}{" "}
        · Select a bar to inspect bonds.
      </p>
    </>
  );
}
