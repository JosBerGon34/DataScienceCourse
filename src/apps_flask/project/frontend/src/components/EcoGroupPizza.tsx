import { useMemo } from "react";
import { useAsync } from "../api/useAsync";
import { fetchPage3Multivariate } from "../api/endpoints";

export const ECO_COLORS: Record<string, string> = {
  Poor: "#f59e0b",
  Mid: "#6366f1",
  Rich: "#10b981",
};

const TIERS = [
  { value: 0, name: "Poor", color: ECO_COLORS.Poor },
  { value: 1, name: "Mid", color: ECO_COLORS.Mid },
  { value: 2, name: "Rich", color: ECO_COLORS.Rich },
];

function arcSlice(
  cx: number,
  cy: number,
  r: number,
  ir: number,
  a1: number,
  a2: number
): string {
  const x1 = cx + ir * Math.cos(a1);
  const y1 = cy + ir * Math.sin(a1);
  const x2 = cx + r * Math.cos(a1);
  const y2 = cy + r * Math.sin(a1);
  const x3 = cx + r * Math.cos(a2);
  const y3 = cy + r * Math.sin(a2);
  const x4 = cx + ir * Math.cos(a2);
  const y4 = cy + ir * Math.sin(a2);
  return `M${x1} ${y1}L${x2} ${y2}A${r} ${r} 0 0 1 ${x3} ${y3}L${x4} ${y4}A${ir} ${ir} 0 0 0 ${x1} ${y1}Z`;
}

export function EcoGroupPizza({
  value,
  onChange,
}: {
  value: number;
  onChange: (v: number) => void;
}) {
  const eda = useAsync(() => fetchPage3Multivariate(), []);

  const byTier = useMemo(() => {
    const map: Record<number, { code: string; macro: string }[]> = { 0: [], 1: [], 2: [] };
    if (eda.status === "ready") {
      eda.data.by_country.forEach((c) => {
        const tier = c.ecogroup === "Poor" ? 0 : c.ecogroup === "Mid" ? 1 : c.ecogroup === "Rich" ? 2 : null;
        if (tier !== null) map[tier].push({ code: c.cntry, macro: c.macro_region });
      });
      (Object.keys(map) as unknown as number[]).forEach((t) =>
        map[t].sort((a, b) => a.code.localeCompare(b.code))
      );
    }
    return map;
  }, [eda]);

  const selected = TIERS.find((t) => t.value === value) ?? TIERS[1];

  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 300 300" className="h-[240px] w-[240px]">
        {TIERS.map((t, i) => {
          const n = TIERS.length;
          const a1 = (i * 2 * Math.PI) / n - Math.PI / 2 + 0.02;
          const a2 = ((i + 1) * 2 * Math.PI) / n - Math.PI / 2 - 0.02;
          const isSel = t.value === value;
          const mid = (a1 + a2) / 2;
          const lr = (130 + 45) / 2 + 8;
          return (
            <g key={t.value} className="cursor-pointer"
              onClick={() => onChange(t.value)}>
              <title>{`${t.name} tier (ecogroupfc=${t.value})`}</title>
              <path
                d={arcSlice(150, 150, 130, 45, a1, a2)}
                fill={t.color}
                stroke={isSel ? "#fff" : "#0f1117"}
                strokeWidth={isSel ? 4 : 1.5}
                opacity={isSel ? 1 : 0.65}
                className="transition-opacity hover:opacity-100"
              />
              <text
                x={150 + lr * Math.cos(mid)}
                y={150 + lr * Math.sin(mid)}
                textAnchor="middle"
                dominantBaseline="middle"
                fill="#fff"
                fontSize="18"
                fontWeight="700"
                pointerEvents="none"
              >
                {t.name}
              </text>
            </g>
          );
        })}
        <text
          x="150"
          y="150"
          textAnchor="middle"
          dominantBaseline="middle"
          fill="#94a3b8"
          fontSize="13"
          fontWeight="600"
          pointerEvents="none"
        >
          ecogroupfc
        </text>
      </svg>

      <p className="mt-1 text-sm font-semibold text-indigo-600 dark:text-indigo-400">
        Selected: {selected.name} (ecogroupfc={selected.value})
      </p>

      <div className="mt-3 w-full space-y-2">
        {eda.status === "loading" && (
          <p className="text-center text-xs text-slate-500">Loading country clusters...</p>
        )}
        {eda.status === "error" && (
          <p className="text-center text-xs text-danger-DEFAULT">
            Country clusters unavailable (API offline).
          </p>
        )}
        {eda.status === "ready" &&
          TIERS.map((t) => (
            <button
              key={t.value}
              onClick={() => onChange(t.value)}
              className={`block w-full rounded-lg border px-3 py-2 text-left transition-colors ${
                t.value === value
                  ? "border-indigo-400 bg-indigo-50 dark:bg-indigo-900/30"
                  : "border-slate-200 hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/50"
              }`}
            >
              <span className="flex items-center gap-2 text-xs font-semibold text-slate-900 dark:text-slate-100">
                <span
                  className="inline-block h-2.5 w-2.5 rounded-full"
                  style={{ background: t.color }}
                />
                {t.name} — {byTier[t.value].length} countries
              </span>
              <span className="mt-1 block font-mono text-[11px] leading-relaxed text-slate-500 dark:text-slate-400">
                {byTier[t.value].map((c) => c.code).join(" · ") || "—"}
              </span>
            </button>
          ))}
      </div>
    </div>
  );
}
