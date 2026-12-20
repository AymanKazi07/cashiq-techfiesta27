import React, { useEffect, useState } from "react";
import { Lightbulb, TrendingUp } from "lucide-react";
import { api } from "@/services/api";
import { Badge, Card, PageLoader } from "@/components/ui/Primitives";

export const RecommendationsPage: React.FC = () => {
  const [recs, setRecs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/recommendations").then(({ data }) => setRecs(data.recommendations || [])).finally(() => setLoading(false));
  }, []);

  if (loading) return <PageLoader />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Personalized Recommendations</h1>
        <p className="text-xs text-slate-500">Data-backed insights generated strictly from your actual spending, subscriptions, and emergency coverage</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {recs.map((r, i) => (
          <Card key={i} className="p-5 space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <Lightbulb className="w-4 h-4 text-teal-600 shrink-0" />
                <h3 className="font-semibold text-sm">{r.title}</h3>
              </div>
              <Badge variant={r.priority === "high" ? "danger" : r.priority === "medium" ? "warning" : "info"}>
                {r.priority}
              </Badge>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-300">{r.reason}</p>
            <div className="p-3 rounded-lg bg-emerald-50/70 dark:bg-emerald-950/40 text-xs text-emerald-800 dark:text-emerald-300 flex items-center gap-2">
              <TrendingUp className="w-4 h-4 shrink-0" />
              <span><strong>Potential Impact:</strong> {r.potential_impact}</span>
            </div>
            <p className="text-xs text-slate-500"><strong>Suggested Action:</strong> {r.suggested_action}</p>
          </Card>
        ))}
      </div>
    </div>
  );
};
