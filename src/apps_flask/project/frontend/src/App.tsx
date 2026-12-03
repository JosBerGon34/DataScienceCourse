import { useState } from "react";
import { TabBar, HealthDot } from "./components/Nav";
import Page0Overview from "./pages/Page0Overview";
import Page1Audit from "./pages/Page1Intro";
import Page2 from "./pages/Page2Univariate";
import Page3 from "./pages/Page3Multivariate";
import Page4 from "./pages/Page4Timeseries";
import Page5 from "./pages/Page5Simulator";
import "katex/dist/katex.min.css";
const TABS = [
  { id: "overview", label: "Introduction" },
  { id: "audit", label: "Audit" },
  { id: "univariate", label: "Univariate Profiling" },
  { id: "multivariate", label: "Multivariate EDA" },
  { id: "timeseries", label: "Time Series" },
  { id: "predict", label: "Simulator" },
];

export default function App() {
  const [tab, setTab] = useState("overview");

  return (
    <div className="min-h-screen">
      <TabBar tabs={TABS} active={tab} onSelect={setTab} right={<HealthDot />} />
      <main className="mx-auto max-w-7xl px-4 py-8">
        {tab === "overview" && <Page0Overview onNavigate={setTab} />}
        {tab === "audit" && <Page1Audit />}
        {tab === "univariate" && <Page2 />}
        {tab === "multivariate" && <Page3 />}
        {tab === "timeseries" && <Page4 />}
        {tab === "predict" && <Page5 />}
      </main>
      <footer className="py-8 text-center text-xs text-slate-400 dark:text-slate-600">
        ESS11 Ideological &amp; Systemic Archetype Explorer — Flask + React analytics dashboard
      </footer>
    </div>
  );
}