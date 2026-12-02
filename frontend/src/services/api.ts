const API_BASE_URL =
  import.meta.env.VITE_API_URL || "http://localhost:8000";

export interface Metrics {
  count: number;
  mae_mw: number | null;
  rmse_mw: number | null;
  bias_mw: number | null;
  mean_actual_mw: number | null;
  mean_forecast_mw: number | null;
}

export interface Metadata {
  period: string;
  timezone: string;
  decision_cutoff: string;
  decision_rule: string;
  actual_resolution: string;
  forecast_resolution: string;
  actual_records: number;
  forecast_records: number;
  hourly_actual_intervals: number;
  selected_forecast_intervals: number;
  matched_intervals: number;
  unmatched_intervals: number;
}

export interface ForecastRecord {
  start_time: string;
  publish_time: string;
  actual_mw: number;
  forecast_mw: number;
  error_mw: number;
  lead_hours: number;
}

export interface DailyRecord extends Metrics {
  date: string;
}

export interface OverviewResponse {
  metadata: Metadata;
  accuracy: Metrics;
}

async function request<T>(endpoint: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${endpoint}`);

  if (!response.ok) {
    throw new Error(
      `API request failed: ${response.status} ${response.statusText}`
    );
  }

  return response.json() as Promise<T>;
}

export const api = {
  getOverview: () =>
    request<OverviewResponse>("/api/overview"),

  getForecast: (date?: string) => {
    const query = date
      ? `?delivery_date=${encodeURIComponent(date)}`
      : "";

    return request<{
      count: number;
      data: ForecastRecord[];
    }>(`/api/forecast${query}`);
  },

  getLeadTimeAccuracy: () =>
    request<{ data: Record<string, Metrics> }>(
      "/api/accuracy/lead-time"
    ),

  getDailyAccuracy: () =>
    request<{ data: DailyRecord[] }>(
      "/api/accuracy/daily"
    ),
};
