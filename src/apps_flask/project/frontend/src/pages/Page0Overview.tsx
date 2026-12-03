import { useState } from "react";
import { useAsync } from "../api/useAsync";
import { fetchPage0Overview } from "../api/endpoints";
import { PageHeader, Card, Kpi } from "../components/ui";
import { AsyncBoundary } from "../components/AsyncBoundary";

function Markdownish({ text }: { text: string }) {
  const lines = text.split("\n");
  return (
    <div className="space-y-2 text-sm leading-relaxed text-slate-700 dark:text-slate-300">
      {lines.map((line, i) => {
        const trimmed = line.trim();
        if (!trimmed) return <div key={i} className="h-1" />;
        if (trimmed.startsWith("###")) {
          return (
            <h4 key={i} className="pt-2 text-sm font-bold text-slate-900 dark:text-slate-100">
              {trimmed.replace(/^#+\s*/, "")}
            </h4>
          );
        }
        if (trimmed.startsWith("##")) {
          return (
            <h3 key={i} className="pt-2 text-base font-bold text-slate-900 dark:text-slate-100">
              {trimmed.replace(/^#+\s*/, "")}
            </h3>
          );
        }
        if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
          return (
            <li key={i} className="ml-5 list-disc">
              {trimmed.slice(2)}
            </li>
          );
        }
        return <p key={i}>{trimmed}</p>;
      })}
    </div>
  );
}

export default function Page0Overview({
  onNavigate,
}: {
  onNavigate?: (tabId: string) => void;
}) {
  const overview = useAsync(() => fetchPage0Overview(), []);
  const [openSections, setOpenSections] = useState<Set<string>>(new Set());

  if (overview.status !== "ready") {
    return (
      <>
        <PageHeader
          title="ESS11 Ideological & Systemic Archetype Explorer"
          subtitle="Methodological architecture, European Social Survey Round 11 documentation, and empirical framing."
        />
        <AsyncBoundary state={overview} />
      </>
    );
  }

  const { sections, resources } = overview.data;

  return (
    <div className="space-y-6">
      <PageHeader
        title="ESS11 Ideological & Systemic Archetype Explorer"
        subtitle="Leak-free sociological machine learning across 30 European nations (42,627 respondents) combining a 5-class Systemic RBF-SVC with 5-band ideological inference."
      />

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <Kpi label="Valid ESS11 Respondents" value="42,627" />
        <Kpi label="European Countries" value="30 (9-Fold SGKF)" />
        <Kpi label="Disjoint Predictor Pool" value="23 (11 Z_sys + 12 X_core)" />
        <Kpi label="ESS Empirical ROC-AUC Ceiling" value="~0.72 OVR" />
      </div>

      {/* Methodological Pillars */}
      <div className="grid gap-4 md:grid-cols-3">
        {resources.methodological_highlights.map((item, idx) => (
          <Card key={idx} title={item.title}>
            <p className="text-xs leading-relaxed text-slate-600 dark:text-slate-300">
              {item.body}
            </p>
          </Card>
        ))}
      </div>

      {/* S6.0 Synthesis Document */}
      <Card
        title="Executive Synthesis (S6.0_SYNTHESIS.md)"
        subtitle="Click any section to expand the full methodological and empirical synthesis."
      >
        <div className="divide-y divide-slate-200 dark:divide-slate-800">
          {sections.map((s) => {
            const open = openSections.has(s.id);
            return (
              <div key={s.id}>
                <button
                  onClick={() => {
                    const next = new Set(openSections);
                    if (open) next.delete(s.id);
                    else next.add(s.id);
                    setOpenSections(next);
                  }}
                  className="flex w-full items-center justify-between py-3 text-left"
                >
                  <span className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                    {s.title}
                  </span>
                  <span className="text-xs font-medium text-indigo-600 dark:text-indigo-400">
                    {open ? "Hide" : "Expand"}
                  </span>
                </button>
                {open && (
                  <div className="pb-4">
                    <Markdownish text={s.markdown} />
                  </div>
                )}
              </div>
            );
          })}
          {sections.length === 0 && (
            <p className="py-3 text-sm text-slate-500">
              Synthesis markdown (S6.0_SYNTHESIS.md) could not be retrieved from local disk or Hugging Face.
            </p>
          )}
        </div>
      </Card>

      {/* Repositories & Official ESS11 Documentation */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card
          title="Code, Models & Hugging Face Artifacts"
          subtitle="Direct access to source code, serialized .joblib bundles, and raw survey mirrors."
        >
          <ul className="space-y-3">
            {resources.repositories.map((repo, i) => (
              <li
                key={i}
                className="rounded-lg border border-slate-200 p-3 transition-colors hover:border-indigo-400 dark:border-slate-800"
              >
                <a
                  href={repo.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-sm font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
                >
                  {repo.label} ↗
                </a>
                <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
                  {repo.description}
                </p>
              </li>
            ))}
          </ul>
        </Card>

        <Card
          title="Official ESS Round 11 Documentation & Protocols"
          subtitle="Primary methodological references for survey weighting (anweight), variable coding, and cross-national comparability."
        >
          <ul className="space-y-3">
            {resources.official_ess_docs.map((doc, i) => (
              <li
                key={i}
                className="rounded-lg border border-slate-200 p-3 transition-colors hover:border-indigo-400 dark:border-slate-800"
              >
                <a
                  href={doc.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-sm font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
                >
                  {doc.label} ↗
                </a>
                <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
                  {doc.description}
                </p>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      {onNavigate && (
        <div className="flex flex-wrap gap-3">
          <button className="btn-primary" onClick={() => onNavigate("audit")}>
            Explore Experimental Audit &amp; Ablation →
          </button>
          <button className="btn-ghost" onClick={() => onNavigate("predict")}>
            Launch Live Ideology Simulator →
          </button>
        </div>
      )}
    </div>
  );
}