import React, { useEffect, useState } from "react";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, Cell } from "recharts";
import { api } from "@/services/api";
import { formatINR } from "@/utils/format";
import { Card, CardContent, CardHeader, PageLoader } from "@/components/ui/Primitives";

export const AnalyticsPage: React.FC = () => {
  const [months, setMonths] = useState(3);
  const [breakdown, setBreakdown] = useState<any>(null);
  const [series, setSeries] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      api.get(`/analytics/expense-breakdown?months=${months}`),
      api.get("/analytics/income-vs-expenses?granularity=monthly"),
    ]).then(([b, s]) => {
      setBreakdown(b.data);
      setSeries(s.data.series || []);
    }).finally(() => setLoading(false));
  }, [months]);

  if (loading) return <PageLoader />;
  const cats = breakdown?.categories || [];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Spending Analytics</h1>
          <p className="text-xs text-slate-500">Category-level breakdown and multi-month savings behavior (excluding self-transfers)</p>
        </div>
        <select value={months} onChange={(e) => setMonths(Number(e.target.value))} className="px-3 py-1.5 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-900">
          <option value={1}>Last 1 Month</option>
          <option value={3}>Last 3 Months</option>
          <option value={6}>Last 6 Months</option>
        </select>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Card>
          <CardHeader><h2 className="text-sm font-semibold">Category Spending Distribution ({formatINR(breakdown?.total_expenses)})</h2></CardHeader>
          <CardContent className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={cats} layout="vertical" margin={{ left: 30 }}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.15} />
                <XAxis type="number" tickFormatter={(v) => `₹${(v / 1000).toFixed(0)}k`} tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="category" width={105} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(val: number) => formatINR(val)} />
                <Bar dataKey="amount" radius={[0, 4, 4, 0]}>
                  {cats.map((c: any) => <Cell key={c.category} fill={c.color} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><h2 className="text-sm font-semibold">Monthly Savings Trajectory</h2></CardHeader>
          <CardContent className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={series}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.15} />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                <YAxis tickFormatter={(v) => `₹${(v / 1000).toFixed(0)}k`} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(val: number) => formatINR(val)} />
                <Bar dataKey="savings" name="Net Savings" fill="#0d9488" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
