import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Pause, Play, Filter } from "lucide-react";
import { fetchCampaigns, pauseCampaign, activateCampaign } from "../utils/api";
import Badge from "../components/Badge";

const fmt = (n) => Number(n || 0).toFixed(2);
const fmtR = (n) => `R$ ${fmt(n)}`;

export default function Campaigns() {
  const [status, setStatus] = useState("");
  const qc = useQueryClient();

  const { data: campaigns = [], isLoading } = useQuery({
    queryKey: ["campaigns", status],
    queryFn: () => fetchCampaigns(status ? { status } : {}),
  });

  const pauseMut = useMutation({
    mutationFn: pauseCampaign,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["campaigns"] }),
  });

  const activateMut = useMutation({
    mutationFn: activateCampaign,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["campaigns"] }),
  });

  const statuses = ["", "testing", "active", "scaling", "paused", "stopped"];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Campanhas</h1>
          <p className="text-gray-500 text-sm mt-1">{campaigns.length} campanhas encontradas</p>
        </div>
        <div className="flex items-center gap-2">
          <Filter size={16} className="text-gray-500" />
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="bg-gray-800 border border-gray-700 text-gray-300 text-sm rounded-lg px-3 py-2"
          >
            {statuses.map((s) => (
              <option key={s} value={s}>{s || "Todos os status"}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-800 text-gray-500 text-xs uppercase">
              <th className="px-6 py-4 text-left">Campanha</th>
              <th className="px-4 py-4 text-left">Status</th>
              <th className="px-4 py-4 text-right">Budget/dia</th>
              <th className="px-4 py-4 text-right">Gasto</th>
              <th className="px-4 py-4 text-right">Receita</th>
              <th className="px-4 py-4 text-right">ROAS</th>
              <th className="px-4 py-4 text-right">Conv.</th>
              <th className="px-4 py-4 text-center">Ações</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-800">
            {isLoading ? (
              <tr><td colSpan={8} className="px-6 py-8 text-center text-gray-600">Carregando...</td></tr>
            ) : campaigns.length === 0 ? (
              <tr><td colSpan={8} className="px-6 py-8 text-center text-gray-600">Nenhuma campanha encontrada</td></tr>
            ) : (
              campaigns.map((c) => (
                <tr key={c.id} className="hover:bg-gray-800/50 transition-colors">
                  <td className="px-6 py-4">
                    <div className="font-medium text-white">{c.name}</div>
                    <div className="flex items-center gap-1.5 mt-1">
                      <Badge label={c.platform} variant={c.platform} />
                      {c.is_winner && <Badge label="★ Winner" variant="winner" />}
                    </div>
                  </td>
                  <td className="px-4 py-4">
                    <Badge label={c.status} variant={c.status} />
                  </td>
                  <td className="px-4 py-4 text-right text-gray-300">{fmtR(c.daily_budget)}</td>
                  <td className="px-4 py-4 text-right text-red-400">{fmtR(c.total_spend)}</td>
                  <td className="px-4 py-4 text-right text-green-400">{fmtR(c.revenue)}</td>
                  <td className="px-4 py-4 text-right">
                    <span className={Number(c.roas) >= 2 ? "text-green-400 font-bold" : "text-gray-300"}>
                      {fmt(c.roas)}x
                    </span>
                  </td>
                  <td className="px-4 py-4 text-right text-gray-300">{c.conversions}</td>
                  <td className="px-4 py-4 text-center">
                    <div className="flex items-center justify-center gap-2">
                      {c.status !== "paused" ? (
                        <button
                          onClick={() => pauseMut.mutate(c.id)}
                          className="p-1.5 rounded-lg bg-gray-700 hover:bg-red-600/30 text-gray-400 hover:text-red-400 transition-colors"
                          title="Pausar"
                        >
                          <Pause size={14} />
                        </button>
                      ) : (
                        <button
                          onClick={() => activateMut.mutate(c.id)}
                          className="p-1.5 rounded-lg bg-gray-700 hover:bg-green-600/30 text-gray-400 hover:text-green-400 transition-colors"
                          title="Ativar"
                        >
                          <Play size={14} />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
