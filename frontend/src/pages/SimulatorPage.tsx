import React, { useEffect, useState } from "react";
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, Legend } from "recharts";
import { Sliders, AlertTriangle, Sparkles } from "lucide-react";
import { api } from "@/services/api";
import { formatINR } from "@/utils/format";
import { Badge, Button, Card, CardContent, CardHeader } from "@/components/ui/Primitives";

const PRESETS = [
  { label: "₹15,000 Purchase", params: { one_time_purchase: 15000, monthly_income_change: 0, income_change_percent: 0, additional_monthly_expense: 0, additional_monthly_savings: 0, new_monthly_emi: 0, duration_months: 6, scenario_name: "₹15,000 One-Time Purchase" } },
  { label: "Rent +₹3,000/mo", params: { one_time_purchase: 0, monthly_income_change: 0, income_change_percent: 0, additional_monthly_expense: 3000, additional_monthly_savings: 0, new_monthly_emi: 0, duration_months: 12, scenario_name: "Monthly Rent Increase (+₹3,000)" } },
  { label: "Save +₹5,000/mo", params: { one_time_purchase: 0, monthly_income_change: 0, income_change_percent: 0, additional_monthly_expense: 0, additional_monthly_savings: 5000, new_monthly_emi: 0, duration_months: 6, scenario_name: "Extra ₹5,000 Monthly Savings" } },
  { label: "New ₹20,000 EMI", params: { one_time_purchase: 0, monthly_income_change: 0, income_change_percent: 0, additional_monthly_expense: 0, additional_monthly_savings: 0, new_monthly_emi: 20000, duration_months: 12, scenario_name: "New ₹20,000 Monthly EMI" } },
  { label: "Income -10%", params: { one_time_purchase: 0, monthly_income_change: 0, income_change_percent: -10, additional_monthly_expense: 0, additional_monthly_savings: 0, new_monthly_emi: 0, duration_months: 6, scenario_name: "10% Income Drop Stress Test" } },
];

export const SimulatorPage: React.FC = () => {
  const [params, setParams] = useState(PRESETS[0].params);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const runSim = async (p = params) => {
    setLoading(true);
    try {
      const { data } = await api.post("/simulator/run", p);
      setResult(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { runSim(params); }, []);

  const applyPreset = (p: typeof params) => {
    setParams(p);
    runSim(p);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">What-If Financial Simulator</h1>
        <p className="text-xs text-slate-500">Test real financial decisions against your actual historical cash flow via our backend engine</p>
      </div>

      <div className="flex flex-wrap gap-2">
        {PRESETS.map((pr) => (
          <Button key={pr.label} variant="outline" size="sm" onClick={() => applyPreset(pr.params)}>
            <Sparkles className="w-3.5 h-3.5 text-teal-600" /> {pr.label}
          </Button>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <Card className="p-5 space-y-4">
          <h2 className="text-sm font-semibold flex items-center gap-2"><Sliders className="w-4 h-4 text-teal-600" /> Scenario Controls</h2>

          {[
            { key: "one_time_purchase", label: "One-Time Purchase (₹)", step: 1000 },
            { key: "additional_monthly_expense", label: "Additional Monthly Expense (₹)", step: 500 },
            { key: "additional_monthly_savings", label: "Additional Monthly Savings (₹)", step: 500 },
            { key: "new_monthly_emi", label: "New Monthly EMI (₹)", step: 1000 },
            { key: "monthly_income_change", label: "Monthly Income Change (₹)", step: 1000 },
            { key: "income_change_percent", label: "Income Change (%)", step: 5 },
            { key: "duration_months", label: "Duration (Months)", step: 1 },
          ].map((f) => (
            <div key={f.key}>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">{f.label}</label>
              <input
                type="number"
                step={f.step}
                value={(params as any)[f.key]}
                onChange={(e) => setParams({ ...params, [f.key]: Number(e.target.value) })}
                className="w-full px-3 py-1.5 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950"
              />
            </div>
          ))}

          <Button onClick={() => runSim(params)} disabled={loading} className="w-full">
            {loading ? "Calculating..." : "Run Backend Simulation"}
          </Button>
        </Card>

        <div className="lg:col-span-2 space-y-5">
          {result && (
            <>
              <Card className="p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-bold">{result.scenario_name}</h2>
                  <Badge variant={result.verdict === "Comfortable" ? "success" : result.verdict === "High Risk" ? "danger" : "warning"}>
                    {result.verdict}
                  </Badge>
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-300">{result.summary}</p>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2">
                  <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60">
                    <p className="text-[11px] text-slate-500">Baseline Ending Balance</p>
                    <p className="text-lg font-bold">{formatINR(result.baseline.ending_balance)}</p>
                  </div>
                  <div className="p-3 rounded-lg bg-teal-50/70 dark:bg-teal-950/40">
                    <p className="text-[11px] text-teal-700 dark:text-teal-300">Modified Ending Balance</p>
                    <p className="text-lg font-bold">{formatINR(result.modified.ending_balance)}</p>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60">
                    <p className="text-[11px] text-slate-500">Net Balance Impact</p>
                    <p className={`text-lg font-bold ${result.impact.ending_balance_diff >= 0 ? "text-emerald-600" : "text-rose-600"}`}>
                      {formatINR(result.impact.ending_balance_diff, true)}
                    </p>
                  </div>
                </div>

                {result.risks?.length > 0 && (
                  <div className="p-3 rounded-lg bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-xs space-y-1">
                    <p className="font-semibold flex items-center gap-1.5 text-amber-800 dark:text-amber-300">
                      <AlertTriangle className="w-3.5 h-3.5" /> Potential Financial Risks
                    </p>
                    {result.risks.map((r: string, i: number) => <p key={i} className="text-amber-800 dark:text-amber-200">• {r}</p>)}
                  </div>
                )}
              </Card>

              <Card>
                <CardHeader><h3 className="text-sm font-semibold">Baseline vs Modified Balance Trajectory</h3></CardHeader>
                <CardContent className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={result.timeline}>
                      <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.15} />
                      <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                      <YAxis tickFormatter={(v) => `₹${(v / 1000).toFixed(0)}k`} tick={{ fontSize: 11 }} />
                      <Tooltip formatter={(val: number) => formatINR(val)} />
                      <Legend wrapperStyle={{ fontSize: 12 }} />
                      <Line type="monotone" dataKey="baseline_balance" name="Baseline Balance" stroke="#64748b" strokeDasharray="5 5" strokeWidth={2} />
                      <Line type="monotone" dataKey="modified_balance" name="Simulated Balance" stroke="#0d9488" strokeWidth={2.5} />
                    </LineChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
