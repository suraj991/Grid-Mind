import type { ForecastResponse, AlertsResponse, Scenario } from "../types";

interface ControlsProps {
  scenario: Scenario;
  onScenarioChange: (s: Scenario) => void;
  horizonHours: number;
  onHorizonChange: (h: number) => void;
  forecast: ForecastResponse | null;
  alerts: AlertsResponse | null;
}

const SCENARIO_OPTIONS: { value: Scenario; label: string }[] = [
  { value: "baseline", label: "Baseline" },
  { value: "heat_dome", label: "Heat Dome July 2023" },
  { value: "ev_surge_20", label: "EV Surge 20%" },
  { value: "ev_surge_40", label: "EV Surge 40%" },
];

export default function Controls({
  scenario,
  onScenarioChange,
  horizonHours,
  onHorizonChange,
  forecast,
  alerts,
}: ControlsProps) {
  const totalLoadMW = forecast
    ? (forecast.total_network_load_kw / 1000).toFixed(1)
    : "—";
  const breachedCount = forecast ? forecast.num_breached_buses : 0;

  let peakBus = "—";
  if (forecast) {
    const maxIdx = forecast.stress_ratio.indexOf(
      Math.max(...forecast.stress_ratio)
    );
    peakBus = `Bus ${maxIdx} at ${(forecast.stress_ratio[maxIdx] * 100).toFixed(0)}%`;
  }

  const totalCritical = alerts?.total_critical ?? 0;
  const totalWarning = alerts?.total_warning ?? 0;

  return (
    <div style={{ padding: "16px" }}>
      <h3 style={{ margin: "0 0 12px", color: "#e0e0e0" }}>Scenario</h3>
      <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
        {SCENARIO_OPTIONS.map((opt) => (
          <button
            key={opt.value}
            onClick={() => onScenarioChange(opt.value)}
            style={{
              padding: "8px 14px",
              borderRadius: "6px",
              border: scenario === opt.value ? "2px solid #1D9E75" : "1px solid #444",
              background: scenario === opt.value ? "#1D9E75" : "#2a2a2a",
              color: "#fff",
              cursor: "pointer",
              fontSize: "13px",
              fontWeight: scenario === opt.value ? 600 : 400,
            }}
          >
            {opt.label}
          </button>
        ))}
      </div>

      <h3 style={{ margin: "20px 0 8px", color: "#e0e0e0" }}>
        Forecast Horizon: {horizonHours}h
      </h3>
      <input
        type="range"
        min={1}
        max={72}
        value={horizonHours}
        onChange={(e) => onHorizonChange(Number(e.target.value))}
        style={{ width: "100%" }}
      />

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: "10px",
          marginTop: "20px",
        }}
      >
        <StatCard label="Total Network Load" value={`${totalLoadMW} MW`} />
        <StatCard label="Breached Feeders" value={`${breachedCount} / 123`} color={breachedCount > 0 ? "#E24B4A" : "#1D9E75"} />
        <StatCard label="Peak Stress Bus" value={peakBus} />
        <StatCard
          label="Actions Required"
          value={`${totalCritical} critical, ${totalWarning} warnings`}
          color={totalCritical > 0 ? "#E24B4A" : "#EF9F27"}
        />
      </div>
    </div>
  );
}

function StatCard({
  label,
  value,
  color,
}: {
  label: string;
  value: string;
  color?: string;
}) {
  return (
    <div
      style={{
        background: "#2a2a2a",
        borderRadius: "8px",
        padding: "12px",
        border: "1px solid #333",
      }}
    >
      <div style={{ fontSize: "11px", color: "#888", marginBottom: "4px" }}>
        {label}
      </div>
      <div style={{ fontSize: "16px", fontWeight: 600, color: color || "#e0e0e0" }}>
        {value}
      </div>
    </div>
  );
}
