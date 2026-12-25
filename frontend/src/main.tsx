import { createRoot } from "react-dom/client";
import { useState } from "react";
import {
  BrowserRouter,
  NavLink,
  Routes,
  Route,
  Link,
  useLocation,
} from "react-router-dom";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import { create } from "zustand";
import { api, GlobalSearch } from "./shared";
import { Overview } from "./overview";
import { Explorer, Detail } from "./bonds";
import * as Dialog from "@radix-ui/react-dialog";
import {
  LayoutDashboard,
  Landmark,
  ChartSpline,
  Layers,
  SlidersHorizontal,
  BriefcaseBusiness,
  Database,
  Sun,
  Moon,
  PanelLeft,
  Menu,
  X,
  Activity,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import "./style.css";

const pages = [
  ["/", "Overview", LayoutDashboard, ""],
  [
    "/bonds",
    "Bond Explorer",
    Landmark,
    "Search by issuer, ISIN, rating or maturity and inspect trading history.",
  ],
  [
    "/predictions",
    "Predictions",
    ChartSpline,
    "Explore simulated corporate yields, benchmark yields and spreads.",
  ],
  [
    "/explainability",
    "Explainability",
    Layers,
    "Compare illustrative feature contributions across securities.",
  ],
  [
    "/scenarios",
    "Scenario Simulator",
    SlidersHorizontal,
    "Adjust benchmark rates and credit assumptions to compare outcomes.",
  ],
  [
    "/portfolio",
    "Portfolio",
    BriefcaseBusiness,
    "Manage holdings and inspect issuer and rating exposure.",
  ],
  [
    "/data",
    "Data & Analytics",
    Database,
    "Inspect data sources, quality and historical coverage.",
  ],
] as const;
const client = new QueryClient();
const useLayout = create<{ compact: boolean; toggle: () => void }>((set) => ({
  compact: false,
  toggle: () => set((s) => ({ compact: !s.compact })),
}));
function Sidebar({
  compact = false,
  close,
}: {
  compact?: boolean;
  close?: () => void;
}) {
  return (
    <div className="flex flex-col h-full px-3 py-5">
      <div className="flex gap-3 items-center px-3 mb-10">
        <Activity className="text-teal-300" size={28} />
        {!compact && (
          <strong className="text-xl tracking-tight">Bond Atlas</strong>
        )}
      </div>
      <nav className="space-y-1">
        {pages.map(([path, label, Icon]) => (
          <NavLink
            key={path}
            to={path}
            title={label}
            onClick={close}
            className="flex items-center gap-3 p-3 rounded-lg text-sm hover:bg-white/10"
          >
            <Icon size={19} />
            {!compact && label}
          </NavLink>
        ))}
      </nav>
      {!compact && (
        <div className="mt-auto px-3 text-xs text-slate-300">
          Indian fixed income · Demo
        </div>
      )}
    </div>
  );
}
function Drawer() {
  const [open, set] = useState(false);
  return (
    <Dialog.Root open={open} onOpenChange={set}>
      <Dialog.Trigger asChild>
        <Button aria-label="Open navigation" className="md:hidden">
          <Menu size={19} />
        </Button>
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed z-40 inset-0 bg-black/40" />
        <Dialog.Content className="rail z-50 fixed inset-y-0 left-0 w-64">
          <Dialog.Title className="sr-only">Navigation</Dialog.Title>
          <Dialog.Description className="sr-only">
            Select a dashboard section
          </Dialog.Description>
          <Dialog.Close className="absolute right-4 top-6" aria-label="Close">
            <X size={20} />
          </Dialog.Close>
          <Sidebar close={() => set(false)} />
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
function Status() {
  const { data, isError, refetch } = useQuery({
    queryKey: ["health"],
    queryFn: async () => (await api.get("health/")).data,
    retry: 1,
    refetchInterval: 30000,
  });
  return (
    <div role="status" className="flex items-center gap-2 text-xs">
      <span
        className={
          "size-2 rounded-full " +
          (isError
            ? "bg-amber-500"
            : data?.status === "ok"
              ? "bg-teal-500"
              : "bg-slate-400")
        }
      />
      {isError ? (
        <Button onClick={() => refetch()}>Connection failed · Retry</Button>
      ) : data?.status === "ok" ? (
        "API & database connected"
      ) : (
        "Checking connection…"
      )}
    </div>
  );
}
function App() {
  const { compact, toggle } = useLayout();
  const [dark, setDark] = useState(() => localStorage.theme === "dark");
  const { pathname } = useLocation();
  const title = pathname.startsWith("/bonds/")
    ? "Bond details"
    : pages.find(([path]) => path === pathname)?.[1];
  return (
    <div className={"flex min-h-screen " + (dark ? "dark" : "")}>
      <aside
        className={
          "rail sticky top-0 h-screen hidden md:block " +
          (compact ? "w-20" : "w-60")
        }
      >
        <Sidebar compact={compact} />
      </aside>
      <div className="flex-1 min-w-0">
        <header className="surface border-b flex items-center gap-2 px-3 sm:px-6 min-h-17 flex-wrap">
          <Drawer />
          <Button
            aria-label="Toggle sidebar"
            className="hidden md:inline-flex"
            onClick={toggle}
          >
            <PanelLeft size={18} />
          </Button>
          <span className="hidden sm:inline muted text-sm">Workspace /</span>
          <strong className="text-sm">{title ?? "Page unavailable"}</strong>
          <GlobalSearch />
          <div className="ml-auto hidden lg:block">
            <Status />
          </div>
          <Button
            aria-label="Switch theme"
            onClick={() => {
              localStorage.theme = dark ? "light" : "dark";
              setDark(!dark);
            }}
          >
            {dark ? <Sun size={19} /> : <Moon size={19} />}
          </Button>
        </header>
        <main className="p-4 lg:p-7 max-w-7xl mx-auto">
          <Routes>
            <Route path="/bonds" element={<Explorer />} />
            <Route path="/bonds/:isin" element={<Detail key={pathname} />} />
            <Route path="/" element={<Overview />} />
            <Route
              path="*"
              element={
                <section className="surface rounded-xl p-8 border">
                  <h1 className="text-2xl font-semibold">
                    {title ?? "Page unavailable"}
                  </h1>
                  <p className="muted my-4">
                    {title ? "This module is planned for a later phase." : ""}
                  </p>
                  <Link className="accent" to="/">
                    Return to overview
                  </Link>
                </section>
              }
            />
          </Routes>
        </main>
      </div>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
);
