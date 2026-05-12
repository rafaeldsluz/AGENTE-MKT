import { useQuery } from "@tanstack/react-query";
import { Image, Video, Type, Bot, Package } from "lucide-react";
import { fetchCreatives } from "../utils/api";
import Badge from "../components/Badge";

const typeIcon = {
  image: <Image size={14} />,
  video: <Video size={14} />,
  text: <Type size={14} />,
};

export default function Creatives() {
  const { data: creatives = [], isLoading } = useQuery({
    queryKey: ["creatives"],
    queryFn: fetchCreatives,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Criativos</h1>
        <p className="text-gray-500 text-sm mt-1">{creatives.length} criativos no banco</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {isLoading ? (
          <div className="col-span-2 text-center text-gray-600 py-12">Carregando...</div>
        ) : creatives.length === 0 ? (
          <div className="col-span-2 text-center text-gray-600 py-12">Nenhum criativo gerado ainda</div>
        ) : (
          creatives.map((c) => (
            <div key={c.id} className="bg-gray-900 border border-gray-800 rounded-xl p-5">
              <div className="flex items-start gap-3">
                <div className="p-2 rounded-lg bg-gray-800 text-gray-400 shrink-0">
                  {typeIcon[c.creative_type] || <Type size={14} />}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-sm font-semibold text-white capitalize">{c.creative_type}</span>
                    <Badge label={c.status} variant={c.status === "ready" ? "approved" : "active"} />
                    {c.is_ai_generated && (
                      <span className="flex items-center gap-1 text-xs text-brand-400">
                        <Bot size={10} /> IA
                      </span>
                    )}
                    {c.is_from_producer && (
                      <span className="flex items-center gap-1 text-xs text-green-400">
                        <Package size={10} /> Produtor
                      </span>
                    )}
                  </div>

                  {c.headline && (
                    <p className="text-sm font-medium text-gray-200 mt-2">{c.headline}</p>
                  )}
                  {c.hook && (
                    <p className="text-xs text-gray-400 mt-1 italic">"{c.hook}"</p>
                  )}
                  {c.body_copy && (
                    <p className="text-xs text-gray-500 mt-1 line-clamp-2">{c.body_copy}</p>
                  )}
                  {c.cta && (
                    <div className="mt-2">
                      <span className="inline-block px-2 py-0.5 bg-brand-600/20 text-brand-400 text-xs rounded border border-brand-600/30">
                        CTA: {c.cta}
                      </span>
                    </div>
                  )}
                  {c.tags?.length > 0 && (
                    <div className="flex gap-1 mt-2 flex-wrap">
                      {c.tags.map((tag) => (
                        <span key={tag} className="px-1.5 py-0.5 bg-gray-800 text-gray-500 text-xs rounded">
                          {tag}
                        </span>
                      ))}
                    </div>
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
