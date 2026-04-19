import { useEffect } from "react";
import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import type { ForecastResponse } from "../types";

interface NetworkMapProps {
  forecast: ForecastResponse | null;
  highlightBus: { busId: number; lat: number; lng: number } | null;
}

function getColor(stress: number): string {
  if (stress > 1.1) return "#E24B4A";
  if (stress > 0.9) return "#EF9F27";
  return "#1D9E75";
}

function getRadius(loadKw: number, maxLoad: number): number {
  const normalized = Math.min(loadKw / (maxLoad || 1), 1);
  return 6 + normalized * 10;
}

function getAction(stress: number): string {
  if (stress > 1.3) return "Storage dispatch";
  if (stress > 1.1) return "Demand response";
  if (stress > 0.9) return "Load shift";
  return "Monitor";
}

function MapPanner({ target }: { target: { lat: number; lng: number } | null }) {
  const map = useMap();
  useEffect(() => {
    if (target) {
      map.flyTo([target.lat, target.lng], 15, { duration: 0.8 });
    }
  }, [target, map]);
  return null;
}

export default function NetworkMap({ forecast, highlightBus }: NetworkMapProps) {
  const panTarget = highlightBus
    ? { lat: highlightBus.lat, lng: highlightBus.lng }
    : null;

  const maxLoad = forecast
    ? Math.max(...forecast.predicted_load_kw)
    : 1;

  return (
    <div style={{ width: "100%", height: "100%" }}>
      <MapContainer
        center={[33.4255, -111.94]}
        zoom={12}
        style={{ width: "100%", height: "100%" }}
        scrollWheelZoom={true}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <MapPanner target={panTarget} />
        {forecast &&
          forecast.bus_ids.map((busId, i) => {
            const lat = forecast.lat[i];
            const lng = forecast.lng[i];
            const stress = forecast.stress_ratio[i];
            const load = forecast.predicted_load_kw[i];
            const limit = forecast.thermal_limits_kw[i];
            const busType = forecast.bus_type[i];
            const color = getColor(stress);
            const radius = getRadius(load, maxLoad);
            const isHighlighted = highlightBus?.busId === busId;

            return (
              <CircleMarker
                key={busId}
                center={[lat, lng]}
                radius={radius}
                pathOptions={{
                  fillColor: color,
                  fillOpacity: isHighlighted ? 1.0 : 0.75,
                  color: isHighlighted ? "#fff" : color,
                  weight: isHighlighted ? 3 : 1,
                }}
              >
                <Popup>
                  <div style={{ fontSize: "13px", lineHeight: 1.6 }}>
                    <strong>Bus {busId}</strong>{" "}
                    <span
                      style={{
                        background: "#444",
                        padding: "1px 6px",
                        borderRadius: "4px",
                        fontSize: "11px",
                        color: "#ddd",
                      }}
                    >
                      {busType}
                    </span>
                    <br />
                    <strong>Load:</strong> {load.toFixed(0)} kW
                    <br />
                    <strong>Limit:</strong> {limit.toFixed(0)} kW
                    <br />
                    <strong>Stress:</strong>{" "}
                    <span style={{ color, fontWeight: 600 }}>
                      {(stress * 100).toFixed(1)}%
                    </span>
                    <br />
                    <strong>Action:</strong> {getAction(stress)}
                  </div>
                </Popup>
              </CircleMarker>
            );
          })}
      </MapContainer>
    </div>
  );
}
