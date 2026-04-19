import { useState } from "react";
import Controls from "./components/Controls";
import AlertTable from "./components/AlertTable";
import ScenarioChart from "./components/ScenarioChart";
import NetworkMap from "./components/NetworkMap";
import { useForecast } from "./hooks/useForecast";
import type { Scenario } from "./types";

export default function App() {
  const [scenario, setScenario] = useState<Scenario>("baseline");
  const [horizonHours, setHorizonHours] = useState(24);
  const [chartCollapsed, setChartCollapsed] = useState(false);
  const [highlightBus, setHighlightBus] = useState<{
    busId: number;
    lat: number;
    lng: number;
  } | null>(null);

  const { forecast, alerts, loading, error } = useForecast(
    scenario,
    horizonHours
  );

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        height: "100vh",
        background: "#1a1a1a",
        color: "#e0e0e0",
        fontFamily:
          '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
      }}
    >
      {/* Header */}
      <header
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          padding: "12px 20px",
          background: "#111",
          borderBottom: "1px solid #333",
          flexShrink: 0,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
          <div
            style={{
              width: "32px",
              height: "32px",
              borderRadius: "8px",
              background: "linear-gradient(135deg, #1D9E75, #0a6847)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontWeight: 700,
              fontSize: "14px",
            }}
          >
            GS
          </div>
          <h1 style={{ margin: 0, fontSize: "20px", fontWeight: 700 }}>
            GridSense AZ
          </h1>
          <span style={{ fontSize: "12px", color: "#888" }}>
            Physics-Informed Load Forecasting
          </span>
        </div>
        <div
          style={{
            background: "#2a2a2a",
            padding: "4px 12px",
            borderRadius: "6px",
            fontSize: "12px",
            color: "#EF9F27",
            border: "1px solid #444",
          }}
        >
          APS Energy Hackathon
        </div>
      </header>

      {/* Error banner */}
      {error && (
        <div
          style={{
            background: "#E24B4A",
            color: "#fff",
            padding: "8px 20px",
            fontSize: "13px",
            flexShrink: 0,
          }}
        >
          API Error: {error}
        </div>
      )}

      {/* Loading indicator */}
      {loading && (
        <div
          style={{
            background: "#1D9E75",
            height: "3px",
            animation: "pulse 1.5s ease-in-out infinite",
            flexShrink: 0,
          }}
        />
      )}

      {/* Main content */}
      <div style={{ display: "flex", flex: 1, overflow: "hidden" }}>
        {/* Left panel */}
        <div
          style={{
            width: "40%",
            minWidth: "360px",
            display: "flex",
            flexDirection: "column",
            borderRight: "1px solid #333",
            overflowY: "auto",
          }}
        >
          <Controls
            scenario={scenario}
            onScenarioChange={setScenario}
            horizonHours={horizonHours}
            onHorizonChange={setHorizonHours}
            forecast={forecast}
            alerts={alerts}
          />
          <div
            style={{
              borderTop: "1px solid #333",
              flex: 1,
              overflowY: "auto",
            }}
          >
            <AlertTable
              alerts={alerts?.alerts ?? []}
              onHighlightBus={(busId, lat, lng) =>
                setHighlightBus({ busId, lat, lng })
              }
            />
          </div>
        </div>

        {/* Right panel - Map */}
        <div style={{ flex: 1 }}>
          <NetworkMap forecast={forecast} highlightBus={highlightBus} />
        </div>
      </div>

      {/* Bottom panel - Chart */}
      <ScenarioChart
        collapsed={chartCollapsed}
        onToggle={() => setChartCollapsed(!chartCollapsed)}
      />

      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.4; }
        }
        @media (max-width: 768px) {
          .main-content {
            flex-direction: column !important;
          }
        }
      `}</style>
    </div>
  );
}
