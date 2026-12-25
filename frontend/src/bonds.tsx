import {
  Link,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import {
  api,
  Chart,
  Range,
  State,
  date,
  fmt,
  invalid,
  useData,
} from "./shared";
import { grades } from "./overview";
type Trade = {
  date: string;
  ytm: string;
  price: string | null;
  spread_bps: string | null;
  volume: number | null;
};
type Bond = {
  isin: string;
  name: string;
  issuer: string;
  sector: string;
  rating: string;
  maturity: string;
  coupon: string;
  face_value: string;
  issue_date: string;
  latest_date: string;
  latest_yield: string;
  latest_price: string;
  spread_bps: string;
  source_name: string;
};
type Page<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};
const risk = (b: Bond) =>
  !b.rating
    ? "Unavailable"
    : b.rating.startsWith("BBB")
      ? "Elevated"
      : b.rating.startsWith("AA")
        ? "Lower"
        : "Moderate";
export function Explorer() {
  const [p, set] = useSearchParams();
  const q = useData<Page<Bond>>("bonds/?" + p);
  const go = useNavigate();
  const change = (key: string, value: string) => {
    const next = new URLSearchParams(p);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page");
    set(next);
  };
  const page = Number(p.get("page") || 1);
  const sort = p.get("ordering") || "isin";
  const cols = [
    ["ISIN", "isin"],
    ["Issuer", "issuer__name"],
    ["Coupon", "coupon"],
    ["Rating", "rating"],
    ["Maturity", "maturity"],
    ["Yield", "latest_yield"],
    ["Price", "latest_price"],
    ["Spread"],
    ["Risk¹"],
    ["Trade date"],
  ];
  return (
    <>
      <div className="heading">
        <div>
          <h1>Bond Explorer</h1>
          <small>Demonstration data · Price per ₹100 · Spreads in bps</small>
        </div>
        <Link to="/" className="accent">
          Return to overview
        </Link>
      </div>
      {p.has("as_of") && (
        <p className="mb-3">
          Snapshot {date(p.get("as_of")!)}{" "}
          {p.has("bucket") && " · " + p.get("bucket") + " years remaining"}{" "}
          {p.has("matched") && " · Matched spreads only"}
        </p>
      )}
      <form
        className="card flex items-end gap-3 flex-wrap mb-4"
        key={p.toString()}
        onSubmit={(e) => {
          e.preventDefault();
          const next = new URLSearchParams(p);
          new FormData(e.currentTarget).forEach((v, k) =>
            v ? next.set(k, String(v)) : next.delete(k),
          );
          next.delete("page");
          set(next);
        }}
      >
        <label>
          ISIN or issuer
          <input
            name="search"
            defaultValue={p.get("search") || ""}
            placeholder="Search securities"
          />
        </label>
        <label>
          Rating
          <select
            aria-label="Rating"
            name="rating"
            defaultValue={p.get("rating") || ""}
          >
            <option value="">All ratings</option>
            {grades.map((g) => (
              <option key={g}>{g}</option>
            ))}
          </select>
        </label>
        {["gte", "lte"].map((op, i) => (
          <label key={op}>
            Matures {i ? "by" : "from"}
            <input
              type="date"
              name={"maturity__" + op}
              defaultValue={p.get("maturity__" + op) || ""}
            />
          </label>
        ))}
        <button className="primary">Apply</button>
        <button
          type="button"
          onClick={(e) => {
            e.currentTarget.form?.reset();
            set({});
          }}
        >
          Reset
        </button>
      </form>
      {!q.data ? (
        <State q={q} />
      ) : (
        <div className="card">
          <h2>{q.data.count} securities</h2>
          {!q.data.count ? (
            <p className="my-5 muted">
              No bonds match. Try widening the maturity range or resetting the
              filters.
            </p>
          ) : (
            <>
              <div className="overflow-auto">
                <table>
                  <thead>
                    <tr>
                      {cols.map(([name, key]) => (
                        <th key={name}>
                          {key ? (
                            <button
                              onClick={() =>
                                change(
                                  "ordering",
                                  (sort.split(",")[0] === key ? "-" : "") +
                                    key +
                                    (key === "isin" ? "" : ",isin"),
                                )
                              }
                            >
                              {name}{" "}
                              {sort.split(",")[0].replace("-", "") === key
                                ? sort.startsWith("-")
                                  ? "↓"
                                  : "↑"
                                : "↕"}
                            </button>
                          ) : (
                            name
                          )}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {q.data.results.map((b) => (
                      <tr
                        key={b.isin}
                        className="cursor-pointer"
                        onClick={() => go("/bonds/" + b.isin)}
                      >
                        <td>
                          <Link
                            onClick={(e) => e.stopPropagation()}
                            className="accent font-semibold"
                            to={"/bonds/" + b.isin}
                          >
                            {b.isin}
                          </Link>
                        </td>
                        <td>{b.issuer}</td>
                        <td>{fmt(b.coupon, "%")}</td>
                        <td>
                          <span className="badge">{b.rating}</span>
                        </td>
                        <td>{date(b.maturity)}</td>
                        <td>{fmt(b.latest_yield, "%")}</td>
                        <td>{fmt(b.latest_price)}</td>
                        <td>{fmt(b.spread_bps)}</td>
                        <td>{risk(b)}</td>
                        <td>{date(b.latest_date)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="flex gap-3 items-center justify-end">
                <button
                  disabled={!q.data.previous}
                  onClick={() => change("page", String(page - 1))}
                >
                  Previous
                </button>
                {page} / {Math.ceil(q.data.count / 25)}
                <button
                  disabled={!q.data.next}
                  onClick={() => change("page", String(page + 1))}
                >
                  Next
                </button>
              </div>
            </>
          )}
          <small>
            ¹ Illustrative rating bands · A dash means unavailable. Details open
            at the latest observation.
          </small>
        </div>
      )}
    </>
  );
}
function History({ isin }: { isin: string }) {
  const [p, set] = useSearchParams();
  const [metric, choose] =
    useState<keyof Pick<Trade, "ytm" | "price" | "spread_bps">>("ytm");
  const q = useQuery({
    queryKey: ["history", isin, p.toString()],
    enabled: !invalid(p),
    queryFn: async ({ signal }) => {
      let page = 1;
      const rows: Trade[] = [];
      while (true) {
        const { data } = await api.get<Page<Trade>>(
          "bonds/" + isin + "/history/",
          {
            signal,
            params: {
              page,
              date__gte: p.get("start") || undefined,
              date__lte: p.get("end") || undefined,
            },
          },
        );
        rows.push(...data.results);
        if (!data.next) return rows.reverse();
        page++;
      }
    },
  });
  return (
    <section>
      <div className="heading">
        <label>
          Performance
          <select
            aria-label="Performance"
            value={metric}
            onChange={(e) => choose(e.target.value as typeof metric)}
          >
            <option value="ytm">Yield</option>
            <option value="price">Price</option>
            <option value="spread_bps">Spread</option>
          </select>
        </label>
        <Range params={p} set={set} />
      </div>
      {invalid(p) ? (
        <p>Start must precede the end date.</p>
      ) : !q.data ? (
        <State q={q} />
      ) : (
        <>
          <Chart
            title={
              {
                ytm: "Historical yield",
                price: "Historical price",
                spread_bps: "Credit spread",
              }[metric]
            }
            unit={{ ytm: "%", price: "₹ per 100", spread_bps: "bps" }[metric]}
            labels={q.data.map((t) => date(t.date))}
            values={q.data.map((t) =>
              t[metric] == null ? null : Number(t[metric]),
            )}
          />
          <details className="card">
            <summary className="cursor-pointer">
              Trade observations ({q.data.length})
            </summary>
            <div className="overflow-auto max-h-72">
              <table>
                <thead>
                  <tr>
                    {["Date", "Yield", "Price", "Spread (bps)", "Volume"].map(
                      (t) => (
                        <th key={t}>{t}</th>
                      ),
                    )}
                  </tr>
                </thead>
                <tbody>
                  {q.data
                    .slice()
                    .reverse()
                    .map((t, i) => (
                      <tr key={i}>
                        <td>{date(t.date)}</td>
                        <td>{fmt(t.ytm, "%")}</td>
                        <td>{fmt(t.price)}</td>
                        <td>{fmt(t.spread_bps)}</td>
                        <td>{t.volume ?? "—"}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      )}
    </section>
  );
}
function Related({ bond, issuer = false }: { bond: Bond; issuer?: boolean }) {
  const q = useData<Page<Bond>>(
    issuer
      ? "bonds/?issuer=" + encodeURIComponent(bond.issuer)
      : "bonds/" + bond.isin + "/similar/",
  );
  const rows = q.data?.results
    .filter(
      (b) => b.isin !== bond.isin && (!issuer || b.issuer === bond.issuer),
    )
    .slice(0, 5);
  return (
    <section className="card">
      <h2>{issuer ? "Issuer · " + bond.issuer : "Similar bonds"}</h2>
      <small>
        {issuer
          ? bond.sector + " · Other securities"
          : "Matching rating or sector · Latest yield"}
      </small>
      {!rows ? (
        <State q={q} />
      ) : rows.length ? (
        rows.map((b) => (
          <Link
            className="flex justify-between gap-2 flex-wrap py-3 border-b"
            key={b.isin}
            to={"/bonds/" + b.isin}
          >
            <span className="accent">{b.isin}</span>
            <span>
              {b.rating} · {date(b.maturity)} · {fmt(b.latest_yield, "%")}
            </span>
          </Link>
        ))
      ) : (
        <p>No related securities.</p>
      )}
    </section>
  );
}
export function Detail() {
  const { isin } = useParams();
  const q = useData<Bond>("bonds/" + encodeURIComponent(isin!) + "/");
  if (!q.data) return <State q={q} />;
  const b = q.data;
  return (
    <div className="space-y-4">
      <Link className="accent" to="/bonds">
        ← Bond Explorer
      </Link>
      <section className="card mt-3">
        <div className="heading">
          <div>
            <small>
              {b.isin} · {b.source_name} · Demo
            </small>
            <h1>{b.name}</h1>
          </div>
          <span className="badge">{b.rating}</span>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {[
            ["Coupon", fmt(b.coupon, "%")],
            ["Face value", "₹" + fmt(b.face_value)],
            ["Issued", date(b.issue_date)],
            ["Maturity", date(b.maturity)],
            ["Latest yield", fmt(b.latest_yield, "%")],
            ["Price / ₹100", fmt(b.latest_price)],
            ["Spread", fmt(b.spread_bps, " bps")],
            ["Last trade", date(b.latest_date)],
          ].map(([k, v]) => (
            <div key={k}>
              <small>{k}</small>
              <h2>{v}</h2>
            </div>
          ))}
        </div>
      </section>
      <History isin={b.isin} />
      <section className="card">
        <h2>Risk analysis · Illustrative</h2>
        <p>
          {risk(b)} credit risk band based on {b.rating}. Liquidity risk is
          unassessed.
        </p>
        <small>
          AA and above · Lower / A · Moderate / BBB · Elevated. No default
          probability is estimated.
        </small>
      </section>
      <div className="grid xl:grid-cols-2 gap-4">
        <Related bond={b} issuer />
        <Related bond={b} />
      </div>
      <section className="card muted">
        <h2>Predictions & explainability</h2>Demonstration forecasts and feature
        contributions are planned for Phase 4.
      </section>
    </div>
  );
}
