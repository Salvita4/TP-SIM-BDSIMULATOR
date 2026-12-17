import type { Metrics } from "./types";

export type ExpandableMetric = "avgDelay" | "prob8";

export interface MetricColumn {
  key: keyof Metrics;
  label: string;
  auxiliary?: boolean;
  expandable?: ExpandableMetric;
}
