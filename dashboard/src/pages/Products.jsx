import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { CheckCircle, XCircle, ExternalLink } from "lucide-react";
import { fetchProducts, approveProduct, rejectProduct } from "../utils/api";
import Badge from "../components/Badge";

export default function Products() {
  const [status, setStatus] = useState("");
  const qc = useQueryClient();

  const { data: products = [], isLoading } = useQuery({
    queryKey: ["products", status],
    queryFn: () => fetchProducts(status ? { status } : {}),
  });

  const approveMut = useMutation({ mutationFn: approveProduct, onSuccess: () => qc.invalidateQueries({ queryKey: ["products"] }) });
  const rejectMut = useMutation({ mutationFn: rejectProduct, onSuccess: () => qc.invalidateQueries({ queryKey: ["products"] }) });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Produtos</h1>
          <p className="text-gray-500 text-sm mt-1">{products.length} produtos encontrados</p>
        </div>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="bg-gray-800 border border-gray-700 text-gray-300 text-sm rounded-lg px-3 py-2"
        >
          <option value="">Todos</option>
          <option value="pending_analysis">Aguardando Análise</option>
          <option value="approved">Aprovados</option>
          <option value="rejected">Rejeitados</option>
          <option value="active">Ativos</option>
        </select>
      </div>

      <div className="grid gap-4">
        {isLoading ? (
          <div className="text-center text-gray-600 py-12">Carregando...</div>
        ) : products.length === 0 ? (
          <div className="text-center text-gray-600 py-12">Nenhum produto encontrado</div>
        ) : (
          products.map((p) => (
            <div key={p.id} className="bg-gray-900 border border-gray-800 rounded-xl p-5">
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-semibold text-white">{p.name}</span>
                    <Badge label={p.platform} variant={p.status === "approved" ? "approved" : p.status} />
                    <Badge label={p.status.replace(/_/g, " ")} variant={p.status} />
                  </div>
                  <div className="flex items-center gap-4 mt-2 text-xs text-gray-500">
                    <span>Preço: R$ {Number(p.price || 0).toFixed(2)}</span>
                    <span>Comissão: {p.commission_percent?.toFixed(0)}%</span>
                    {p.funnel_score && <span>Score funil: {p.funnel_score?.toFixed(0)}/100</span>}
                    {p.overall_score && (
                      <span className={p.overall_score >= 65 ? "text-green-400" : "text-red-400"}>
                        Score geral: {p.overall_score?.toFixed(0)}/100
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-3 mt-2 text-xs">
                    {p.has_vsl && <span className="text-green-500">✓ VSL</span>}
                    {p.has_social_proof && <span className="text-green-500">✓ Prova Social</span>}
                    {p.has_guarantee && <span className="text-green-500">✓ Garantia</span>}
                  </div>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  {p.sales_page_url && (
                    <a href={p.sales_page_url} target="_blank" rel="noopener noreferrer"
                      className="p-1.5 rounded-lg bg-gray-700 hover:bg-gray-600 text-gray-400 transition-colors">
                      <ExternalLink size={14} />
                    </a>
                  )}
                  {p.status === "pending_analysis" && (
                    <>
                      <button onClick={() => approveMut.mutate(p.id)}
                        className="p-1.5 rounded-lg bg-green-600/20 hover:bg-green-600/40 text-green-400 transition-colors">
                        <CheckCircle size={14} />
                      </button>
                      <button onClick={() => rejectMut.mutate(p.id)}
                        className="p-1.5 rounded-lg bg-red-600/20 hover:bg-red-600/40 text-red-400 transition-colors">
                        <XCircle size={14} />
                      </button>
                    </>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
