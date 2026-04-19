export interface ForecastResponse {
  bus_ids: number[];
  predicted_load_kw: number[];
  thermal_limits_kw: number[];
  stress_ratio: number[];
  breached: boolean[];
  lat: number[];
  lng: number[];
  bus_type: string[];
  scenario: string;
  horizon_hours: number;
  total_network_load_kw: number;
  num_breached_buses: number;
}

export interface Alert {
  rank: number;
  bus_id: number;
  bus_type: string;
  stress_pct: number;
  predicted_load_kw: number;
  thermal_limit_kw: number;
  action: "storage dispatch" | "demand response" | "load shift" | "monitor";
  severity: "critical" | "warning" | "caution" | "normal";
  lat: number;
  lng: number;
}

export interface AlertsResponse {
  scenario: string;
  alerts: Alert[];
  total_critical: number;
  total_warning: number;
  total_caution: number;
}

export type Scenario = "baseline" | "heat_dome" | "ev_surge_20" | "ev_surge_40";
