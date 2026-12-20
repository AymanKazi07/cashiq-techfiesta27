import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Building2, RefreshCw, Trash2, Plus, ArrowRight } from "lucide-react";
import { api } from "@/services/api";
import { formatDateIN, formatINR } from "@/utils/format";
import { Badge, Button, Card, PageLoader } from "@/components/ui/Primitives";

export const AccountsPage: React.FC = () => {
  const navigate = useNavigate();
  const [accounts, setAccounts] = useState<any[]>([]);
  const [totalBalance, setTotalBalance] = useState(0);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/accounts");
      setAccounts(data.accounts || []);
      setTotalBalance(data.total_balance || 0);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const syncAccount = async (id: number) => {
    try {
      await api.post(`/accounts/${id}/sync`);
      setMessage("Account synchronized successfully.");
      load();
    } catch (err: any) {
      setMessage(err.response?.data?.detail || "Sync failed.");
    }
  };

  const disconnect = async (id: number, name: string) => {
    if (!window.confirm(`Disconnect ${name} and remove its synced transactions from CashIQ?`)) return;
    await api.delete(`/accounts/${id}`);
    setMessage(`${name} disconnected.`);
    load();
  };

  if (loading) return <PageLoader />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Linked Bank Accounts</h1>
          <p className="text-xs text-slate-500">Consolidated balance: <strong>{formatINR(totalBalance)}</strong> across {accounts.length} institutions</p>
        </div>
        <Button onClick={() => navigate("/onboarding")}><Plus className="w-4 h-4" /> Add Bank / Upload Statement</Button>
      </div>

      {message && <div className="p-3 rounded-lg bg-teal-50 dark:bg-teal-950/50 text-teal-800 dark:text-teal-300 text-xs">{message}</div>}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {accounts.map((a) => (
          <Card key={a.id} className="p-5 flex flex-col justify-between space-y-4">
            <div>
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-2.5">
                  <div className="w-9 h-9 rounded-lg text-white font-bold text-xs flex items-center justify-center" style={{ backgroundColor: a.logo_color }}>
                    {a.short_code}
                  </div>
                  <div>
                    <h3 className="font-semibold text-sm">{a.bank_name}</h3>
                    <p className="text-xs text-slate-500">{a.nickname}</p>
                  </div>
                </div>
                <Badge variant={a.consent_status === "ACTIVE" ? "success" : "warning"}>{a.consent_status}</Badge>
              </div>

              <div className="mt-4">
                <p className="text-xs text-slate-500">Available Balance</p>
                <p className="text-2xl font-bold mt-0.5">{formatINR(a.current_balance)}</p>
              </div>

              <div className="mt-3 grid grid-cols-2 gap-2 text-xs text-slate-500">
                <div>Account: <span className="font-mono text-slate-700 dark:text-slate-300">{a.masked_account_number}</span></div>
                <div>Type: {a.account_type}</div>
                <div>Transactions: {a.transaction_count}</div>
                <div>Synced: {formatDateIN(a.last_synced_at)}</div>
              </div>
            </div>

            <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between gap-2">
              <Button variant="ghost" size="sm" onClick={() => navigate(`/transactions?bank_account_id=${a.id}`)}>
                Transactions <ArrowRight className="w-3.5 h-3.5" />
              </Button>
              <div className="flex items-center gap-1">
                <Button variant="outline" size="sm" onClick={() => syncAccount(a.id)} title="Sync now">
                  <RefreshCw className="w-3.5 h-3.5" />
                </Button>
                <Button variant="ghost" size="sm" onClick={() => disconnect(a.id, a.nickname)} title="Disconnect">
                  <Trash2 className="w-3.5 h-3.5 text-rose-600" />
                </Button>
              </div>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
};
