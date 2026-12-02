import { useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  Cloud,
  Download,
  RefreshCw,
  Wind,
} from "lucide-react";

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  api,
  type DailyRecord,
  type ForecastRecord,
  type Metrics,
  type Metadata,
} from "./services/api";

import "./App.css";

const formatNumber = (value: number | null | undefined) =>
  value == null
    ? "—"
    : new Intl.NumberFormat("en-GB", {
        maximumFractionDigits: 0,
      }).format(value);

const formatDecimal = (value: number | null | undefined) =>
  value == null ? "—" : value.toLocaleString("en-GB", {
    maximumFractionDigits: 1,
  });

function formatTime(value: string) {
  return new Date(value).toLocaleTimeString("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "Europe/London",
  });
}

function formatDate(value: string) {
  return new Date(value).toLocaleDateString("en-GB", {
    day: "2-digit",
    month: "short",
    timeZone: "Europe/London",
  });
}

function MetricCard({
  label,
  value,
  unit,
  description,
}: {
  label: string;
  value: string;
  unit: string;
  description: string;
}) {
  return (
    <div className="metric-card">
      <div className="metric-top">
        <span>{label}</span>
      </div>
      <div className="metric-value">
        {value}
        <span>{unit}</span>
      </div>
      <div className="metric-description">{description}</div>
    </div>
  );
}

function App() {
  const [metadata, setMetadata] = useState<Metadata | null>(null);
  const [accuracy, setAccuracy] = useState<Metrics | null>(null);
  const [forecast, setForecast] = useState<ForecastRecord[]>([]);
  const [leadTime, setLeadTime] = useState<Record<string, Metrics>>({});
  const [daily, setDaily] = useState<DailyRecord[]>([]);
  const [selectedDate, setSelectedDate] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadDashboard() {
    try {
      setLoading(true);
      setError("");

      const [overview, forecastResponse, leadResponse, dailyResponse] =
        await Promise.all([
          api.getOverview(),
          api.getForecast(),
          api.getLeadTimeAccuracy(),
          api.getDailyAccuracy(),
        ]);

      setMetadata(overview.metadata);
      setAccuracy(overview.accuracy);
      setForecast(forecastResponse.data);
      setLeadTime(leadResponse.data);
      setDaily(dailyResponse.data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load dashboard"
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  const visibleForecast = useMemo(() => {
    if (selectedDate === "all") return forecast;

    return forecast.filter((record) =>
      record.start_time.startsWith(selectedDate)
    );
  }, [forecast, selectedDate]);

  const chartData = useMemo(
    () =>
      visibleForecast.map((record) => ({
        ...record,
        time: selectedDate === "all" ? formatDate(record.start_time) : formatTime(record.start_time),
      })),
    [visibleForecast]
  );

  const dailyChart = useMemo(
    () =>
      daily.map((record) => ({
        ...record,
        day: record.date.slice(8, 10),
      })),
    [daily]
  );

  const leadChart = Object.entries(leadTime).map(([name, metrics]) => ({
    name,
    mae: metrics.mae_mw,
    rmse: metrics.rmse_mw,
  }));

  const averageWind = accuracy?.mean_actual_mw ?? 0;
  const forecastWind = accuracy?.mean_forecast_mw ?? 0;
  const bias = accuracy?.bias_mw ?? 0;

  const biasPercent =
    averageWind > 0 ? (bias / averageWind) * 100 : 0;

  function exportForecast() {
    const headers = [
      "start_time",
      "publish_time",
      "actual_mw",
      "forecast_mw",
      "error_mw",
      "lead_hours",
    ];

    const rows = visibleForecast.map((record) =>
      headers.map((header) =>
        JSON.stringify(record[header as keyof ForecastRecord] ?? "")
      ).join(",")
    );

    const csv = [headers.join(","), ...rows].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = "windsight-forecast-analysis.csv";
    link.click();

    URL.revokeObjectURL(url);
  }

  if (loading) {
    return (
      <div className="loading-screen">
        <div className="loading-logo">
          <Wind size={28} />
        </div>
        <h2>WindSight</h2>
        <p>Loading energy market intelligence...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="error-screen">
        <AlertCircle size={36} />
        <h2>Unable to load WindSight</h2>
        <p>{error}</p>
        <button className="primary-button" onClick={loadDashboard}>
          <RefreshCw size={16} /> Retry connection
        </button>
        <span>Ensure the FastAPI backend is running on port 8000.</span>
      </div>
    );
  }

  return (
    <div className="app-shell">

      <main className="main-content">

        <section className="page-content" id="overview">
          <div className="page-heading">
            <div>
              <h2>See how wind forecasts compare with actual generation.</h2>
              <p>
                WindSight analyses UK wind generation forecasts against Elexon actuals, showing forecast error and how accuracy changes with lead time.
              </p>
            </div>

            <button className="primary-button" onClick={exportForecast}>
              <Download size={16} />
              Export data
            </button>
          </div>

          <div className="context-strip">
            <div>
              <span className="context-label">DELIVERY PERIOD</span>
              <strong>01 — 31 January 2026</strong>
            </div>
            <div>
              <span className="context-label">DECISION CUTOFF</span>
              <strong>{metadata?.decision_cutoff} UK time</strong>
            </div>
            <div>
              <span className="context-label">DATA COVERAGE</span>
              <strong>
                <span className="status-dot" />
                {metadata?.matched_intervals} / 744 hourly intervals
              </strong>
            </div>
            <div>
              <span className="context-label">FORECAST SOURCE</span>
              <strong>Elexon WINDFOR</strong>
            </div>
          </div>

          <div className="section-heading">
            <div>
              <h3>Performance snapshot</h3>
              <p>January 2026 · National wind generation</p>
            </div>
          </div>

          <div className="metrics-grid">
            <MetricCard
              label="Actual wind generation"
              value={formatNumber(averageWind)}
              unit="MW"
              description="Average hourly actual output"
            />
            <MetricCard
              label="Forecast wind generation"
              value={formatNumber(forecastWind)}
              unit="MW"
              description="Average selected day-ahead forecast"
            />
            <MetricCard
              label="Mean absolute error"
              value={formatNumber(accuracy?.mae_mw)}
              unit="MW"
              description="Average absolute forecast error"
            />
            <MetricCard
              label="Forecast bias"
              value={bias >= 0 ? "+" + formatNumber(bias) : formatNumber(bias)}
              unit="MW"
              description={`${Math.abs(biasPercent).toFixed(1)}% of average actual generation`}
            />
          </div>

          <section className="panel generation-panel" id="generation">
            <div className="panel-header">
              <div>
                <h3>Generation: forecast vs actual</h3>
                <p>
                  Hourly average generation · MW · Europe/London
                </p>
              </div>

              <div className="chart-controls">
                <select
                  value={selectedDate}
                  onChange={(event) => setSelectedDate(event.target.value)}
                  aria-label="Filter by delivery date"
                >
                  <option value="all">All January</option>
                  {daily.map((record) => (
                    <option key={record.date} value={record.date}>
                      {formatDate(record.date)}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="chart-legend">
              <span><i className="legend-dot actual" /> Actual generation</span>
              <span><i className="legend-dot forecast" /> Day-ahead forecast</span>
            </div>

            <div className="main-chart">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart
                  data={chartData}
                  margin={{ top: 10, right: 12, left: 4, bottom: 0 }}
                >
                  <CartesianGrid stroke="#253243" strokeDasharray="3 5" vertical={false} />
                  <XAxis
                    dataKey="time"
                    stroke="#78889a"
                    tick={{ fontSize: 10 }}
                    tickLine={false}
                    axisLine={false}
                    interval={selectedDate === "all" ? 47 : 3}
                  />
                  <YAxis
                    stroke="#78889a"
                    tick={{ fontSize: 10 }}
                    tickLine={false}
                    axisLine={false}
                    tickFormatter={(value) => `${(value / 1000).toFixed(0)}k`}
                    width={42}
                  />
                  <Tooltip
                    contentStyle={{
                      background: "#172332",
                      border: "1px solid #33465b",
                      borderRadius: 9,
                      color: "#f2f6fa",
                    }}
                    labelStyle={{ color: "#9aabbc" }}
                    formatter={(value, name) => [
                      `${formatNumber(Number(value))} MW`,
                      name === "actual_mw" ? "Actual" : "Forecast",
                    ]}
                  />
                  <Area
                    type="monotone"
                    dataKey="actual_mw"
                    name="actual_mw"
                    stroke="#202329"
                    fill="none"
                    strokeWidth={2}
                    dot={false}
                    activeDot={{ r: 4 }}
                  />
                  <Area
                    type="monotone"
                    dataKey="forecast_mw"
                    name="forecast_mw"
                    stroke="#1756d1"
                    fill="none"
                    strokeWidth={2}
                    dot={false}
                    activeDot={{ r: 4 }}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>

            <div className="chart-footnote">
              <span>
                <Cloud size={14} />
                Forecast vintages selected using the configured day-ahead cutoff
              </span>
              <span>{visibleForecast.length} hourly observations</span>
            </div>
          </section>

          <div className="analytics-grid" id="accuracy">
            <section className="panel lead-panel">
              <div className="panel-header">
                <div>
                  <h3>Accuracy by lead time</h3>
                  <p>Mean absolute error · MW</p>
                </div>
              </div>

              <div className="lead-chart">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={leadChart} margin={{ top: 10, right: 8, left: -14, bottom: 0 }}>
                    <CartesianGrid stroke="#253243" strokeDasharray="3 5" vertical={false} />
                    <XAxis
                      dataKey="name"
                      stroke="#78889a"
                      tick={{ fontSize: 10 }}
                      tickLine={false}
                      axisLine={false}
                    />
                    <YAxis
                      stroke="#78889a"
                      tick={{ fontSize: 10 }}
                      tickLine={false}
                      axisLine={false}
                      tickFormatter={(value) => `${(value / 1000).toFixed(1)}k`}
                    />
                    <Tooltip
                      contentStyle={{
                        background: "#172332",
                        border: "1px solid #33465b",
                        borderRadius: 9,
                      }}
                      formatter={(value) => [`${formatNumber(Number(value))} MW`, "MAE"]}
                    />
                    <Bar dataKey="mae" fill="#1756d1" radius={[5, 5, 0, 0]} maxBarSize={44} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="panel-note">
                Lower MAE indicates better forecast accuracy.
              </div>
            </section>

            <section className="panel daily-panel">
              <div className="panel-header">
                <div>
                  <h3>Daily forecast error</h3>
                  <p>Mean absolute error by delivery day · MW</p>
                </div>
              </div>

              <div className="daily-chart">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={dailyChart} margin={{ top: 10, right: 10, left: -14, bottom: 0 }}>
                    <CartesianGrid stroke="#253243" strokeDasharray="3 5" vertical={false} />
                    <XAxis
                      dataKey="day"
                      stroke="#78889a"
                      tick={{ fontSize: 10 }}
                      tickLine={false}
                      axisLine={false}
                      interval={4}
                    />
                    <YAxis
                      stroke="#78889a"
                      tick={{ fontSize: 10 }}
                      tickLine={false}
                      axisLine={false}
                      tickFormatter={(value) => `${(value / 1000).toFixed(1)}k`}
                    />
                    <Tooltip
                      contentStyle={{
                        background: "#172332",
                        border: "1px solid #33465b",
                        borderRadius: 9,
                      }}
                      formatter={(value) => [`${formatNumber(Number(value))} MW`, "MAE"]}
                      labelFormatter={(value) => `January ${value}, 2026`}
                    />
                    <ReferenceLine
                      y={accuracy?.mae_mw ?? 0}
                      stroke="#d6a85e"
                      strokeDasharray="4 4"
                    />
                    <Line
                      type="monotone"
                      dataKey="mae_mw"
                      stroke="#1756d1"
                      strokeWidth={2}
                      dot={false}
                      activeDot={{ r: 4 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <div className="panel-note">
                Dashed line represents the monthly day-ahead MAE.
              </div>
            </section>
          </div>

          <section className="panel table-panel">
            <div className="panel-header">
              <div>
                <h3>Forecast accuracy summary</h3>
                <p>Historical forecast error by lead-time bucket</p>
              </div>
            </div>

            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>LEAD TIME</th>
                    <th>OBSERVATIONS</th>
                    <th>MAE (MW)</th>
                    <th>RMSE (MW)</th>
                    <th>BIAS (MW)</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(leadTime).map(([name, metrics]) => (
                    <tr key={name}>
                      <td className="lead-name">{name}</td>
                      <td>{formatNumber(metrics.count)}</td>
                      <td>{formatDecimal(metrics.mae_mw)}</td>
                      <td>{formatDecimal(metrics.rmse_mw)}</td>
                      <td className={metrics.bias_mw != null && metrics.bias_mw > 0 ? "positive-bias" : ""}>
                        {metrics.bias_mw != null && metrics.bias_mw > 0 ? "+" : ""}
                        {formatDecimal(metrics.bias_mw)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="insight-panel">
            <div>
              <span>What the results show</span>
              <h3>
                Wind generation was overforecast by an average of{" "}
                {formatNumber(bias)} MW.
              </h3>
              <p>
                The positive forecast bias indicates that the day-ahead
                forecasts predicted more renewable generation than was
                actually delivered. This may increase residual procurement
                requirements if demand is unchanged. Demand data is not
                included in this pilot.
              </p>
            </div>
          </section>

          <footer className="page-footer">
            <span>WindSight · Energy Forecast Intelligence</span>
            <span>Data source: Elexon BMRS · January 2026</span>
          </footer>
        </section>
      </main>
    </div>
  );
}

export default App;
