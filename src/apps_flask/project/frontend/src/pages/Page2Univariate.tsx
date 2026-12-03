import { useState, useMemo } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { useAsync } from "../api/useAsync";
import {
  fetchPage2Catalog,
  fetchUnivariate,
  VariableCatalogItem,
} from "../api/endpoints";
import { PageHeader, Card, Kpi } from "../components/ui";
import { AsyncBoundary } from "../components/AsyncBoundary";

const ECOGROUPS = ["ALL", "Poor", "Mid", "Rich"];
const GROUP_ORDER = ["Target", "Latent_SVC", "_comp", "_triv", "Z_sys", "Semantic_Score"];

function CatalogSelect({
  variables,
  value,
  onChange,
}: {
  variables: VariableCatalogItem[];
  value: string;
  onChange: (name: string) => void;
}) {
  return (
    <select className="select w-full" value={value} onChange={(e) => onChange(e.target.value)}>
      {GROUP_ORDER.filter((g) => variables.some((v) => v.group === g)).map((g) => (
        <optgroup key={g} label={g}>
          {variables
            .filter((v) => v.group === g)
            .map((v) => (
              <option key={v.name} value={v.name}>
                {v.label}
              </option>
            ))}
        </optgroup>
      ))}
      {variables
        .filter((v) => !GROUP_ORDER.includes(v.group))
        .map((v) => (
          <option key={v.name} value={v.name}>
            {v.label}
          </option>
        ))}
    </select>
  );
}

export default function Page2() {
  const catalog = useAsync(() => fetchPage2Catalog(), []);
  const [varName, setVarName] = useState("lrscale");
  const [ecogroup, setEcogroup] = useState("ALL");
  const [cntry, setCntry] = useState("ALL");

  const stats = useAsync(() => fetchUnivariate(varName, ecogroup, cntry), [
    varName,
    ecogroup,
    cntry,
  ]);

  const selectedMeta = useMemo(() => {
    if (catalog.status !== "ready") return null;
    return catalog.data.variables.find((v) => v.name === varName) ?? null;
  }, [catalog, varName]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Univariate Profiling"
        subtitle="Weighted descriptive statistics (anweight) for any variable in the semantic feature table."
      />

      <Card title="Filter bar">
        <div className="grid gap-4 md:grid-cols-[2fr_1fr_1fr]">
          <label className="block">
            <span className="mb-1 block text-xs font-medium text-slate-500">Variable</span>
            {catalog.status === "ready" ? (
              <CatalogSelect
                variables={catalog.data.variables}
                value={varName}
                onChange={setVarName}
              />
            ) : (
              <select className="select w-full" disabled>
                <option>Loading catalog...</option>
              </select>
            )}
          </label>
          <label className="block">
            <span className="mb-1 block text-xs font-medium text-slate-500">Economic tier</span>
            <select
              className="select w-full"
              value={ecogroup}
              onChange={(e) => setEcogroup(e.target.value)}
            >
              {ECOGROUPS.map((g) => (
                <option key={g}>{g}</option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="mb-1 block text-xs font-medium text-slate-500">
              Country (ISO-2 or ALL)
            </span>
            <input
              className="select w-full uppercase"
              value={cntry}
              maxLength={3}
              onChange={(e) => setCntry(e.target.value.toUpperCase())}
              placeholder="ALL"
            />
          </label>
        </div>

        {/* Variable Descriptor & Scale Anchor Labels */}
        {selectedMeta && (
          <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 dark:border-slate-800 dark:bg-slate-800/50">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="rounded bg-indigo-100 px-2 py-0.5 font-mono text-xs font-semibold text-indigo-700 dark:bg-indigo-900/40 dark:text-indigo-300">
                  {selectedMeta.name}
                </span>
                <span className="text-xs font-semibold text-slate-800 dark:text-slate-200">
                  {selectedMeta.label}
                </span>
              </div>
              <div className="flex items-center gap-3 font-mono text-xs text-slate-600 dark:text-slate-300">
                <span>
                  Min: <strong>{selectedMeta.min_label ?? selectedMeta.min}</strong>
                </span>
                <span>|</span>
                <span>
                  Max: <strong>{selectedMeta.max_label ?? selectedMeta.max}</strong>
                </span>
              </div>
            </div>
            {selectedMeta.description && (
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
                {selectedMeta.description}
              </p>
            )}
          </div>
        )}
      </Card>

      <AsyncBoundary state={stats}>
        {stats.status === "ready" && stats.data.n_valid === 0 ? (
          <Card>
            <p className="text-sm text-slate-500">
              No valid rows for this variable/filter combination.
            </p>
          </Card>
        ) : stats.status === "ready" ? (
          <>
            <div className="grid grid-cols-2 gap-4 md:grid-cols-5">
              <Kpi label="N valid" value={stats.data.n_valid.toLocaleString()} />
              <Kpi label="Weighted mean" value={stats.data.stats.weighted_mean ?? "—"} />
              <Kpi label="Median" value={stats.data.stats.median ?? "—"} />
              <Kpi label="IQR" value={stats.data.stats.iqr ?? "—"} />
              <Kpi label="Weighted std" value={stats.data.stats.weighted_std ?? "—"} />
            </div>

            <Card
              title="Weighted distribution"
              subtitle={`bin on X, weighted % of respondents on Y — ${varName}`}
            >
              <div className="h-80 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={stats.data.histogram}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#94a3b833" />
                    <XAxis
                      dataKey="bin"
                      tick={{ fontSize: 11, fill: "#64748b" }}
                      interval={0}
                      angle={-30}
                      textAnchor="end"
                      height={60}
                    />
                    <YAxis
                      tick={{ fontSize: 11, fill: "#64748b" }}
                      label={{
                        value: "weighted %",
                        angle: -90,
                        position: "insideLeft",
                        style: { fill: "#64748b", fontSize: 12 },
                      }}
                    />
                    <Tooltip
                      formatter={(v: number | string) => [`${v}%`, "weighted"]}
                      contentStyle={{
                        background: "#0f172a",
                        border: "1px solid #334155",
                        borderRadius: 8,
                        color: "#e2e8f0",
                      }}
                    />
                    <Bar dataKey="weighted_pct" fill="#6366f1" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </>
        ) : null}
      </AsyncBoundary>
    </div>
  );
}