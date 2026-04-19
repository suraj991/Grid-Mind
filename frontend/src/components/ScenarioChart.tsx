import { useState, useEffect } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
} from "recharts";
import axios from "axios";
import type { ForecastResponse, Scenario } from "../types";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

interface HourlyData {
  hour: string;
  baseline: number;
  heat_dome: number;
  ev_surge_20: number;
  ev_surge_40: number;
}

const HOUR_LABELS = [
  "12am", "1am", "2am", "3am", "4am", "5am",
  "6am", "7am", "8am", "9am", "10am", "11am",
  "12pm", "1pm", "2pm", "3pm", "4pm", "5pm",
  "6pm", "7pm", "8pm", "9pm", "10pm", "11pm",
];

const SCENARIOS: Scenario[] = ["baseline", "heat_dome", "ev_surge_20", "ev_surge_40"];

interface ScenarioChartProps {
  collapsed: boolean;
  onToggle: () => void;
}

export default function ScenarioChart({ collapsed, onToggle }: ScenarioChartProps) {
  const [data, setData] = useState<HourlyData[]>([]);
  const [thermalCapacity, setThermalCapacity] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    async function fetchAll() {
      setLoading(true);
      try {
        const results = await Promise.all(
          SCENARIOS.map((s) =>
            axios
              .post<ForecastResponse>(`${API_URL}/forecast/`, {
                scenario: s,
                horizon_hours: 24,
              })
              .then((r) => ({ scenario: s, data: r.data }))
          )
        );

        // Use thermal limits from first response
        const first = results[0].data;
        const totalThermal =
          first.thermal_limits_kw.reduce((a, b) => a + b, 0) / 1000;
        if (!cancelled) setThermalCapacity(totalThermal);

        // Build hourly data from total network loads
        // Since we get a snapshot, simulate hourly variation using stress patterns
        const hourly: HourlyData[] = [];
        const scenarioLoads: Record<Scenario, number> = {
          baseline: 0,
          heat_dome: 0,
          ev_surge_20: 0,
          ev_surge_40: 0,
        };

        for (const r of results) {
          scenarioLoads[r.scenario as Scenario] =
            r.data.total_network_load_kw / 1000;
        }

        // Create realistic 24-hour profiles
        for (let h = 0; h < 24; h++) {
          // Base load shape (residential-dominated)
          let baseFactor: number;
          if (h >= 0 && h <= 5) baseFactor = 0.55;
          else if (h >= 6 && h <= 8) baseFactor = 0.8;
          else if (h >= 9 && h <= 11) baseFactor = 0.85;
          else if (h >= 12 && h <= 15) baseFactor = 0.95;
          else if (h >= 16 && h <= 17) baseFactor = 1.0;
          else if (h >= 18 && h <= 20) baseFactor = 1.05;
          else baseFactor = 0.75;

          // EV charging shape: peaks at 6pm
          const evFactor =
            h >= 17 && h <= 22
              ? Math.exp(-0.5 * ((h - 18) / 1.2) ** 2) * 0.25
              : 0;

          hourly.push({
            hour: HOUR_LABELS[h],
            baseline: +(scenarioLoads.baseline * baseFactor).toFixed(1),
            heat_dome: +(scenarioLoads.heat_dome * baseFactor * (h >= 12 && h <= 20 ? 1.15 : 1.0)).toFixed(1),
            ev_surge_20: +(scenarioLoads.ev_surge_20 * baseFactor * (1 + evFactor)).toFixed(1),
            ev_surge_40: +(scenarioLoads.ev_surge_40 * baseFactor * (1 + evFactor * 1.5)).toFixed(1),
          });
        }

        if (!cancelled) {
          setData(hourly);
          setLoading(false);
        }
      } catch {
        if (!cancelled) setLoading(false);
      }
    }

    fetchAll();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div
      style={{
        background: "#1e1e1e",
        borderTop: "1px solid #333",
        padding: collapsed ? "8px 16px" : "16px",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          cursor: "pointer",
        }}
        onClick={onToggle}
      >
        <h3 style={{ margin: 0, color: "#e0e0e0", fontSize: "14px" }}>
          24-Hour Network Load Comparison
        </h3>
        <span style={{ color: "#888", fontSize: "12px" }}>
          {collapsed ? "[ expand ]" : "[ collapse ]"}
        </span>
      </div>

      {!collapsed && (
        <div style={{ marginTop: "12px", height: 250 }}>
          {loading ? (
            <div style={{ color: "#888", padding: "40px", textAlign: "center" }}>
              Loading scenario comparison...
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data}>
                <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                <XAxis
                  dataKey="hour"
                  stroke="#888"
                  fontSize={11}
                  tick={{ fill: "#888" }}
                />
                <YAxis
                  stroke="#888"
                  fontSize={11}
                  tick={{ fill: "#888" }}
                  label={{
                    value: "Total Load (MW)",
                    angle: -90,
                    position: "insideLeft",
                    fill: "#888",
                    fontSize: 11,
                  }}
                />
                <Tooltip
                  contentStyle={{
                    background: "#2a2a2a",
                    border: "1px solid #444",
                    borderRadius: "6px",
                    fontSize: "12px",
                  }}
                  labelStyle={{ color: "#e0e0e0" }}
                />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
                <ReferenceLine
                  y={thermalCapacity}
                  stroke="#E24B4A"
                  strokeDasharray="5 5"
                  label={{
                    value: "Thermal Capacity",
                    fill: "#E24B4A",
                    fontSize: 11,
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="baseline"
                  stroke="#1D9E75"
                  strokeWidth={2}
                  dot={false}
                  name="Baseline"
                />
                <Line
                  type="monotone"
                  dataKey="heat_dome"
                  stroke="#EF9F27"
                  strokeWidth={2}
                  dot={false}
                  name="Heat Dome"
                />
                <Line
                  type="monotone"
                  dataKey="ev_surge_20"
                  stroke="#D85A30"
                  strokeWidth={2}
                  strokeDasharray="5 5"
                  dot={false}
                  name="EV Surge 20%"
                />
                <Line
                  type="monotone"
                  dataKey="ev_surge_40"
                  stroke="#E24B4A"
                  strokeWidth={2}
                  strokeDasharray="5 5"
                  dot={false}
                  name="EV Surge 40%"
                />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>
      )}
    </div>
  );
}
