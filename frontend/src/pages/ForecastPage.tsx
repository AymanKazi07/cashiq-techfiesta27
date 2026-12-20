import React, { useEffect, useState } from "react";
import { ResponsiveContainer, ComposedChart, Bar, Line, XAxis, YAxis, Tooltip, CartesianGrid, Legend } from "recharts";
import { Info } from "lucide-react";
import { api } from "@/services/api";
import { formatDateIN, formatINR } from "@/utils/format";
import { Badge, Card, CardContent, CardHeader, PageLoader } from "@/components/ui/Primitives";

export const ForecastPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/forecast").then(({ data }) => setData(data)).finally(() => setLoading(false));
  }, []);

  if (loading) return <PageLoader />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">AI Cash-Flow Forecast</h1>
          <p className="text-xs text-slate-500">Model: {data?.model_used}</p>
        </div>
        <Badge variant="info">Current Balance: {formatINR(data?.current_balance)}</Badge>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {(data?.horizons || []).map((h: any) => (
          <Card key={h.horizon_days} className="p-5 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-teal-700 dark:text-teal-300">Next {h.horizon_days} Days (Forecast)</span>
              <Badge variant="muted">±{formatINR(h.confidence_band)}</Badge>
            </div>
            <p className="text-2xl font-bold">{formatINR(h.projected_ending_balance)}</p>
            <p className="text-[11px] text-slate-500">
              Confidence range: {formatINR(h.lower_bound_balance)} – {formatINR(h.upper_bound_balance)}
            </p>
            <div className="pt-2 border-t border-slate-100 dark:border-slate-800 grid grid-cols-2 gap-1 text-xs">
              <span className="text-slate-500">Est. Income:</span><span className="text-right font-medium text-emerald-600">{formatINR(h.projected_income)}</span>
              <span className="text-slate-500">Est. Expenses:</span><span className="text-right font-medium text-rose-600">{formatINR(h.projected_expenses)}</span>
              <span className="text-slate-500">Est. Net Flow:</span><span className="text-right font-semibold">{formatINR(h.projected_net_cashflow, true)}</span>
            </div>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader>
          <div>
            <h2 className="text-sm font-semibold">Historical Actuals vs Predicted Cash Flow</h2>
            <p className="text-xs text-slate-500">Periods marked "(Est.)" are projected estimates</p>
          </div>
        </CardHeader>
        <CardContent className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={data?.chart_series || []}>
              <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.15} />
              <XAxis dataKey="period" tick={{ fontSize: 11 }} />
              <YAxis tickFormatter={(v) => `₹${(v / 1000).toFixed(0)}k`} tick={{ fontSize: 11 }} />
              <Tooltip formatter={(val: number) => formatINR(val)} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="income" name="Income" fill="#0d9488" radius={[3, 3, 0, 0]} />
              <Bar dataKey="expenses" name="Expenses" fill="#f43f5e" radius={[3, 3, 0, 0]} />
              <Line type="monotone" dataKey="net_cashflow" name="Net Cash Flow" stroke="#0284c7" strokeWidth={2.5} dot={{ r: 3 }} />
            </ComposedChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <Card className="p-4 bg-slate-50 dark:bg-slate-800/40 flex items-start gap-2.5 text-xs text-slate-600 dark:text-slate-400">
        <Info className="w-4 h-4 text-sky-600 shrink-0 mt-0.5" />
        <span>{data?.disclaimer}</span>
      </Card>
    </div>
  );
};
