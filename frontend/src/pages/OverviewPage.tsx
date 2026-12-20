import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid,
  PieChart, Pie, Cell, AreaChart, Area, Legend
} from "recharts";
import {
  Wallet, TrendingUp, TrendingDown, PiggyBank, Building2, AlertTriangle,
  CalendarClock, HeartPulse, Bot, ArrowUpRight, FileUp
} from "lucide-react";
import { api } from "@/services/api";
import { formatDateIN, formatINR } from "@/utils/format";
import { Badge, Button, Card, CardContent, CardHeader, PageLoader } from "@/components/ui/Primitives";

export const OverviewPage: React.FC = () => {
  const navigate = useNavigate();
  const [data, setData] = useState<any>(null);
  const [granularity, setGranularity] = useState<"weekly" | "monthly" | "yearly">("monthly");
  const [series, setSeries] = useState<any[]>([]);
  const [recentTxns, setRecentTxns] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get("/analytics/dashboard-summary"),
      api.get("/transactions?page=1&page_size=6"),
    ]).then(([dashRes, txnRes]) => {
      setData(dashRes.data);
      setSeries(dashRes.data.monthly_series || []);
      setRecentTxns(txnRes.data.items || []);
    }).finally(() => setLoading(false));
  }, []);

  const changeGranularity = async (g: "weekly" | "monthly" | "yearly") => {
    setGranularity(g);
    const { data: res } = await api.get(`/analytics/income-vs-expenses?granularity=${g}`);
    setSeries(res.series || []);
  };

  if (loading) return <PageLoader />;
  if (!data) return <div className="p-8 text-center text-sm text-slate-500">Unable to load dashboard data.</div>;

  const ov = data.overview;
  const cats = data.expense_breakdown?.categories || [];

  const kpis = [
    { label: "Total Available Balance", value: formatINR(ov.total_balance), sub: `${ov.linked_accounts_count} linked bank accounts`, icon: Wallet, accent: "text-teal-600" },
    { label: `Monthly Income (${ov.current_period_label})`, value: formatINR(ov.monthly_income), sub: `${ov.mom_income_change_pct >= 0 ? "+" : ""}${ov.mom_income_change_pct}% vs last month`, icon: TrendingUp, accent: "text-emerald-600" },
    { label: "Monthly Expenses", value: formatINR(ov.monthly_expenses), sub: `${ov.mom_expense_change_pct >= 0 ? "+" : ""}${ov.mom_expense_change_pct}% vs last month`, icon: TrendingDown, accent: "text-rose-600" },
    { label: "Net Savings & Rate", value: formatINR(ov.net_savings), sub: `${ov.savings_rate}% savings rate`, icon: PiggyBank, accent: "text-sky-600" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Financial Overview</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            {ov.statement_date_from && ov.statement_date_to ? `Statement Period: ${formatDateIN(ov.statement_date_from)} → ${formatDateIN(ov.statement_date_to)} · Total Credited: ${formatINR(ov.statement_total_credited)} · Total Debited: ${formatINR(ov.statement_total_debited)}` : `Unified view across ${ov.linked_accounts_count} accounts`}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => navigate("/health")}>
            <HeartPulse className="w-4 h-4 text-teal-600" /> Health Score: {data.health_score?.overall_score}/100
          </Button>
          <Button size="sm" onClick={() => navigate("/onboarding")}>
            <Building2 className="w-4 h-4" /> Add Bank / Statement
          </Button>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {kpis.map((k) => (
          <Card key={k.label} className="p-5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-500 dark:text-slate-400">{k.label}</span>
              <k.icon className={`w-4 h-4 ${k.accent}`} />
            </div>
            <p className="mt-2 text-2xl font-bold tracking-tight">{k.value}</p>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{k.sub}</p>
          </Card>
        ))}
      </div>

      {/* Charts Row 1: Income vs Expenses + Expense Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <Card className="lg:col-span-2">
          <CardHeader>
            <div>
              <h2 className="text-sm font-semibold">Income vs Expenses & Savings</h2>
              <p className="text-xs text-slate-500">Switch between weekly, monthly, and yearly aggregations</p>
            </div>
            <div className="flex rounded-lg border border-slate-200 dark:border-slate-700 overflow-hidden text-xs">
              {(["weekly", "monthly", "yearly"] as const).map((g) => (
                <button
                  key={g}
                  onClick={() => changeGranularity(g)}
                  className={`px-2.5 py-1 capitalize ${granularity === g ? "bg-teal-600 text-white" : "hover:bg-slate-100 dark:hover:bg-slate-800"}`}
                >
                  {g}
                </button>
              ))}
            </div>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={series}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.15} />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `₹${(v / 1000).toFixed(0)}k`} />
                <Tooltip formatter={(val: number) => formatINR(val)} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="income" name="Income" fill="#0d9488" radius={[4, 4, 0, 0]} />
                <Bar dataKey="expenses" name="Expenses" fill="#f43f5e" radius={[4, 4, 0, 0]} />
                <Bar dataKey="savings" name="Net Savings" fill="#0284c7" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div>
              <h2 className="text-sm font-semibold">Expense Breakdown</h2>
              <p className="text-xs text-slate-500">Click any category to filter transactions</p>
            </div>
          </CardHeader>
          <CardContent>
            <div className="h-48">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={cats}
                    dataKey="amount"
                    nameKey="category"
                    innerRadius={52}
                    outerRadius={80}
                    paddingAngle={2}
                    onClick={(entry) => navigate(`/transactions?category=${encodeURIComponent(entry.category)}`)}
                    className="cursor-pointer"
                  >
                    {cats.map((c: any) => <Cell key={c.category} fill={c.color} />)}
                  </Pie>
                  <Tooltip formatter={(val: number) => formatINR(val)} />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="space-y-1.5 mt-2 max-h-36 overflow-y-auto">
              {cats.slice(0, 6).map((c: any) => (
                <button
                  key={c.category}
                  onClick={() => navigate(`/transactions?category=${encodeURIComponent(c.category)}`)}
                  className="w-full flex items-center justify-between text-xs py-1 px-1.5 rounded hover:bg-slate-50 dark:hover:bg-slate-800"
                >
                  <span className="flex items-center gap-2">
                    <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: c.color }} />
                    {c.category}
                  </span>
                  <span className="font-medium">{formatINR(c.amount)} ({c.percentage}%)</span>
                </button>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Cash-Flow Trend + Upcoming Payments + Live Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <Card className="lg:col-span-2">
          <CardHeader>
            <h2 className="text-sm font-semibold">Historical Cash-Flow Trend</h2>
            <Button variant="ghost" size="sm" onClick={() => navigate("/forecast")}>
              View 90-Day Forecast <ArrowUpRight className="w-3.5 h-3.5" />
            </Button>
          </CardHeader>
          <CardContent className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.monthly_series || []}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.15} />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `₹${(v / 1000).toFixed(0)}k`} />
                <Tooltip formatter={(val: number) => formatINR(val)} />
                <Area type="monotone" dataKey="net_cashflow" name="Net Cash Flow" stroke="#0d9488" fill="#0d9488" fillOpacity={0.15} strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-500" />
              <h2 className="text-sm font-semibold">Live Financial Alerts</h2>
            </div>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {(data.alerts || []).length === 0 ? (
              <p className="text-xs text-slate-500">No active alerts right now.</p>
            ) : (
              data.alerts.map((a: any, idx: number) => (
                <div key={idx} className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-700 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold">{a.title}</span>
                    <Badge variant={a.severity === "critical" ? "danger" : a.severity === "warning" ? "warning" : "info"}>
                      {a.severity}
                    </Badge>
                  </div>
                  <p className="text-slate-600 dark:text-slate-400 mt-1">{a.message}</p>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      {/* Upcoming Payments + Recent Transactions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <CalendarClock className="w-4 h-4 text-teal-600" />
              <h2 className="text-sm font-semibold">Upcoming Recurring Payments (30 Days)</h2>
            </div>
            <Button variant="ghost" size="sm" onClick={() => navigate("/recurring")}>View all</Button>
          </CardHeader>
          <CardContent className="divide-y divide-slate-100 dark:divide-slate-800">
            {(data.upcoming_payments || []).map((u: any, i: number) => (
              <div key={i} className="py-2.5 flex items-center justify-between text-xs">
                <div>
                  <p className="font-semibold">{u.merchant}</p>
                  <p className="text-slate-500">{u.payment_kind} · Est. due {formatDateIN(u.next_estimated_date)}</p>
                </div>
                <span className="font-semibold">{formatINR(u.average_amount)}</span>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <h2 className="text-sm font-semibold">Recent Transactions</h2>
            <Button variant="ghost" size="sm" onClick={() => navigate("/transactions")}>View all</Button>
          </CardHeader>
          <CardContent className="divide-y divide-slate-100 dark:divide-slate-800">
            {recentTxns.map((t) => (
              <div key={t.id} className="py-2.5 flex items-center justify-between text-xs">
                <div className="min-w-0 pr-3">
                  <p className="font-semibold truncate">{t.merchant}</p>
                  <p className="text-slate-500">{formatDateIN(t.txn_date)} · {t.category} · {t.bank_name}</p>
                </div>
                <span className={`font-semibold shrink-0 ${t.is_transfer ? "text-slate-500" : t.txn_type === "CREDIT" ? "text-emerald-600" : "text-slate-900 dark:text-slate-100"}`}>
                  {t.txn_type === "CREDIT" ? "+" : "-"}{formatINR(t.amount)}
                </span>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      {/* Quick Copilot Banner */}
      <Card className="p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 bg-slate-900 text-white dark:bg-navy-800 border-slate-800">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-teal-600 flex items-center justify-center shrink-0">
            <Bot className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-semibold text-sm">Ask CashIQ Copilot about your finances</h3>
            <p className="text-xs text-slate-300">Try: "Can I afford a ₹15,000 purchase next month?" or "Where am I spending the most?"</p>
          </div>
        </div>
        <Button onClick={() => navigate("/copilot")}>Open AI Copilot</Button>
      </Card>
    </div>
  );
};
