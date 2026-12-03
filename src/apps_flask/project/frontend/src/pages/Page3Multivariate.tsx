import { useMemo, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ScatterChart,
  Scatter,
  ZAxis,
  Legend,
} from "recharts";
import { useAsync } from "../api/useAsync";
import { fetchPage3Multivariate } from "../api/endpoints";
import { PageHeader, Card } from "../components/ui";
import { AsyncBoundary } from "../components/AsyncBoundary";

const ECO_COLORS: Record<string, string> = {
  Poor: "#f59e0b",
  Mid: "#6366f1",
  Rich: "#10b981",
};

function heatColor(v: number): string {
  // -1..1 -> red..white..blue (diverging, readable on light card bg)
  const clamped = Math.max(-1, Math.min(1, v));
  if (clamped >= 0) {
    const t = clamped;
    return `rgba(99, 102, 241, ${0.08 + 0.85 * t})`;
  }
  const t = -clamped;
  return `rgba(239, 68, 68, ${0.08 + 0.85 * t})`;
}

export default function Page3() {
  const eda = useAsync(() => fetchPage3Multivariate(), []);
  const [sortMode, setSortMode] = useState<"lrscale" | "midpoint">("lrscale");

  const bandKeys = useMemo(() => {
    if (eda.status !== "ready") return [];
    const all = new Set<string>();
    Object.values(eda.data.band_by_systemic_profile_pct).forEach((obj) =>
      Object.keys(obj).forEach((k) => all.add(k))
    );
    return Array.from(all);
  }, [eda]);

  const stackedData = useMemo(() => {
    if (eda.status !== "ready") return [];
    return Object.entries(eda.data.band_by_systemic_profile_pct).map(([profile, dist]) => ({
      profile,
      ...dist,
    }));
  }, [eda]);

  const countryData = useMemo(() => {
    if (eda.status !== "ready") return [];
    const rows = eda.data.by_country.map((c) => ({
      ...c,
      color: ECO_COLORS[c.ecogroup] ?? "#94a3b8",
    }));
    rows.sort((a, b) =>
      sortMode === "lrscale"
        ? a.mean_lrscale - b.mean_lrscale
        : b.midpoint5_pct - a.midpoint5_pct
    );
    return rows;
  }, [eda, sortMode]);

  if (eda.status !== "ready") {
    return (
      <>
        <PageHeader
          title="Multivariate & Semantic EDA"
          subtitle="Archetype × ideology structure, country strata and Spearman correlations."
        />
        <AsyncBoundary state={eda} />
      </>
    );
  }

  const { columns, matrix } = eda.data.spearman_correlation;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Multivariate & Semantic EDA"
        subtitle="Archetype × ideology structure, country strata and Spearman correlations."
      />

      <Card
        title="Ideological band by systemic archetype"
        subtitle="Stacked % within each archetype. Note the midpoint-5 pile-up among Nihilists."
      >
        <div className="h-96 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={stackedData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#94a3b833" />
              <XAxis
                dataKey="profile"
                tick={{ fontSize: 11, fill: "#64748b" }}
                interval={0}
                angle={-15}
                textAnchor="end"
                height={70}
              />
              <YAxis
                tick={{ fontSize: 11, fill: "#64748b" }}
                unit="%"
                domain={[0, 100]}
              />
              <Tooltip
                formatter={(v: number | string) => [`${v}%`, ""]}
                contentStyle={{
                  background: "#0f172a",
                  border: "1px solid #334155",
                  borderRadius: 8,
                  color: "#e2e8f0",
                }}
              />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              {bandKeys.map((k, i) => (
                <Bar
                  key={k}
                  dataKey={k}
                  stackId="bands"
                  fill={["#ef4444", "#f97316", "#64748b", "#3b82f6", "#10b981"][i % 5]}
                />
              ))}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <Card
        title="Country ranking"
        subtitle="Mean left-right self-placement vs share of midpoint-5 answers, colored by economic tier."
        // sort toggle lives in the header row below
      >
        <div className="mb-4 flex gap-2">
          <button
            className={sortMode === "lrscale" ? "btn-primary" : "btn-ghost"}
            onClick={() => setSortMode("lrscale")}
          >
            Sort by mean lrscale
          </button>
          <button
            className={sortMode === "midpoint" ? "btn-primary" : "btn-ghost"}
            onClick={() => setSortMode("midpoint")}
          >
            Sort by midpoint-5 %
          </button>
        </div>
        <div className="h-[520px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <ScatterChart margin={{ left: 8, right: 16, top: 8, bottom: 40 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#94a3b833" />
              <XAxis
                dataKey="mean_lrscale"
                name="mean lrscale"
                type="number"
                domain={["dataMin - 0.5", "dataMax + 0.5"]}
                tick={{ fontSize: 11, fill: "#64748b" }}
                label={{
                  value: "mean lrscale (0–10)",
                  position: "insideBottom",
                  offset: -8,
                  style: { fill: "#64748b", fontSize: 12 },
                }}
              />
              <YAxis
                dataKey="midpoint5_pct"
                name="midpoint-5 %"
                tick={{ fontSize: 11, fill: "#64748b" }}
                label={{
                  value: "midpoint-5 answers (%)",
                  angle: -90,
                  position: "insideLeft",
                  style: { fill: "#64748b", fontSize: 12 },
                }}
              />
              <ZAxis dataKey="n_respondents" range={[40, 400]} name="n" />
              <Tooltip
                cursor={{ strokeDasharray: "3 3" }}
                formatter={(v: number | string, name: string) => [v, name]}
                labelFormatter={() => ""}
                contentStyle={{
                  background: "#0f172a",
                  border: "1px solid #334155",
                  borderRadius: 8,
                  color: "#e2e8f0",
                }}
                // eslint-disable-next-line @typescript-eslint/no-explicit-any
                content={({ payload }: any) => {
                  if (!payload || !payload.length) return null;
                  const d = payload[0].payload;
                  return (
                    <div className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-200">
                      <div className="font-semibold">
                        {d.cntry} — {d.macro_region} ({d.ecogroup})
                      </div>
                      <div>mean lrscale: {d.mean_lrscale}</div>
                      <div>midpoint-5: {d.midpoint5_pct}%</div>
                      <div>n = {d.n_respondents.toLocaleString()}</div>
                    </div>
                  );
                }}
              />
              <Legend
                payload={Object.entries(ECO_COLORS).map(([g, color]) => ({
                  value: g,
                  type: "circle",
                  id: g,
                  color,
                }))}
                wrapperStyle={{ fontSize: 11 }}
              />
              {(["Poor", "Mid", "Rich"] as const).map((tier) => (
                <Scatter
                  key={tier}
                  data={countryData.filter((c) => c.ecogroup === tier)}
                  fill={ECO_COLORS[tier]}
                  name={tier}
                />
              ))}
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <Card
        title="Spearman correlation heatmap"
        subtitle="Key variables, weighted rows. Hover a cell to read rho."
        className="overflow-x-auto"
      >
        <table className="border-collapse">
          <thead>
            <tr>
              <th className="th sticky left-0 bg-white dark:bg-slate-900" />
              {columns.map((c) => (
                <th key={c} className="th font-mono text-[10px]">
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.map((row, i) => (
              <tr key={i}>
                <td className="td sticky left-0 bg-white font-mono text-[10px] font-semibold dark:bg-slate-900">
                  {columns[i]}
                </td>
                {row.map((v, j) => (
                  <td
                    key={j}
                    className="h-8 w-16 text-center font-mono text-[10px]"
                    style={{ background: heatColor(v) }}
                    title={`${columns[i]} vs ${columns[j]}: rho = ${v}`}
                  >
                    {i === j ? "—" : v.toFixed(2)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <Card title="By economic stratum" subtitle="Poor / Mid / Rich summary.">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[560px]">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800">
                <th className="th">ecogroup</th>
                <th className="th">n respondents</th>
                <th className="th">mean lrscale</th>
                <th className="th">fake-neutral avg</th>
                <th className="th">ceiling desirability avg</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
              {eda.data.by_ecogroup.map((r) => (
                <tr key={r.ecogroup}>
                  <td className="td font-semibold">{r.ecogroup}</td>
                  <td className="td">{r.n_respondents.toLocaleString()}</td>
                  <td className="td">{r.mean_lrscale}</td>
                  <td className="td">{r.fake_neutral_avg}</td>
                  <td className="td">{r.ceiling_desirability_avg}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
