import React, { useEffect, useState } from "react";
import { Repeat, CalendarClock } from "lucide-react";
import { api } from "@/services/api";
import { formatDateIN, formatINR } from "@/utils/format";
import { Badge, Card, PageLoader } from "@/components/ui/Primitives";

export const RecurringPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/recurring").then(({ data }) => setData(data)).finally(() => setLoading(false));
  }, []);

  if (loading) return <PageLoader />;

  const items = data?.items || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Recurring Payments & Subscriptions</h1>
        <p className="text-xs text-slate-500">Automatically detected from merchant patterns, amount similarity, and payment cadence</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-4">
          <p className="text-xs text-slate-500">Total Monthly Recurring</p>
          <p className="text-xl font-bold mt-1">{formatINR(data?.monthly_recurring_total)}</p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-slate-500">Confirmed Obligations</p>
          <p className="text-xl font-bold mt-1 text-teal-600">{formatINR(data?.confirmed_obligations_total)}</p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-slate-500">EMIs & Rent</p>
          <p className="text-xl font-bold mt-1">{formatINR(data?.emi_rent_total)}</p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-slate-500">Active Subscriptions</p>
          <p className="text-xl font-bold mt-1 text-amber-600">{formatINR(data?.subscription_total)}</p>
        </Card>
      </div>

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="px-4 py-3 font-medium">Merchant</th>
                <th className="px-4 py-3 font-medium">Type & Category</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Frequency</th>
                <th className="px-4 py-3 font-medium">Last Paid</th>
                <th className="px-4 py-3 font-medium">Next Est. Due</th>
                <th className="px-4 py-3 font-medium text-right">Avg Amount</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {items.map((item: any, idx: number) => (
                <tr key={idx} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                  <td className="px-4 py-3 font-semibold flex items-center gap-2">
                    <Repeat className="w-3.5 h-3.5 text-teal-600" /> {item.merchant}
                  </td>
                  <td className="px-4 py-3">{item.payment_kind} · <span className="text-slate-500">{item.category}</span></td>
                  <td className="px-4 py-3">
                    <Badge variant={item.is_confirmed_obligation ? "success" : "warning"}>
                      {item.status_label}
                    </Badge>
                  </td>
                  <td className="px-4 py-3">{item.frequency} ({item.occurrences}x)</td>
                  <td className="px-4 py-3 text-slate-500">{formatDateIN(item.last_payment_date)}</td>
                  <td className="px-4 py-3 font-medium flex items-center gap-1.5">
                    <CalendarClock className="w-3.5 h-3.5 text-slate-400" /> {formatDateIN(item.next_estimated_date)}
                  </td>
                  <td className="px-4 py-3 text-right font-semibold">{formatINR(item.average_amount)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
