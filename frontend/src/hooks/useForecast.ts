import { useState, useEffect, useRef, useCallback } from "react";
import axios from "axios";
import type { ForecastResponse, AlertsResponse, Scenario } from "../types";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

interface UseForecastResult {
  forecast: ForecastResponse | null;
  alerts: AlertsResponse | null;
  loading: boolean;
  error: string | null;
}

export function useForecast(
  scenario: Scenario,
  horizonHours: number
): UseForecastResult {
  const [forecast, setForecast] = useState<ForecastResponse | null>(null);
  const [alerts, setAlerts] = useState<AlertsResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const fetchData = useCallback(
    async (s: Scenario, h: number) => {
      setLoading(true);
      setError(null);
      try {
        const [forecastRes, alertsRes] = await Promise.all([
          axios.post<ForecastResponse>(`${API_URL}/forecast/`, {
            scenario: s,
            horizon_hours: h,
          }),
          axios.get<AlertsResponse>(`${API_URL}/alerts/`, {
            params: { scenario: s, horizon_hours: h },
          }),
        ]);
        setForecast(forecastRes.data);
        setAlerts(alertsRes.data);
      } catch (err) {
        if (axios.isAxiosError(err)) {
          setError(
            err.response?.data?.detail ||
              err.message ||
              "Failed to fetch data"
          );
        } else {
          setError("Failed to fetch data");
        }
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    if (debounceRef.current) {
      clearTimeout(debounceRef.current);
    }
    debounceRef.current = setTimeout(() => {
      fetchData(scenario, horizonHours);
    }, 300);

    return () => {
      if (debounceRef.current) {
        clearTimeout(debounceRef.current);
      }
    };
  }, [scenario, horizonHours, fetchData]);

  return { forecast, alerts, loading, error };
}
