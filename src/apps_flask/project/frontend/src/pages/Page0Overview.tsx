import { useState } from "react";
import { useAsync } from "../api/useAsync";
import { fetchPage0Overview } from "../api/endpoints";
import { PageHeader, Card, Kpi } from "../components/ui";
import { AsyncBoundary } from "../components/AsyncBoundary";
import ReactMarkdown from "react-markdown";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";

function normalizeMathMarkdown(raw: string): string {
  // Normaliza dobles barras de escape en comandos LaTeX (p.ej. \\rightarrow -> \rightarrow)
  // y limpia líneas sueltas con nombres de archivos .md al final de párrafos
  return raw
    .replace(/\\\\([a-zA-Z]+)/g, "\\$1")
    .replace(/\n\s*[A-Za-z0-9_.-]+\.md\s*$/gm, "");
}

function MathMarkdown({
  text,
  inline = false,
  className = "",
}: {
  text: string;
  inline?: boolean;
  className?: string;
}) {
  const cleaned = normalizeMathMarkdown(text);

  if (inline) {
    return (
      <span className={`text-inherit [&_.katex]:text-current ${className}`}>
        <ReactMarkdown
          remarkPlugins={[remarkMath]}
          rehypePlugins={[rehypeKatex]}
          components={{
            p: ({ children }) => <span className="text-inherit">{children}</span>,
            strong: ({ children }) => <strong className="font-semibold text-white">{children}</strong>,
            code: ({ children }) => (
              <code className="rounded bg-slate-800/80 px-1 py-0.5 text-xs text-indigo-300">
                {children}
              </code>
            ),
          }}
        >
          {cleaned}
        </ReactMarkdown>
      </span>
    );
  }

  return (
    <div
      className={`space-y-2.5 text-sm leading-relaxed text-slate-200 [&_.katex]:text-slate-100 ${className}`}
    >
      <ReactMarkdown
        remarkPlugins={[remarkMath]}
        rehypePlugins={[rehypeKatex]}
        components={{
          p: ({ children }) => <p className="text-slate-200">{children}</p>,
          ul: ({ children }) => <ul className="ml-5 list-disc space-y-1.5 text-slate-200">{children}</ul>,
          ol: ({ children }) => <ol className="ml-5 list-decimal space-y-1.5 text-slate-200">{children}</ol>,
          li: ({ children }) => <li className="text-slate-200">{children}</li>,
          strong: ({ children }) => <strong className="font-semibold text-white">{children}</strong>,
          em: ({ children }) => <em className="italic text-slate-300">{children}</em>,
          code: ({ children }) => (
            <code className="rounded bg-slate-800/90 px-1.5 py-0.5 text-xs text-indigo-300">
              {children}
            </code>
          ),
          table: ({ children }) => (
            <div className="my-3 overflow-x-auto rounded-lg border border-slate-700/80">
              <table className="min-w-full divide-y divide-slate-700 text-left text-xs text-slate-200">
                {children}
              </table>
            </div>
          ),
          thead: ({ children }) => <thead className="bg-slate-800/90 text-slate-100">{children}</thead>,
          th: ({ children }) => <th className="px-3 py-2 font-semibold text-white">{children}</th>,
          td: ({ children }) => <td className="border-t border-slate-800 px-3 py-2 text-slate-200">{children}</td>,
        }}
      >
        {cleaned}
      </ReactMarkdown>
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
            <MathMarkdown
              text={item.body}
              className="text-xs leading-relaxed text-slate-600 dark:text-slate-300"
            />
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
                  <MathMarkdown
                    inline
                    text={s.title}
                    className="text-sm font-semibold text-slate-900 dark:text-slate-100"
                  />
                  <span className="ml-4 shrink-0 text-xs font-medium text-indigo-600 dark:text-indigo-400">
                    {open ? "Hide" : "Expand"}
                  </span>
                </button>
                {open && (
                  <div className="pb-4">
                    <MathMarkdown text={s.markdown} />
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