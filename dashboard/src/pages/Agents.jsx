import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { Play, Clock, AlertCircle, CheckCircle, Info } from "lucide-react";
import { fetchAgentLogs, fetchAgentStatus, triggerAgent } from "../utils/api";
import Badge from "../components/Badge";
import { formatDistanceToNow } from "date-fns";
import { ptBR } from "date-fns/locale";

const levelIcon = {
  info: <Info size={12} className="text-blue-400" />,
  warning: <AlertCircle size={12} className="text-yellow-400" />,
  error: <AlertCircle size={12} className="text-red-400" />,
  debug: <CheckCircle size={12} className="text-gray-500" />,
};

export default function Agents() {
  const [selectedAgent, setSelectedAgent] = useState("");
  const [triggered, setTriggered] = useState(null);

  const { data: status } = useQuery({
    queryKey: ["agentStatus"],
    queryFn: fetchAgentStatus,
  });

  const { data: logs = [], isLoading: logsLoading } = useQuery({
    queryKey: ["agentLogs", selectedAgent],
    queryFn: () => fetchAgentLogs(selectedAgent ? { agent_name: selectedAgent, limit: 100 } : { limit: 100 }),
    refetchInterval: 15000,
  });

  const triggerMut = useMutation({
    mutationFn: triggerAgent,
    onSuccess: (data) => setTriggered(data),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Agentes de IA</h1>
        <p className="text-gray-500 text-sm mt-1">Controle e monitoramento dos agentes autônomos</p>
      </div>

      {/* Grid de agentes */}
      <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
        {(status?.agents || []).map((agent) => (
          <div key={agent.name} className="bg-gray-900 border border-gray-800 rounded-xl p-4">
            <div className="flex items-start justify-between">
              <div>
                <div className="text-sm font-semibold text-white capitalize">
                  {agent.name.replace(/_/g, " ")}
                </div>
                <div className="text-xs text-gray-500 mt-1">{agent.description}</div>
                <div className="flex items-center gap-1 mt-2">
                  <Clock size={11} className="text-gray-600" />
                  <span className="text-xs text-gray-600">{agent.schedule}</span>
                </div>
              </div>
              <button
                onClick={() => triggerMut.mutate(agent.name)}
                disabled={triggerMut.isPending}
                className="p-1.5 rounded-lg bg-brand-600/20 hover:bg-brand-600/40 text-brand-400 transition-colors disabled:opacity-50"
                title="Executar agora"
              >
                <Play size={13} />
              </button>
            </div>
          </div>
        ))}
      </div>

      {triggered && (
        <div className="bg-green-500/10 border border-green-500/30 rounded-xl px-5 py-3 text-green-400 text-sm">
          ✓ {triggered.message}
        </div>
      )}

      {/* Logs dos agentes */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl">
        <div className="px-6 py-4 border-b border-gray-800 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-white">Log de Atividades</h2>
          <select
            value={selectedAgent}
            onChange={(e) => setSelectedAgent(e.target.value)}
            className="bg-gray-800 border border-gray-700 text-gray-300 text-xs rounded-lg px-3 py-1.5"
          >
            <option value="">Todos os agentes</option>
            {(status?.agents || []).map((a) => (
              <option key={a.name} value={a.name}>{a.name}</option>
            ))}
          </select>
        </div>

        <div className="divide-y divide-gray-800 max-h-[500px] overflow-y-auto">
          {logsLoading ? (
            <div className="px-6 py-6 text-center text-gray-600 text-sm">Carregando logs...</div>
          ) : logs.length === 0 ? (
            <div className="px-6 py-6 text-center text-gray-600 text-sm">Sem atividade registrada</div>
          ) : (
            logs.map((log) => (
              <div key={log.id} className="px-6 py-3 flex items-start gap-3 hover:bg-gray-800/30">
                <div className="mt-0.5">{levelIcon[log.level] || levelIcon.info}</div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-medium text-gray-400">
                      {log.agent_name?.replace(/_/g, " ")}
                    </span>
                    <span className="text-xs text-gray-600">·</span>
                    <span className="text-xs text-gray-600">{log.action}</span>
                    {log.tokens_used && (
                      <span className="text-xs text-gray-700">{log.tokens_used} tokens</span>
                    )}
                  </div>
                  <p className="text-xs text-gray-300 mt-0.5 truncate">{log.message}</p>
                  {log.reasoning && (
                    <p className="text-xs text-gray-600 mt-0.5 italic line-clamp-2">{log.reasoning}</p>
                  )}
                </div>
                <div className="text-xs text-gray-700 whitespace-nowrap">
                  {formatDistanceToNow(new Date(log.created_at), { addSuffix: true, locale: ptBR })}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
