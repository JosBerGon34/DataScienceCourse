import { useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";
import { PageHeader, Card } from "../components/ui";
import { EcoGroupPizza } from "../components/EcoGroupPizza";
import {
  predictArchetype,
  Page5Predict,
  Answers,
} from "../api/endpoints";

interface ItemDef {
  name: string;
  label: string;
  description: string;
  min: number;
  max: number;
  minLabel: string;
  maxLabel: string;
  labels?: Record<number, string>;
}

const COMP_ITEMS: ItemDef[] = [
  {
    name: "stfgov",
    label: "Satisfaction with national government",
    description: "How satisfied are you with the way the national government is doing its job?",
    min: 0,
    max: 10,
    minLabel: "0 = Extremely dissatisfied",
    maxLabel: "10 = Extremely satisfied",
  },
  {
    name: "trstprt",
    label: "Trust in political parties",
    description: "How much do you personally trust political parties?",
    min: 0,
    max: 10,
    minLabel: "0 = No trust at all",
    maxLabel: "10 = Complete trust",
  },
  {
    name: "imdfetn",
    label: "Allow immigrants of different race/ethnicity",
    description: "Should your country allow people of a different race or ethnic group to come and live here?",
    min: 1,
    max: 4,
    minLabel: "1 = Allow many",
    maxLabel: "4 = Allow none",
  },
  {
    name: "impcntr",
    label: "Allow immigrants from poorer countries",
    description: "How about people from the poorer countries outside Europe?",
    min: 1,
    max: 4,
    minLabel: "1 = Allow many",
    maxLabel: "4 = Allow none",
  },
  {
    name: "imbgeco",
    label: "Immigration good/bad for economy",
    description: "Is it generally bad or good for your country's economy that people come to live here from other countries?",
    min: 0,
    max: 10,
    minLabel: "0 = Bad for economy",
    maxLabel: "10 = Good for economy",
  },
  {
    name: "imwbcnt",
    label: "Immigrants make country worse/better",
    description: "Is your country made a worse or a better place to live by people coming from other countries?",
    min: 0,
    max: 10,
    minLabel: "0 = Worse place",
    maxLabel: "10 = Better place",
  },
  {
    name: "gincdif",
    label: "Gov should reduce income differences",
    description: "The government should take measures to reduce differences in income levels.",
    min: 1,
    max: 5,
    minLabel: "1 = Agree strongly",
    maxLabel: "5 = Disagree strongly",
  },
  {
    name: "lrnobed",
    label: "Obedience & respect for authority",
    description: "Obedience and respect for authority are the most important virtues children should learn.",
    min: 1,
    max: 5,
    minLabel: "1 = Agree strongly",
    maxLabel: "5 = Disagree strongly",
  },
  {
    name: "hmsacld",
    label: "Gay & lesbian couples right to adopt",
    description: "Gay male and lesbian couples should have the same rights to adopt children as straight couples.",
    min: 1,
    max: 5,
    minLabel: "1 = Agree strongly",
    maxLabel: "5 = Disagree strongly",
  },
];

const TRIV_ITEMS: ItemDef[] = [
  {
    name: "crmvct",
    label: "Victim of burglary/assault (last 5 years)",
    description: "Have you or a household member been the victim of a burglary or assault in the last 5 years?",
    min: 1,
    max: 2,
    minLabel: "1 = Yes",
    maxLabel: "2 = No",
    labels: { 1: "Yes", 2: "No" },
  },
  {
    name: "aesfdrk",
    label: "Safety walking alone after dark",
    description: "How safe do you — or would you — feel walking alone in this area after dark?",
    min: 1,
    max: 4,
    minLabel: "1 = Very safe",
    maxLabel: "4 = Very unsafe",
  },
  {
    name: "health",
    label: "Subjective general health",
    description: "How is your health in general?",
    min: 1,
    max: 5,
    minLabel: "1 = Very good",
    maxLabel: "5 = Very bad",
  },
];

const ZSYS_ITEMS: ItemDef[] = [
  {
    name: "stfdem",
    label: "Satisfaction with democracy",
    description: "On the whole, how satisfied are you with the way democracy works in your country?",
    min: 0,
    max: 10,
    minLabel: "0 = Extremely dissatisfied",
    maxLabel: "10 = Extremely satisfied",
  },
  {
    name: "trstlgl",
    label: "Trust in the legal system",
    description: "How much do you personally trust the legal system?",
    min: 0,
    max: 10,
    minLabel: "0 = No trust at all",
    maxLabel: "10 = Complete trust",
  },
  {
    name: "psppsgva",
    label: "System lets people have a say",
    description: "How much does the political system allow people like you to have a say in what government does?",
    min: 1,
    max: 5,
    minLabel: "1 = Not at all",
    maxLabel: "5 = A great deal",
  },
  {
    name: "psppipla",
    label: "People can influence politics",
    description: "How much does the political system allow people like you to have an influence on politics?",
    min: 1,
    max: 5,
    minLabel: "1 = Not at all",
    maxLabel: "5 = A great deal",
  },
  {
    name: "vote",
    label: "Voted last national election",
    description: "Did you vote in the last national election?",
    min: 1,
    max: 3,
    minLabel: "1 = Yes",
    maxLabel: "3 = Not eligible",
    labels: { 1: "Yes", 2: "No", 3: "Not eligible" },
  },
  {
    name: "clsprty",
    label: "Feel closer to a party",
    description: "Is there a particular political party you feel closer to than all the other parties?",
    min: 1,
    max: 2,
    minLabel: "1 = Yes",
    maxLabel: "2 = No",
    labels: { 1: "Yes", 2: "No" },
  },
  {
    name: "polintr",
    label: "Interest in politics",
    description: "How interested would you say you are in politics?",
    min: 1,
    max: 4,
    minLabel: "1 = Very interested",
    maxLabel: "4 = Not at all interested",
  },
  {
    name: "bctprd",
    label: "Boycotted products (12m)",
    description: "During the last 12 months, have you boycotted certain products?",
    min: 1,
    max: 2,
    minLabel: "1 = Yes",
    maxLabel: "2 = No",
    labels: { 1: "Yes", 2: "No" },
  },
  {
    name: "ipfrule",
    label: "Important to follow rules",
    description: "Schwartz PVQ: People should do what they're told and follow rules at all times.",
    min: 1,
    max: 6,
    minLabel: "1 = Very much like me",
    maxLabel: "6 = Not like me at all",
  },
  {
    name: "ipcrtiv",
    label: "Important to think new ideas",
    description: "Schwartz PVQ: Thinking up new ideas and being creative is important to her/him.",
    min: 1,
    max: 6,
    minLabel: "1 = Very much like me",
    maxLabel: "6 = Not like me at all",
  },
  {
    name: "impdiff",
    label: "Important to try new things",
    description: "Schwartz PVQ: Likes surprises and is always looking for new things to do.",
    min: 1,
    max: 6,
    minLabel: "1 = Very much like me",
    maxLabel: "6 = Not like me at all",
  },
];

const BAND_COLORS = ["#ef4444", "#f97316", "#64748b", "#3b82f6", "#10b981"];

function defaultValue(item: ItemDef): number {
  return Math.round((item.min + item.max) / 2);
}

function defaultAnswers(items: ItemDef[]): Answers {
  const out: Answers = {};
  items.forEach((i) => (out[i.name] = defaultValue(i)));
  return out;
}

function ItemSlider({
  item,
  value,
  onChange,
  disabled,
}: {
  item: ItemDef;
  value: number | null;
  onChange: (v: number | null) => void;
  disabled?: boolean;
}) {
  const v = value ?? defaultValue(item);
  const label = item.labels?.[v] ?? String(v);
  return (
    <div
      className={`rounded-lg border p-3 ${
        disabled ? "opacity-50" : ""
      } border-slate-200 dark:border-slate-800`}
    >
      <div className="mb-1 flex items-start justify-between gap-2">
        <div>
          <span className="text-xs font-semibold text-slate-800 dark:text-slate-200">
            {item.label}
          </span>
          <span className="ml-1.5 font-mono text-[10px] text-slate-400">({item.name})</span>
        </div>
        <span className="shrink-0 font-mono text-xs font-bold text-indigo-600 dark:text-indigo-400">
          {value === null ? "SKIP" : label}
        </span>
      </div>

      <p className="mb-2 text-[11px] leading-snug text-slate-500 dark:text-slate-400">
        {item.description}
      </p>

      <input
        type="range"
        min={item.min}
        max={item.max}
        step={1}
        value={v}
        disabled={disabled}
        onChange={(e) => onChange(Number(e.target.value))}
      />

      <div className="mt-1 flex justify-between text-[10px] text-slate-400 dark:text-slate-500">
        <span>{item.minLabel}</span>
        <span>{item.maxLabel}</span>
      </div>
    </div>
  );
}

function SkipRow({
  skipped,
  onToggle,
}: {
  skipped: boolean;
  onToggle: () => void;
}) {
  return (
    <label className="flex cursor-pointer items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
      <input type="checkbox" checked={skipped} onChange={onToggle} className="accent-indigo-600" />
      Leave unanswered (live Hot-Deck imputation)
    </label>
  );
}

function Gauge({
  label,
  value,
  inverse = false,
}: {
  label: string;
  value: number;
  inverse?: boolean;
}) {
  const pct = Math.round((inverse ? 1 - value : value) * 100);
  const color = pct > 66 ? "#10b981" : pct > 33 ? "#f59e0b" : "#ef4444";
  return (
    <div>
      <div className="mb-1 flex justify-between text-xs">
        <span className="text-slate-500 dark:text-slate-400">{label}</span>
        <span className="font-mono font-semibold" style={{ color }}>
          {value.toFixed(2)}
        </span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
        <div
          className="h-full rounded-full transition-all"
          style={{ width: `${pct}%`, background: color }}
        />
      </div>
    </div>
  );
}

export default function Page5() {
  const [ecogroupfc, setEcogroupfc] = useState(1);
  const [comp, setComp] = useState<Answers>(() => defaultAnswers(COMP_ITEMS));
  const [triv, setTriv] = useState<Answers>(() => defaultAnswers(TRIV_ITEMS));
  const [zsys, setZsys] = useState<Answers>(() => defaultAnswers(ZSYS_ITEMS));
  const [zsysSkip, setZsysSkip] = useState<Set<string>>(new Set());

  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Page5Predict | null>(null);

  function setAns(
    setter: React.Dispatch<React.SetStateAction<Answers>>,
    name: string,
    v: number | null
  ) {
    if (v === null) {
      setZsysSkip((s) => new Set(s).add(name));
      return;
    }
    setZsysSkip((s) => {
      const n = new Set(s);
      n.delete(name);
      return n;
    });
    setter((prev) => ({ ...prev, [name]: v }));
  }

  function toggleSkip(name: string) {
    setZsysSkip((s) => {
      const n = new Set(s);
      if (n.has(name)) n.delete(name);
      else n.add(name);
      return n;
    });
  }

  async function submit() {
    setRunning(true);
    setError(null);
    const filteredZsys: Answers = {};
    for (const [k, v] of Object.entries(zsys)) {
      if (!zsysSkip.has(k)) filteredZsys[k] = v;
    }
    const answers: Answers = { ...comp, ...triv, ...filteredZsys };
    try {
      const res = await predictArchetype({ ecogroupfc, answers });
      setResult(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Prediction failed");
    } finally {
      setRunning(false);
    }
  }

  const refDist = result
    ? Object.entries(result.european_reference_frequencies.ideological_distribution_in_ess11_pct).map(
        ([band, pct]) => ({ band, pct })
      )
    : [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Ideology & Archetype Simulator"
        subtitle="Answer the survey items (or skip some) and see the predicted ideological band and systemic archetype, with live Hot-Deck imputation for skipped answers."
      />

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-6">
          <Card
            title="Economic context"
            subtitle="Pick the country cluster (ecogroupfc) on the radial selector. The legend lists the European countries in each tier, sourced live from the dataset."
          >
            <EcoGroupPizza value={ecogroupfc} onChange={setEcogroupfc} />
          </Card>

          <Card title="Attitudinal items (_comp)" subtitle="9 composite semantic predictors.">
            <div className="space-y-3">
              {COMP_ITEMS.map((item) => (
                <ItemSlider
                  key={item.name}
                  item={item}
                  value={comp[item.name]}
                  onChange={(v) =>
                    setComp((prev) => ({ ...prev, [item.name]: v ?? defaultValue(item) }))
                  }
                />
              ))}
            </div>
          </Card>
        </div>

        <div className="space-y-6">
          <Card title="Biographical anchors (_triv)" subtitle="3 triangulation anchors.">
            <div className="space-y-3">
              {TRIV_ITEMS.map((item) => (
                <ItemSlider
                  key={item.name}
                  item={item}
                  value={triv[item.name]}
                  onChange={(v) =>
                    setTriv((prev) => ({ ...prev, [item.name]: v ?? defaultValue(item) }))
                  }
                />
              ))}
            </div>
          </Card>

          <Card
            title="Systemic items (Z_sys)"
            subtitle="Skip any of these to watch the pipeline impute them live."
          >
            <div className="grid gap-3 sm:grid-cols-2">
              {ZSYS_ITEMS.map((item) => {
                const skipped = zsysSkip.has(item.name);
                return (
                  <div key={item.name}>
                    <ItemSlider
                      item={item}
                      value={skipped ? null : zsys[item.name]}
                      onChange={(v) => setAns(setZsys, item.name, v)}
                      disabled={skipped}
                    />
                    <div className="mt-1">
                      <SkipRow skipped={skipped} onToggle={() => toggleSkip(item.name)} />
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>
        </div>
      </div>

      <div className="flex gap-3">
        <button className="btn-primary flex-1 py-3 sm:max-w-md" onClick={submit} disabled={running}>
          {running ? "Predicting..." : "Predict band & archetype"}
        </button>
        <button
          className="btn-ghost"
          onClick={() => {
            setComp(defaultAnswers(COMP_ITEMS));
            setTriv(defaultAnswers(TRIV_ITEMS));
            setZsys(defaultAnswers(ZSYS_ITEMS));
            setZsysSkip(new Set());
            setResult(null);
            setError(null);
          }}
        >
          Reset
        </button>
      </div>
      {error && (
        <p className="rounded-lg bg-danger-DEFAULT/10 px-4 py-3 text-sm text-danger-DEFAULT">
          {error}
        </p>
      )}

      {!result && !running && (
        <Card>
          <p className="py-16 text-center text-sm text-slate-500 dark:text-slate-400">
            Fill the form and press Predict to see your ideological band and systemic archetype.
          </p>
        </Card>
      )}
      {running && (
        <Card>
          <p className="py-16 text-center text-sm text-slate-500">Running the production pipeline...</p>
        </Card>
      )}
      {result && !running && (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card title="Prediction">
            <div className="rounded-xl bg-indigo-600 p-5 text-white">
              <p className="text-xs font-semibold uppercase tracking-wide opacity-80">
                Predicted ideological band
              </p>
              <p className="mt-1 text-2xl font-bold">
                {result.prediction.lrscale_band_label}
              </p>
              <p className="mt-3 text-3xl font-extrabold">
                {result.prediction.expected_lrscale_0_10.toFixed(2)}
                <span className="ml-2 text-sm font-medium opacity-80">
                  estimated score on the 0–10 left-right scale (0 = Left, 10 = Right)
                </span>
              </p>
            </div>

            <div className="mt-5 h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={result.prediction.band_probabilities_pct}
                  layout="vertical"
                  margin={{ left: 90, right: 20 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#94a3b833" horizontal={false} />
                  <XAxis type="number" domain={[0, 100]} unit="%" tick={{ fontSize: 11, fill: "#64748b" }} />
                  <YAxis
                    type="category"
                    dataKey="label"
                    width={110}
                    tick={{ fontSize: 10, fill: "#64748b" }}
                  />
                  <Tooltip
                    formatter={(v: number | string) => [`${v}%`, "probability"]}
                    contentStyle={{
                      background: "#0f172a",
                      border: "1px solid #334155",
                      borderRadius: 8,
                      color: "#e2e8f0",
                    }}
                  />
                  <Bar dataKey="probability" radius={[0, 4, 4, 0]}>
                    {result.prediction.band_probabilities_pct.map((b, i) => (
                      <Cell key={i} fill={BAND_COLORS[b.band_id % 5]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          <Card
            title="Systemic archetype"
            subtitle={`Assigned profile #${result.systemic_archetype.profile_id}`}
          >
            <div className="mb-4 flex items-center gap-3">
              <span className="rounded-full bg-indigo-100 px-3 py-1 text-sm font-bold text-indigo-700 dark:bg-indigo-900/40 dark:text-indigo-300">
                {result.systemic_archetype.profile_name}
              </span>
            </div>
            <div className="space-y-3">
              <Gauge label="Fake-neutral refuge risk" value={result.systemic_archetype.fake_neutral_score} />
              <Gauge
                label="Ceiling social desirability"
                value={result.systemic_archetype.ceiling_desirability_score}
              />
              <p className="text-xs text-slate-500 dark:text-slate-400">
                sys_fake_neutral_weight:{" "}
                <span className="font-mono">
                  {result.systemic_archetype.sys_fake_neutral_weight}
                </span>
              </p>
            </div>
          </Card>

          <Card
            title="European reference frequencies"
            subtitle={`How ESS11 respondents in the "${result.european_reference_frequencies.archetype_name}" archetype distribute across the ideological spectrum.`}
          >
            {refDist.length === 0 ? (
              <p className="text-sm text-slate-500">No reference distribution available.</p>
            ) : (
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={refDist}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#94a3b833" />
                    <XAxis
                      dataKey="band"
                      tick={{ fontSize: 9, fill: "#64748b" }}
                      interval={0}
                      angle={-25}
                      textAnchor="end"
                      height={70}
                    />
                    <YAxis unit="%" tick={{ fontSize: 11, fill: "#64748b" }} />
                    <Tooltip
                      formatter={(v: number | string) => [`${v}%`, "share"]}
                      contentStyle={{
                        background: "#0f172a",
                        border: "1px solid #334155",
                        borderRadius: 8,
                        color: "#e2e8f0",
                      }}
                    />
                    <Bar dataKey="pct" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}