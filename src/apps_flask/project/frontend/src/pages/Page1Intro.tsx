import { useAsync } from "../api/useAsync";
import { fetchPage1Audit } from "../api/endpoints";
import { API_BASE } from "../api/client";
import { useMemo, useState } from "react";
import { PageHeader, Kpi, Card, PassBadge } from "../components/ui";
import { AsyncBoundary } from "../components/AsyncBoundary";

interface AblationRow {
  [key: string]: unknown;
}

function pick(row: AblationRow, keys: string[]): string {
  for (const k of keys) {
    if (k in row && row[k] !== "" && row[k] !== null && row[k] !== undefined) {
      return String(row[k]);
    }
  }
  return "—";
}

export default function Page1Audit() {
  const audit = useAsync(() => fetchPage1Audit(), []);
  const [zoomed, setZoomed] = useState(false);

  const ablationRows = useMemo(() => {
    if (audit.status !== "ready") return [];
    return [...audit.data.ablation_chart].sort((a, b) =>
      pick(a, ["Experiment_ID", "ID_Exp", "experiment", "id"]).localeCompare(
        pick(b, ["Experiment_ID", "ID_Exp", "experiment", "id"])
      )
    );
  }, [audit]);

  if (audit.status !== "ready") {
    return (
      <>
        <PageHeader
          title="Experimental Audit & Validation"
          subtitle="Ablation ladder (E0–E8), Golden Rules contract checks, Wilcoxon falsification tests, and the certified confusion matrix."
        />
        <AsyncBoundary state={audit} />
      </>
    );
  }

  const data = audit.data;
  const goldenKeys = data.golden_rules.length > 0 ? Object.keys(data.golden_rules[0]) : [];
  const idKey = goldenKeys.find((k) => /id|rule/i.test(k)) ?? goldenKeys[0];
  const statusKey = goldenKeys.find((k) => /status|pass/i.test(k));
  const cmFullUrl = `${API_BASE}${data.confusion_matrix_image_url}`;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Experimental Audit & Validation"
        subtitle="Ablation ladder (E0–E8), Golden Rules contract checks, Wilcoxon falsification tests, and the certified confusion matrix."
      />

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <Kpi label="Ablation stages" value={data.ablation_chart.length} />
        <Kpi label="Golden rules audited" value={data.golden_rules.length} />
        <Kpi label="Wilcoxon tests" value={data.wilcoxon_tests.length} />
        <Kpi label="Winner Model (L9)" value="XGBoost (0.6680 AUC)" />
      </div>

      <Card
        title="Ablation ladder (E0 → E8)"
        subtitle="Leak-free 9-fold StratifiedGroupKFold progression from Bayesian floor to permutation-pruned XGBoost."
        className="overflow-x-auto"
      >
        {ablationRows.length === 0 ? (
          <p className="text-sm text-slate-500">No ablation data available in the DuckDB table.</p>
        ) : (
          <table className="w-full min-w-[720px]">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800">
                {Object.keys(ablationRows[0]).map((k) => (
                  <th key={k} className="th">
                    {k.replace(/_/g, " ")}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
              {ablationRows.map((row, i) => (
                <tr key={i} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                  {Object.keys(ablationRows[0]).map((k) => (
                    <td
                      key={k}
                      className={`td ${k === "Experiment_ID" ? "font-mono font-bold text-indigo-600 dark:text-indigo-400" : ""}`}
                    >
                      {pick(row, [k])}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>

      {/* Full-width high-resolution Confusion Matrix */}
      <Card
        title="Certified Out-of-Fold Confusion Matrices (5-Band Ideology × Systemic Archetype)"
        subtitle="Click the image to toggle full-scale zoom or open in a dedicated browser tab for crisp inspection."
      >
        <div className="mb-3 flex flex-wrap items-center justify-end gap-3">
          <button
            type="button"
            onClick={() => setZoomed((z) => !z)}
            className="btn-ghost text-xs"
          >
            {zoomed ? "Fit to container" : "Expand full width"}
          </button>
          <a
            href={cmFullUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="btn-primary text-xs"
          >
            Open PNG in new tab ↗
          </a>
        </div>

        <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white p-2 dark:border-slate-800 dark:bg-slate-900">
          <img
            src={cmFullUrl}
            alt="Confusion matrices by systemic profile"
            onClick={() => setZoomed((z) => !z)}
            className={`mx-auto cursor-zoom-in rounded transition-all ${
              zoomed ? "min-w-[1200px] max-w-none" : "w-full max-w-6xl"
            }`}
          />
        </div>
      </Card>

      {/* Golden Rules & Wilcoxon Audits */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Golden rules audit" subtitle="GR-01 through GR-08 leak-free contract checks.">
          <ul className="space-y-2">
            {data.golden_rules.map((g, i) => {
              const id = idKey ? String(g[idKey]) : `GR-${i + 1}`;
              const pass = statusKey
                ? /pass|ok|true|yes/i.test(String(g[statusKey]))
                : true;
              const detail = goldenKeys
                .filter((k) => k !== idKey && k !== statusKey)
                .map((k) => `${k}: ${g[k]}`)
                .join("  ·  ");
              return (
                <li
                  key={i}
                  className="flex items-start justify-between gap-3 rounded-lg bg-slate-50 px-3 py-2 dark:bg-slate-800/50"
                >
                  <div>
                    <span className="font-mono text-xs font-semibold text-slate-900 dark:text-slate-100">
                      {id}
                    </span>
                    <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{detail}</p>
                  </div>
                  <PassBadge pass={pass} />
                </li>
              );
            })}
            {data.golden_rules.length === 0 && (
              <li className="text-sm text-slate-500">No golden rules returned by the server.</li>
            )}
          </ul>
        </Card>

        <Card
          title="Paired Wilcoxon signed-rank tests"
          subtitle="Non-parametric hypothesis verification across n = 9 country-grouped folds."
        >
          <ul className="space-y-2">
            {data.wilcoxon_tests.map((w, i) => {
              const wKeys = Object.keys(w);
              const label = wKeys[0] ? String(w[wKeys[0]]) : `Test #${i + 1}`;
              const summary = wKeys
                .slice(1)
                .map((k) => `${k}: ${w[k]}`)
                .join("  ·  ");
              return (
                <li
                  key={i}
                  className="rounded-lg bg-slate-50 px-3 py-2 dark:bg-slate-800/50"
                >
                  <span className="font-mono text-xs font-semibold text-slate-900 dark:text-slate-100">
                    {label}
                  </span>
                  <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{summary}</p>
                </li>
              );
            })}
            {data.wilcoxon_tests.length === 0 && (
              <li className="text-sm text-slate-500">No Wilcoxon audit records returned.</li>
            )}
          </ul>
        </Card>
      </div>
    </div>
  );
}