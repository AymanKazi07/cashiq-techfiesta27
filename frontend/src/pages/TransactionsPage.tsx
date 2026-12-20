import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Search, ArrowUpDown, Tag } from "lucide-react";
import { api } from "@/services/api";
import { formatDateIN, formatINR } from "@/utils/format";
import { Badge, Button, Card, PageLoader } from "@/components/ui/Primitives";

export const TransactionsPage: React.FC = () => {
  const [params] = useSearchParams();
  const [txns, setTxns] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [page, setPage] = useState(1);
  const [accounts, setAccounts] = useState<any[]>([]);
  const [categories, setCategories] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState("");
  const [bankId, setBankId] = useState(params.get("bank_account_id") || "");
  const [category, setCategory] = useState(params.get("category") || "");
  const [txnType, setTxnType] = useState("");
  const [sortBy, setSortBy] = useState<"date" | "amount">("date");
  const [sortOrder, setSortOrder] = useState<"desc" | "asc">("desc");
  const [editingId, setEditingId] = useState<number | null>(null);

  useEffect(() => {
    Promise.all([api.get("/accounts"), api.get("/transactions/categories")]).then(([a, c]) => {
      setAccounts(a.data.accounts || []);
      setCategories(c.data.categories || []);
    });
  }, []);

  const loadTxns = async () => {
    setLoading(true);
    try {
      const qs = new URLSearchParams({
        page: String(page),
        page_size: "18",
        sort_by: sortBy,
        sort_order: sortOrder,
      });
      if (search) qs.set("search", search);
      if (bankId) qs.set("bank_account_id", bankId);
      if (category) qs.set("category", category);
      if (txnType) qs.set("txn_type", txnType);
      const { data } = await api.get(`/transactions?${qs.toString()}`);
      setTxns(data.items || []);
      setTotal(data.total || 0);
      setTotalPages(data.total_pages || 1);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadTxns(); }, [page, bankId, category, txnType, sortBy, sortOrder]);

  const updateCategory = async (txnId: number, newCat: string) => {
    await api.patch(`/transactions/${txnId}/category`, { category: newCat, apply_to_similar: true });
    setEditingId(null);
    loadTxns();
  };

  const handleSortChange = (val: string) => {
    const [sb, so] = val.split("-") as ["date" | "amount", "desc" | "asc"];
    setSortBy(sb);
    setSortOrder(so);
    setPage(1);
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Transactions</h1>
        <p className="text-xs text-slate-500">{total} records · Click any category badge to recategorize and teach CashIQ your preferences</p>
      </div>

      {/* Filters */}
      <Card className="p-4 flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && (setPage(1), loadTxns())}
            placeholder="Search merchant or description..."
            className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950"
          />
        </div>
        <select value={bankId} onChange={(e) => { setBankId(e.target.value); setPage(1); }} className="px-3 py-2 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950">
          <option value="">All Banks</option>
          {accounts.map((a) => <option key={a.id} value={a.id}>{a.bank_name} ({a.masked_account_number})</option>)}
        </select>
        <select value={category} onChange={(e) => { setCategory(e.target.value); setPage(1); }} className="px-3 py-2 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950">
          <option value="">All Categories</option>
          {categories.map((c) => <option key={c.name} value={c.name}>{c.name}</option>)}
        </select>
        <select value={txnType} onChange={(e) => { setTxnType(e.target.value); setPage(1); }} className="px-3 py-2 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950">
          <option value="">All Types</option>
          <option value="CREDIT">Credit (Income)</option>
          <option value="DEBIT">Debit (Expense)</option>
        </select>
        <select
          value={`${sortBy}-${sortOrder}`}
          onChange={(e) => handleSortChange(e.target.value)}
          className="px-3 py-2 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 font-medium"
        >
          <option value="date-desc">Sort: Date (Newest First)</option>
          <option value="date-asc">Sort: Date (Oldest First)</option>
          <option value="amount-desc">Sort: Amount (Highest First)</option>
          <option value="amount-asc">Sort: Amount (Lowest First)</option>
        </select>
        <Button size="sm" onClick={() => { setPage(1); loadTxns(); }}>Apply</Button>
      </Card>

      <Card className="overflow-hidden">
        {loading ? (
          <PageLoader />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="px-4 py-3 font-medium">Date</th>
                  <th className="px-4 py-3 font-medium">Merchant & Description</th>
                  <th className="px-4 py-3 font-medium">Bank Account</th>
                  <th className="px-4 py-3 font-medium">Category</th>
                  <th className="px-4 py-3 font-medium">Method</th>
                  <th className="px-4 py-3 font-medium text-right">Amount</th>
                  <th className="px-4 py-3 font-medium text-right">Balance After</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {txns.map((t) => (
                  <tr key={t.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-3 whitespace-nowrap text-slate-500">{formatDateIN(t.txn_date)}</td>
                    <td className="px-4 py-3">
                      <p className="font-semibold text-slate-900 dark:text-slate-100">{t.merchant}</p>
                      <p className="text-[11px] text-slate-500 truncate max-w-xs">{t.description}</p>
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">{t.bank_name}</td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      {editingId === t.id ? (
                        <select
                          autoFocus
                          defaultValue={t.category}
                          onBlur={() => setEditingId(null)}
                          onChange={(e) => updateCategory(t.id, e.target.value)}
                          className="px-2 py-1 text-xs rounded border border-teal-500 bg-white dark:bg-navy-950"
                        >
                          {categories.map((c) => <option key={c.name} value={c.name}>{c.name}</option>)}
                        </select>
                      ) : (
                        <button onClick={() => setEditingId(t.id)} title="Click to recategorize">
                          <Badge variant={t.is_transfer ? "muted" : t.txn_type === "CREDIT" ? "success" : "default"}>
                            <Tag className="w-3 h-3 mr-1" /> {t.category}
                          </Badge>
                        </button>
                      )}
                    </td>
                    <td className="px-4 py-3 text-slate-500">{t.payment_method}</td>
                    <td className={`px-4 py-3 text-right font-semibold whitespace-nowrap ${t.is_transfer ? "text-slate-500" : t.txn_type === "CREDIT" ? "text-emerald-600" : "text-slate-900 dark:text-slate-100"}`}>
                      {t.is_transfer ? "⇄ " : t.txn_type === "CREDIT" ? "+" : "-"}{formatINR(t.amount)}
                    </td>
                    <td className="px-4 py-3 text-right text-slate-500 whitespace-nowrap">{formatINR(t.balance_after)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="px-4 py-3 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs">
          <span className="text-slate-500">Page {page} of {totalPages}</span>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</Button>
            <Button variant="outline" size="sm" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>Next</Button>
          </div>
        </div>
      </Card>
    </div>
  );
};
