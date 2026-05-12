import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer, LineChart, Line, Legend } from "recharts";
import { fetchMetricsSummary, fetchDailyMetrics } from "../utils/api";
import StatCard from "../components/StatCard";
import { TrendingUp, DollarSign, Target, MousePointer } from "lucide-react";

export default function Metrics() {
  const [days, setDays] = useState(7);

  const { data: summary } = useQuery({ queryKey: ["metricsSummary", days], queryFn: () => fetchMetricsSummary(days) });
  const { data: daily = [] } = useQuery({ queryKey: ["dailyMetrics", days], queryFn: () => fetchDailyMetrics({ days }) });

  const chartData = daily.reduce((acc, m) => {
    const existing = acc.find((d) => d.date === m.metric_date);
    if (existing) {
      existing.spend += Number(m.spend);
      existing.revenue += Number(m.revenue);
      existing.conversions += Number(m.conversions);
      existing.clicks += Number(m.clicks);
    } else {
      acc.push({
        date: m.metric_date,
        spend: Number(m.spend),
        revenue: Number(m.revenue),
        conversions: Number(m.conversions),
        clicks: Number(m.clicks),
      });
    }
    return acc;
  }, []).sort((a, b) => a.date.localeCompare(b.date));

  const fmt2 = (n) => Number(n || 0).toFixed(2);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Métricas</h1>
          <p className="text-gray-500 text-sm mt-1">{summary?.period || `Últimos ${days} dias`}</p>
        </div>
        <div className="flex gap-2">
          {[7, 14, 30, 90].map((d) => (
            <button key={d} onClick={() => setDays(d)}
              className={`px-3 py-1.5 rounded-lg text-sm transition-colors ${days === d ? "bg-brand-600 text-white" : "bg-gray-800 text-gray-400 hover:text-white"}`}>
              {d}d
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="ROAS Médio" value={`${fmt2(summary?.avg_roas)}x`} icon={TrendingUp} color="green" />
        <StatCard label="Gasto Total" value={`R$ ${fmt2(summary?.total_spend)}`} icon={DollarSign} color="red" />
        <StatCard label="CPA Médio" value={`R$ ${fmt2(summary?.avg_cpa)}`} icon={Target} color="blue" />
        <StatCard label="CTR Médio" value={`${fmt2(summary?.avg_ctr)}%`} icon={MousePointer} color="yellow" />
      </div>

      <div className="grid grid-cols-3 gap-4 text-center">
        {[
          ["Impressões", summary?.total_impressions?.toLocaleString("pt-BR")],
          ["Cliques", summary?.total_clicks?.toLocaleString("pt-BR")],
          ["Conversões", summary?.total_conversions],
        ].map(([label, value]) => (
          <div key={label} className="bg-gray-900 border border-gray-800 rounded-xl p-5">
            <div className="text-xs text-gray-500 uppercase tracking-wider">{label}</div>
            <div className="text-2xl font-bold text-white mt-1">{value || 0}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">Gasto vs Receita</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
              <XAxis dataKey="date" tick={{ fill: "#6b7280", fontSize: 10 }} />
              <YAxis tick={{ fill: "#6b7280", fontSize: 10 }} tickFormatter={(v) => `R$${v}`} />
              <Tooltip contentStyle={{ backgroundColor: "#111827", border: "1px solid #374151" }}
                formatter={(v, n) => [`R$ ${Number(v).toFixed(2)}`, n === "spend" ? "Gasto" : "Receita"]} />
              <Bar dataKey="spend" fill="#ef4444" radius={[4, 4, 0, 0]} />
              <Bar dataKey="revenue" fill="#22c55e" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">Conversões e Cliques</h3>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
              <XAxis dataKey="date" tick={{ fill: "#6b7280", fontSize: 10 }} />
              <YAxis tick={{ fill: "#6b7280", fontSize: 10 }} />
              <Tooltip contentStyle={{ backgroundColor: "#111827", border: "1px solid #374151" }} />
              <Legend />
              <Line type="monotone" dataKey="conversions" stroke="#a855f7" strokeWidth={2} dot={false} name="Conversões" />
              <Line type="monotone" dataKey="clicks" stroke="#3b82f6" strokeWidth={2} dot={false} name="Cliques" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
