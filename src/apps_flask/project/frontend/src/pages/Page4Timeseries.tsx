import { useMemo, useState } from "react";
import {
  ComposedChart,
  Line,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  BarChart,
  Bar,
} from "recharts";
import { useAsync } from "../api/useAsync";
import {
  fetchPage4Timeseries,
  simulateSarimax,
  SarimaxResponse,
} from "../api/endpoints";
import { PageHeader, Card, Spinner, ErrorState } from "../components/ui";

const SHOCK_VARS = [
  { key: "gdcapita", label: "GDP per capita", step: 500, min: -5000, max: 5000 },
  { key: "inflation", label: "Inflation (pp)", step: 0.5, min: -10, max: 10 },
  { key: "unemploy", label: "Unemployment (pp)", step: 0.5, min: -10, max: 10 },
  { key: "govdebt", label: "Government debt (% GDP)", step: 5, min: -50, max: 50 },
  { key: "ginicoef", label: "Gini coefficient", step: 1, min: -10, max: 10 },
];

const COUNTRIES = [
  { code: "DE", label: "Germany (Rich)" },
  { code: "ES", label: "Spain (Mid)" },
  { code: "BG", label: "Bulgaria (Poor)" },
];

function extractHistory(ts: Record<string, unknown>) {
  // ts_dicts structure is flexible; collect any {cntry: {years: [], values: []}} shapes we can find.
  const series: { country: string; year: number; value: number }[] = [];
  for (const [key, val] of Object.entries(ts)) {
    if (val && typeof val === "object" && !Array.isArray(val)) {
      const entry = val as Record<string, unknown>;
      const years = entry.years ?? entry.val_years;
      const values =
        entry.values ??
        entry.mean_values ??
        entry.vals ??
        entry.series ??
        (entry.target === "lrscale" ? entry.lrscale : undefined);
      if (Array.isArray(years) && Array.isArray(values)) {
        years.forEach((y, i) => {
          const v = values[i];
          if (typeof v === "number" && typeof y === "number") {
            series.push({ country: key.toUpperCase(), year: y, value: v });
          }
        });
      }
    }
  }
  return series;
}

function SarimaxSimulator() {
  const [cntry, setCntry] = useState("ES");
  const [target, setTarget] = useState("lrscale");
  const [shocks, setShocks] = useState<Record<string, number>>({
    gdcapita: 0,
    inflation: 0,
    unemploy: 0,
    govdebt: 0,
    ginicoef: 0,
  });
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<SarimaxResponse | null>(null);

  async function run() {
    setRunning(true);
    setError(null);
    try {
      const res = await simulateSarimax({ cntry, target, shocks });
      setResult(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Simulation failed");
    } finally {
      setRunning(false);
    }
  }

  const chartData = result
    ? result.years.map((y, i) => ({
        year: String(y),
        forecast: result.forecast_mean[i],
        lower: result.ci_lower[i],
        upper: result.ci_upper[i],
      }))
    : [];

  return (
    <Card
      title="Macro shock simulator (SARIMAX)"
      subtitle="Perturb macro drivers and re-forecast the ideological trajectory with 95% confidence bounds."
    >
      <div className="grid gap-5 lg:grid-cols-[320px_1fr]">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <label className="block">
              <span className="mb-1 block text-xs font-medium text-slate-500">Country</span>
              <select className="select w-full" value={cntry} onChange={(e) => setCntry(e.target.value)}>
                {COUNTRIES.map((c) => (
                  <option key={c.code} value={c.code}>
                    {c.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="block">
              <span className="mb-1 block text-xs font-medium text-slate-500">Target</span>
              <select className="select w-full" value={target} onChange={(e) => setTarget(e.target.value)}>
                <option value="lrscale">lrscale</option>
                <option value="happy">happy</option>
              </select>
            </label>
          </div>

          {SHOCK_VARS.map((s) => (
            <label key={s.key} className="block">
              <span className="mb-1 flex justify-between text-xs font-medium text-slate-500">
                {s.label}
                <span className="font-mono text-indigo-600 dark:text-indigo-400">
                  {shocks[s.key] > 0 ? "+" : ""}
                  {shocks[s.key]}
                </span>
              </span>
              <input
                type="range"
                min={s.min}
                max={s.max}
                step={s.step}
                value={shocks[s.key]}
                onChange={(e) =>
                  setShocks({ ...shocks, [s.key]: Number(e.target.value) })
                }
              />
            </label>
          ))}

          <div className="flex gap-2">
            <button className="btn-primary flex-1" onClick={run} disabled={running}>
              {running ? "Simulating..." : "Run simulation"}
            </button>
            <button
              className="btn-ghost"
              onClick={() =>
                setShocks({
                  gdcapita: 0,
                  inflation: 0,
                  unemploy: 0,
                  govdebt: 0,
                  ginicoef: 0,
                })
              }
            >
              Zero
            </button>
          </div>
          {error && (
            <p className="rounded-lg bg-danger-DEFAULT/10 px-3 py-2 text-xs text-danger-DEFAULT">
              {error}
            </p>
          )}
        </div>

        <div className="min-h-[380px] rounded-lg border border-slate-200 p-3 dark:border-slate-800">
          {running ? (
            <Spinner />
          ) : result ? (
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#94a3b833" />
                <XAxis dataKey="year" tick={{ fontSize: 11, fill: "#64748b" }} />
                <YAxis tick={{ fontSize: 11, fill: "#64748b" }} domain={["auto", "auto"]} />
                <Tooltip
                  contentStyle={{
                    background: "#0f172a",
                    border: "1px solid #334155",
                    borderRadius: 8,
                    color: "#e2e8f0",
                  }}
                />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Area
                  type="monotone"
                  dataKey="upper"
                  name="95% CI upper"
                  stroke="none"
                  fill="#6366f1"
                  fillOpacity={0.12}
                />
                <Area
                  type="monotone"
                  dataKey="lower"
                  name="95% CI lower"
                  stroke="none"
                  fill="#ffffff"
                  fillOpacity={0}
                />
                <Line
                  type="monotone"
                  dataKey="forecast"
                  name="forecast mean"
                  stroke="#6366f1"
                  strokeWidth={2.5}
                  dot={false}
                />
              </ComposedChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex h-full items-center justify-center text-sm text-slate-500">
              Set the shocks and run the simulation to see the forecast.
            </div>
          )}
        </div>
      </div>
    </Card>
  );
}

function PartyVoteChart({ ts }: { ts: Record<string, unknown> }) {
  // Spain historical party vote at ESS1/ESS6/ESS11 if present in ts_dicts
  const rows = useMemo(() => {
    const out: { party: string; ess1: number; ess6: number; ess11: number }[] = [];
    for (const [key, val] of Object.entries(ts)) {
      if (/vote|party/i.test(key) && val && typeof val === "object" && !Array.isArray(val)) {
        const entry = val as Record<string, unknown>;
        const parties = entry.parties ?? entry.labels;
        const ess1 = entry.ess1 ?? entry["2002"];
        const ess6 = entry.ess6 ?? entry["2012"];
        const ess11 = entry.ess11 ?? entry["2023"];
        if (Array.isArray(parties) && Array.isArray(ess1)) {
          parties.forEach((p, i) => {
            out.push({
              party: String(p),
              ess1: Number(ess1?.[i] ?? 0),
              ess6: Number((ess6 as number[] | undefined)?.[i] ?? 0),
              ess11: Number((ess11 as number[] | undefined)?.[i] ?? 0),
            });
          });
        }
      }
    }
    return out;
  }, [ts]);

  if (rows.length === 0) return null;
  return (
    <Card title="Spain — party vote breakdown" subtitle="ESS1 / ESS6 / ESS11 waves.">
      <div className="h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows}>
            <CartesianGrid strokeDasharray="3 3" stroke="#94a3b833" />
            <XAxis dataKey="party" tick={{ fontSize: 10, fill: "#64748b" }} />
            <YAxis tick={{ fontSize: 11, fill: "#64748b" }} unit="%" />
            <Tooltip
              contentStyle={{
                background: "#0f172a",
                border: "1px solid #334155",
                borderRadius: 8,
                color: "#e2e8f0",
              }}
            />
            <Legend wrapperStyle={{ fontSize: 11 }} />
            <Bar dataKey="ess1" name="ESS1" fill="#94a3b8" radius={[3, 3, 0, 0]} />
            <Bar dataKey="ess6" name="ESS6" fill="#f59e0b" radius={[3, 3, 0, 0]} />
            <Bar dataKey="ess11" name="ESS11" fill="#6366f1" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}

export default function Page4() {
  const ts = useAsync(() => fetchPage4Timeseries(), []);

  if (ts.status !== "ready") {
    return (
      <>
        <PageHeader
          title="Historical Time Series"
          subtitle="ESS1–ESS11 ideological evolution and macro SARIMAX simulation."
        />
        {ts.status === "loading" ? <Spinner /> : <ErrorState message={ts.error} onRetry={ts.refetch} />}
      </>
    );
  }

  const series = extractHistory(ts.data);
  const years = Array.from(new Set(series.map((s) => s.year))).sort((a, b) => a - b);
  const trendData = years.map((y) => {
    const row: Record<string, number> = { year: y };
    ["DE", "ES", "BG"].forEach((c) => {
      const hit = series.find((s) => s.country === c && s.year === y);
      if (hit) row[c] = hit.value;
    });
    return row;
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Historical Time Series"
        subtitle="ESS1–ESS11 ideological evolution and macro SARIMAX simulation."
      />

      <Card
        title="Ideological trend 2002–2023"
        subtitle="Germany (Rich), Spain (Mid), Bulgaria (Poor). If your ts_dicts use different keys, series appear once they match."
      >
        {trendData.length === 0 ? (
          <p className="text-sm text-slate-500">
            No recognizable series in the timeseries payload — check the structure of
            l8_timeseries_dicts.joblib on the server.
          </p>
        ) : (
          <div className="h-96 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={trendData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#94a3b833" />
                <XAxis dataKey="year" tick={{ fontSize: 11, fill: "#64748b" }} />
                <YAxis
                  tick={{ fontSize: 11, fill: "#64748b" }}
                  label={{
                    value: "mean lrscale",
                    angle: -90,
                    position: "insideLeft",
                    style: { fill: "#64748b", fontSize: 12 },
                  }}
                />
                <Tooltip
                  contentStyle={{
                    background: "#0f172a",
                    border: "1px solid #334155",
                    borderRadius: 8,
                    color: "#e2e8f0",
                  }}
                />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line type="monotone" dataKey="DE" name="Germany" stroke="#10b981" strokeWidth={2.5} dot={false} />
                <Line type="monotone" dataKey="ES" name="Spain" stroke="#6366f1" strokeWidth={2.5} dot={false} />
                <Line type="monotone" dataKey="BG" name="Bulgaria" stroke="#f59e0b" strokeWidth={2.5} dot={false} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        )}
      </Card>

      <PartyVoteChart ts={ts.data} />

      <SarimaxSimulator />
    </div>
  );
}
