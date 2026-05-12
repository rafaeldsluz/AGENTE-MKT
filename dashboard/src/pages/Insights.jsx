import { useQuery, useMutation } from "@tanstack/react-query";
import { Lightbulb, RefreshCw, TrendingUp } from "lucide-react";
import { fetchInsights, triggerAgent } from "../utils/api";

const typeColors = {
  creative_pattern: "text-purple-400 bg-purple-400/10",
  audience_pattern: "text-blue-400 bg-blue-400/10",
  product_pattern: "text-green-400 bg-green-400/10",
  timing_pattern: "text-yellow-400 bg-yellow-400/10",
  platform_pattern: "text-pink-400 bg-pink-400/10",
};

export default function Insights() {
  const { data: insights = [], isLoading, refetch } = useQuery({
    queryKey: ["insights"],
    queryFn: fetchInsights,
  });

  const triggerMut = useMutation({ mutationFn: () => triggerAgent("learning_engine"), onSuccess: () => setTimeout(refetch, 2000) });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Insights de Aprendizado</h1>
          <p className="text-gray-500 text-sm mt-1">Padrões identificados pelo motor de aprendizado contínuo</p>
        </div>
        <button
          onClick={() => triggerMut.mutate()}
          disabled={triggerMut.isPending}
          className="flex items-center gap-2 px-4 py-2 bg-brand-600 hover:bg-brand-700 text-white rounded-lg text-sm transition-colors disabled:opacity-50"
        >
          <RefreshCw size={14} className={triggerMut.isPending ? "animate-spin" : ""} />
          Reanalisar
        </button>
      </div>

      {isLoading ? (
        <div className="text-center text-gray-600 py-12">Carregando insights...</div>
      ) : insights.length === 0 ? (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-12 text-center">
          <Lightbulb size={32} className="text-gray-700 mx-auto mb-3" />
          <p className="text-gray-500 text-sm">Nenhum insight disponível ainda.</p>
          <p className="text-gray-600 text-xs mt-1">O motor de aprendizado precisa de dados de campanhas para gerar insights.</p>
        </div>
      ) : (
        <div className="grid gap-4">
          {insights.map((insight) => (
            <div key={insight.id} className="bg-gray-900 border border-gray-800 rounded-xl p-5">
              <div className="flex items-start gap-4">
                <div className={`p-2 rounded-lg shrink-0 ${typeColors[insight.insight_type] || typeColors.creative_pattern}`}>
                  <TrendingUp size={16} />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="font-semibold text-white">{insight.title}</div>
                      <span className="text-xs text-gray-600 mt-0.5 inline-block">
                        {insight.insight_type?.replace(/_/g, " ")}
                      </span>
                    </div>
                    <div className="text-right shrink-0">
                      <div className="text-sm font-bold text-brand-400">
                        {(insight.confidence * 100).toFixed(0)}%
                      </div>
                      <div className="text-xs text-gray-600">confiança</div>
                    </div>
                  </div>
                  <p className="text-sm text-gray-400 mt-2">{insight.description}</p>
                  {insight.supporting_data?.recommendation && (
                    <div className="mt-3 px-3 py-2 bg-brand-500/10 border border-brand-500/20 rounded-lg">
                      <p className="text-xs text-brand-400">
                        <span className="font-semibold">Recomendação:</span> {insight.supporting_data.recommendation}
                      </p>
                    </div>
                  )}
                  <div className="flex items-center gap-3 mt-3 text-xs text-gray-600">
                    {insight.applicable_niches?.length > 0 && (
                      <span>Nichos: {insight.applicable_niches.join(", ")}</span>
                    )}
                    {insight.applicable_platforms?.length > 0 && (
                      <span>Plataformas: {insight.applicable_platforms.join(", ")}</span>
                    )}
                    <span>Aplicado {insight.times_applied}x</span>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
