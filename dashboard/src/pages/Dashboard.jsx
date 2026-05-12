import { useQuery } from "@tanstack/react-query";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar
} from "recharts";
import {
  DollarSign, TrendingUp, Megaphone, Package,
  Trophy, Wallet, Target, Activity
} from "lucide-react";
import { fetchOverview, fetchDailyMetrics, fetchWinners } from "../utils/api";
import StatCard from "../components/StatCard";
import Badge from "../components/Badge";

function fmt(n, prefix = "") {
  return `${prefix}${Number(n || 0).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export default function Dashboard() {
  const { data: overview, isLoading: ovLoading } = useQuery({
    queryKey: ["overview"],
    queryFn: fetchOverview,
  });

  const { data: dailyMetrics = [] } = useQuery({
    queryKey: ["dailyMetrics", 14],
    queryFn: () => fetchDailyMetrics({ days: 14 }),
  });

  const { data: winners = [] } = useQuery({
    queryKey: ["winners"],
    queryFn: fetchWinners,
  });

  if (ovLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Activity size={32} className="text-brand-500 animate-pulse" />
      </div>
    );
  }

  const ov = overview || {};

  // Agrupa métricas por data para o gráfico
  const chartData = dailyMetrics.reduce((acc, m) => {
    const existing = acc.find((d) => d.date === m.metric_date);
    if (existing) {
      existing.spend += Number(m.spend);
      existing.revenue += Number(m.revenue);
    } else {
      acc.push({ date: m.metric_date, spend: Number(m.spend), revenue: Number(m.revenue) });
    }
    return acc;
  }, []).sort((a, b) => a.date.localeCompare(b.date));

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <p className="text-gray-500 text-sm mt-1">Visão geral do sistema — atualização automática a cada 60s</p>
      </div>

      {/* KPIs principais */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Capital Restante"
          value={`R$ ${fmt(ov.capital_remaining)}`}
          icon={Wallet}
          color="blue"
        />
        <StatCard
          label="ROAS Geral"
          value={`${Number(ov.overall_roas || 0).toFixed(2)}x`}
          sub={`Receita: R$ ${fmt(ov.total_revenue)}`}
          icon={TrendingUp}
          color="green"
        />
        <StatCard
          label="Campanhas Ativas"
          value={ov.campaigns_active || 0}
          sub={`${ov.winner_campaigns || 0} vencedoras`}
          icon={Megaphone}
          color="yellow"
        />
        <StatCard
          label="Produtos Aprovados"
          value={ov.products_approved || 0}
          sub={`${ov.products_total || 0} total`}
          icon={Package}
          color="purple"
        />
      </div>

      {/* KPIs secundários */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Gasto Total" value={`R$ ${fmt(ov.total_spend)}`} icon={DollarSign} color="red" />
        <StatCard label="Hoje — Gasto" value={`R$ ${fmt(ov.today_spend)}`} icon={Target} color="blue" />
        <StatCard label="Hoje — Receita" value={`R$ ${fmt(ov.today_revenue)}`} icon={TrendingUp} color="green" />
        <StatCard label="Campanhas Pausadas" value={ov.campaigns_paused || 0} icon={Activity} color="yellow" />
      </div>

      {/* Gráfico de Spend vs Revenue */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-6">
          Gasto vs Receita — Últimos 14 dias
        </h2>
        {chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height={240}>
            <AreaChart data={chartData}>
              <defs>
                <linearGradient id="spendGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="revenueGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#22c55e" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#22c55e" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
              <XAxis dataKey="date" tick={{ fill: "#6b7280", fontSize: 11 }} />
              <YAxis tick={{ fill: "#6b7280", fontSize: 11 }} tickFormatter={(v) => `R$${v}`} />
              <Tooltip
                contentStyle={{ backgroundColor: "#111827", border: "1px solid #374151" }}
                labelStyle={{ color: "#9ca3af" }}
                formatter={(v, name) => [`R$ ${Number(v).toFixed(2)}`, name === "spend" ? "Gasto" : "Receita"]}
              />
              <Area type="monotone" dataKey="spend" stroke="#ef4444" fill="url(#spendGrad)" strokeWidth={2} />
              <Area type="monotone" dataKey="revenue" stroke="#22c55e" fill="url(#revenueGrad)" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-48 flex items-center justify-center text-gray-600">
            Aguardando dados de campanhas...
          </div>
        )}
      </div>

      {/* Campanhas Vencedoras */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl">
        <div className="px-6 py-4 border-b border-gray-800 flex items-center gap-2">
          <Trophy size={16} className="text-yellow-400" />
          <h2 className="text-sm font-semibold text-white">Campanhas Vencedoras</h2>
        </div>
        {winners.length === 0 ? (
          <div className="px-6 py-8 text-center text-gray-600 text-sm">
            Nenhuma campanha vencedora ainda. O sistema está em fase de aprendizado.
          </div>
        ) : (
          <div className="divide-y divide-gray-800">
            {winners.slice(0, 5).map((c) => (
              <div key={c.id} className="px-6 py-4 flex items-center justify-between">
                <div>
                  <div className="text-sm font-medium text-white">{c.name}</div>
                  <div className="flex items-center gap-2 mt-1">
                    <Badge label={c.platform} variant={c.platform} />
                    <Badge label="Vencedora" variant="winner" />
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-lg font-bold text-green-400">{Number(c.roas || 0).toFixed(2)}x</div>
                  <div className="text-xs text-gray-500">ROAS</div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
