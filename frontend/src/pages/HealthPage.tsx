import React, { useEffect, useState } from "react";
import { HeartPulse, CheckCircle2, AlertCircle, Info } from "lucide-react";
import { api } from "@/services/api";
import { Badge, Card, CardContent, CardHeader, PageLoader } from "@/components/ui/Primitives";

export const HealthPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/health").then(({ data }) => setData(data)).finally(() => setLoading(false));
  }, []);

  if (loading) return <PageLoader />;

  const score = data?.overall_score ?? 0;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Financial Health Score</h1>
        <p className="text-xs text-slate-500">Transparent 0–100 scoring across 6 documented financial ratios ({data?.months_analyzed || 0} months analyzed)</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <Card className="p-6 flex flex-col items-center justify-center text-center space-y-3">
          <div className="w-36 h-36 rounded-full border-8 border-teal-600 flex flex-col items-center justify-center">
            <span className="text-4xl font-bold">{score}</span>
            <span className="text-xs text-slate-500">out of 100</span>
          </div>
          <Badge variant={score >= 80 ? "success" : score >= 60 ? "info" : "warning"}>{data?.score_category}</Badge>
          <p className="text-xs text-slate-500 max-w-xs">
            Based on actual linked bank balances, monthly savings rate, EMI burden, and emergency coverage.
          </p>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader><h2 className="text-sm font-semibold">Factor-Wise Breakdown</h2></CardHeader>
          <CardContent className="space-y-3.5">
            {(data?.factors || []).map((f: any) => {
              const pct = Math.round((f.score / f.max_score) * 100);
              return (
                <div key={f.name} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium">{f.name} <span className="text-slate-500">({f.metric_value})</span></span>
                    <span className="font-semibold">{f.score} / {f.max_score} pts</span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                    <div
                      className={`h-full rounded-full ${f.status === "strong" ? "bg-emerald-500" : f.status === "moderate" ? "bg-amber-500" : "bg-rose-500"}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <p className="text-[11px] text-slate-500">{f.benchmark}</p>
                </div>
              );
            })}
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <Card className="p-5 space-y-2.5">
          <h3 className="text-sm font-semibold flex items-center gap-2 text-emerald-700 dark:text-emerald-400">
            <CheckCircle2 className="w-4 h-4" /> Strengths
          </h3>
          <ul className="space-y-1.5 text-xs text-slate-600 dark:text-slate-300">
            {(data?.strengths || []).map((s: string, i: number) => <li key={i}>• {s}</li>)}
          </ul>
        </Card>

        <Card className="p-5 space-y-2.5">
          <h3 className="text-sm font-semibold flex items-center gap-2 text-amber-700 dark:text-amber-400">
            <AlertCircle className="w-4 h-4" /> Areas to Improve & Action Plan
          </h3>
          <ul className="space-y-1.5 text-xs text-slate-600 dark:text-slate-300">
            {[...(data?.improvements || []), ...(data?.recommendations || [])].map((s: string, i: number) => <li key={i}>• {s}</li>)}
          </ul>
        </Card>
      </div>

      <Card className="p-4 bg-slate-50 dark:bg-slate-800/40 flex items-start gap-2.5 text-xs text-slate-600 dark:text-slate-400">
        <Info className="w-4 h-4 text-sky-600 shrink-0 mt-0.5" />
        <span>{data?.disclaimer}</span>
      </Card>
    </div>
  );
};
