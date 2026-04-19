import type { Alert } from "../types";

interface AlertTableProps {
  alerts: Alert[];
  onHighlightBus: (busId: number, lat: number, lng: number) => void;
}

const SEVERITY_COLORS: Record<string, string> = {
  critical: "rgba(226, 75, 74, 0.15)",
  warning: "rgba(239, 159, 39, 0.15)",
  caution: "rgba(255, 235, 59, 0.10)",
  normal: "transparent",
};

const BADGE_COLORS: Record<string, string> = {
  critical: "#E24B4A",
  warning: "#EF9F27",
  caution: "#C8B900",
  normal: "#1D9E75",
};

export default function AlertTable({ alerts, onHighlightBus }: AlertTableProps) {
  if (alerts.length === 0) {
    return (
      <div style={{ padding: "16px", color: "#888" }}>
        No alerts — all feeders operating normally.
      </div>
    );
  }

  return (
    <div style={{ padding: "0 16px 16px" }}>
      <h3 style={{ margin: "0 0 12px", color: "#e0e0e0" }}>
        Top At-Risk Feeders
      </h3>
      <div style={{ overflowX: "auto" }}>
        <table
          style={{
            width: "100%",
            borderCollapse: "collapse",
            fontSize: "12px",
            color: "#e0e0e0",
          }}
        >
          <thead>
            <tr style={{ borderBottom: "1px solid #444" }}>
              <th style={thStyle}>#</th>
              <th style={thStyle}>Bus</th>
              <th style={thStyle}>Type</th>
              <th style={thStyle}>Load (kW)</th>
              <th style={thStyle}>Limit (kW)</th>
              <th style={thStyle}>Stress %</th>
              <th style={thStyle}>Action</th>
              <th style={thStyle}></th>
            </tr>
          </thead>
          <tbody>
            {alerts.map((alert) => (
              <tr
                key={alert.bus_id}
                style={{
                  background: SEVERITY_COLORS[alert.severity],
                  borderBottom: "1px solid #333",
                }}
              >
                <td style={tdStyle}>{alert.rank}</td>
                <td style={tdStyle}>{alert.bus_id}</td>
                <td style={tdStyle}>{alert.bus_type}</td>
                <td style={tdStyle}>{alert.predicted_load_kw.toFixed(0)}</td>
                <td style={tdStyle}>{alert.thermal_limit_kw.toFixed(0)}</td>
                <td
                  style={{
                    ...tdStyle,
                    fontWeight: 600,
                    color:
                      alert.stress_pct > 130
                        ? "#E24B4A"
                        : alert.stress_pct > 110
                        ? "#EF9F27"
                        : "#e0e0e0",
                  }}
                >
                  {alert.stress_pct.toFixed(1)}%
                </td>
                <td style={tdStyle}>
                  <span
                    style={{
                      padding: "2px 8px",
                      borderRadius: "10px",
                      fontSize: "11px",
                      fontWeight: 600,
                      background: BADGE_COLORS[alert.severity],
                      color: "#fff",
                    }}
                  >
                    {alert.action}
                  </span>
                </td>
                <td style={tdStyle}>
                  <button
                    onClick={() =>
                      onHighlightBus(alert.bus_id, alert.lat, alert.lng)
                    }
                    style={{
                      padding: "3px 8px",
                      borderRadius: "4px",
                      border: "1px solid #555",
                      background: "#333",
                      color: "#aaa",
                      cursor: "pointer",
                      fontSize: "11px",
                    }}
                  >
                    Locate
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

const thStyle: React.CSSProperties = {
  textAlign: "left",
  padding: "6px 8px",
  fontWeight: 600,
  color: "#999",
  whiteSpace: "nowrap",
};

const tdStyle: React.CSSProperties = {
  padding: "6px 8px",
  whiteSpace: "nowrap",
};
