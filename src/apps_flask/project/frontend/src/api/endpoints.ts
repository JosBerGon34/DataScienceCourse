export interface Health {
  status: string;
  pipeline_loaded: boolean;
  timeseries_loaded: boolean;
  sarimax_loaded: boolean;
}

export interface SynthesisSection {
  id: string;
  title: string;
  markdown: string;
}

export interface ResourceLink {
  label: string;
  description: string;
  url: string;
}

export interface MethodHighlight {
  title: string;
  body: string;
}

export interface Page0Overview {
  sections: SynthesisSection[];
  resources: {
    repositories: ResourceLink[];
    official_ess_docs: ResourceLink[];
    methodological_highlights: MethodHighlight[];
  };
}

export interface Page1Audit {
  sections: SynthesisSection[];
  ablation_chart: Record<string, unknown>[];
  golden_rules: Record<string, unknown>[];
  wilcoxon_tests: Record<string, unknown>[];
  confusion_matrix_image_url: string;
}

export interface VariableCatalogItem {
  name: string;
  group: string;
  label: string;
  description?: string;
  min: number;
  max: number;
  min_label?: string;
  max_label?: string;
}

export interface Page2Catalog {
  variables: VariableCatalogItem[];
}

export interface UnivariateStats {
  variable: string;
  filters: { ecogroup: string; cntry: string };
  n_valid: number;
  stats: {
    weighted_mean?: number;
    weighted_std?: number;
    q25?: number;
    median?: number;
    q75?: number;
    iqr?: number;
    min?: number;
    max?: number;
  };
  histogram: { bin: string; weighted_pct: number; count: number }[];
}

export interface Page3Multivariate {
  band_by_systemic_profile_pct: Record<string, Record<string, number>>;
  by_ecogroup: {
    ecogroup: string;
    n_respondents: number;
    mean_lrscale: number;
    fake_neutral_avg: number;
    ceiling_desirability_avg: number;
  }[];
  by_country: {
    cntry: string;
    ecogroup: string;
    macro_region: string;
    n_respondents: number;
    mean_lrscale: number;
    midpoint5_pct: number;
    fake_neutral_avg: number;
  }[];
  spearman_correlation: {
    columns: string[];
    matrix: number[][];
  };
}

export interface Page4Timeseries {
  [key: string]: unknown;
}

export interface SarimaxResponse {
  cntry: string;
  target: string;
  years: (string | number)[];
  periods?: string[];
  forecast_mean: number[];
  ci_lower: number[];
  ci_upper: number[];
}

export interface BandProbability {
  band_id: number;
  label: string;
  probability: number;
}

export interface Page5Predict {
  prediction: {
    lrscale_band_id: number;
    lrscale_band_label: string;
    expected_lrscale_0_10: number;
    band_probabilities_pct: BandProbability[];
  };
  systemic_archetype: {
    profile_id: number;
    profile_name: string;
    sys_fake_neutral_weight: number;
    fake_neutral_score: number;
    ceiling_desirability_score: number;
  };
  european_reference_frequencies: {
    archetype_name: string;
    ideological_distribution_in_ess11_pct: Record<string, number>;
  };
}

export type Answers = Record<string, number>;

import { get, post } from "./client";

export function fetchHealth(): Promise<Health> {
  return get<Health>("/api/health");
}

export function fetchPage0Overview(): Promise<Page0Overview> {
  return get<Page0Overview>("/api/page0/overview");
}

export function fetchPage1Audit(): Promise<Page1Audit> {
  return get<Page1Audit>("/api/page1/audit");
}

export function fetchPage2Catalog(): Promise<Page2Catalog> {
  return get<Page2Catalog>("/api/page2/catalog");
}

export function fetchUnivariate(
  varName: string,
  ecogroup: string,
  cntry: string
): Promise<UnivariateStats> {
  return get<UnivariateStats>(
    `/api/page2/univariate?var=${encodeURIComponent(varName)}&ecogroup=${encodeURIComponent(
      ecogroup
    )}&cntry=${encodeURIComponent(cntry)}`
  );
}

export function fetchPage3Multivariate(): Promise<Page3Multivariate> {
  return get<Page3Multivariate>("/api/page3/multivariate");
}

export function fetchPage4Timeseries(): Promise<Page4Timeseries> {
  return get<Page4Timeseries>("/api/page4/timeseries");
}

export function simulateSarimax(payload: {
  cntry: string;
  target: string;
  shocks: Record<string, number>;
}): Promise<SarimaxResponse> {
  return post<SarimaxResponse>("/api/page4/sarimax-simulate", payload);
}

export function predictArchetype(payload: {
  ecogroupfc: number;
  answers: Answers;
}): Promise<Page5Predict> {
  return post<Page5Predict>("/api/page5/predict", payload);
}