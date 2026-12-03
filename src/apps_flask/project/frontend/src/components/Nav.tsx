import { ReactNode } from "react";
import { useAsync } from "../api/useAsync";
import { fetchHealth } from "../api/endpoints";

export function HealthDot() {
  const health = useAsync(() => fetchHealth(), []);
  const ok = health.status === "ready";
  const loading = health.status === "loading";
  return (
    <div className="flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-medium dark:border-slate-700 dark:bg-slate-900">
      <span
        className={`h-2 w-2 rounded-full ${
          loading
            ? "animate-pulse bg-amber-400"
            : ok
            ? "bg-success-DEFAULT"
            : "bg-danger-DEFAULT"
        }`}
      />
      <span className="text-slate-600 dark:text-slate-300">
        {loading ? "Checking API" : ok ? "Flask API online" : "API offline"}
      </span>
    </div>
  );
}

export function TabBar({
  tabs,
  active,
  onSelect,
  right,
}: {
  tabs: { id: string; label: string }[];
  active: string;
  onSelect: (id: string) => void;
  right?: ReactNode;
}) {
  return (
    <div className="sticky top-0 z-20 border-b border-slate-200 bg-slate-100/90 backdrop-blur dark:border-slate-800 dark:bg-slate-950/90">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3">
        <nav className="flex flex-wrap gap-1">
          {tabs.map((t) => (
            <button
              key={t.id}
              onClick={() => onSelect(t.id)}
              className={`rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                active === t.id
                  ? "bg-indigo-600 text-white"
                  : "text-slate-600 hover:bg-slate-200 dark:text-slate-300 dark:hover:bg-slate-800"
              }`}
            >
              {t.label}
            </button>
          ))}
        </nav>
        {right}
      </div>
    </div>
  );
}
