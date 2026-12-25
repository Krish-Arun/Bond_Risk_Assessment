import axios from "axios";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { Search } from "lucide-react";
import { lazy, Suspense, type ComponentProps } from "react";
const LazyChart = lazy(() => import("./chart"));
export function Chart(props: ComponentProps<typeof LazyChart>) {
  return (
    <Suspense fallback={<div className="card">Loading chart…</div>}>
      <LazyChart {...props} />
    </Suspense>
  );
}
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/v1/",
  timeout: 15000,
});
export function useData<T>(url: string) {
  return useQuery({
    queryKey: [url],
    queryFn: async ({ signal }) => (await api.get<T>(url, { signal })).data,
    staleTime: 60000,
    retry: 1,
  });
}
export const fmt = (v: unknown, suffix = "") =>
  v == null ? "—" : Number(v).toFixed(2) + suffix;
export const date = (d: string) =>
  d
    ? new Date(d + "T00:00:00").toLocaleDateString("en-GB", {
        day: "numeric",
        month: "short",
        year: "numeric",
      })
    : "—";
export function GlobalSearch() {
  const go = useNavigate();
  return (
    <form
      className="ml-auto flex items-center gap-2 muted border rounded-lg px-3 max-sm:order-last max-sm:w-full max-sm:mb-2"
      onSubmit={(e) => {
        e.preventDefault();
        go(
          "/bonds?search=" +
            encodeURIComponent(
              new FormData(e.currentTarget).get("q")!.toString().trim(),
            ),
        );
        e.currentTarget.reset();
      }}
    >
      <Search size={15} />
      <input
        name="q"
        className="outline-none py-2 text-sm min-w-0 w-40"
        aria-label="Global bond search"
        placeholder="Search ISIN or issuer"
      />
    </form>
  );
}
export function State({
  q,
}: {
  q: { isError: boolean; refetch: () => unknown };
}) {
  return (
    <div className="card muted" role="status">
      {q.isError ? (
        <>
          Could not load data.{" "}
          <button onClick={() => q.refetch()}>Retry</button>
        </>
      ) : (
        "Loading data…"
      )}
    </div>
  );
}
export function Range({
  params,
  set,
}: {
  params: URLSearchParams;
  set: (p: URLSearchParams) => void;
}) {
  return (
    <div className="flex gap-2 flex-wrap items-end">
      {["start", "end"].map((k) => (
        <label key={k}>
          {k === "start" ? "From" : "Through"}
          <input
            type="date"
            value={params.get(k) || ""}
            onChange={(e) => {
              const next = new URLSearchParams(params);
              if (e.target.value) next.set(k, e.target.value);
              else next.delete(k);
              set(next);
            }}
          />
        </label>
      ))}
      <button onClick={() => set(new URLSearchParams())}>Reset</button>
    </div>
  );
}
export const invalid = (p: URLSearchParams) =>
  !!p.get("end") && (p.get("start") || "") > p.get("end")!;
