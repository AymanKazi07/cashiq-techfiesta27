import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { FileUp, FileSpreadsheet, FileText, CheckCircle2, AlertTriangle, Download, ArrowRight } from "lucide-react";
import { api } from "@/services/api";
import { formatDateIN, formatINR } from "@/utils/format";
import { Badge, Button, Card } from "@/components/ui/Primitives";

export const StatementUploadPage: React.FC = () => {
  const navigate = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [nickname, setNickname] = useState("");
  const [replaceExisting, setReplaceExisting] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<any>(null);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError("Please select a .pdf, .csv, or .xlsx bank statement file.");
      return;
    }
    setUploading(true);
    setError("");
    setResult(null);

    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("account_nickname", nickname);
      formData.append("replace_existing_data", String(replaceExisting));

      const { data } = await api.post("/statements/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setResult(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Failed to parse and import bank statement.");
    } finally {
      setUploading(false);
    }
  };

  const downloadSample = async () => {
    const res = await api.get("/statements/sample-csv", { responseType: "blob" });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement("a");
    a.href = url;
    a.download = "sample_hdfc_bank_statement.csv";
    a.click();
    window.URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Upload Bank Statement (PDF / CSV / Excel)</h1>
          <p className="text-xs text-slate-500">
            Import an actual Indian bank account statement (HDFC, SBI, ICICI, Axis, BoB, Kotak, etc.) to run CashIQ analytics on your real transactions
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={downloadSample}>
          <Download className="w-4 h-4" /> Sample Bank CSV
        </Button>
      </div>

      {error && (
        <div className="p-3.5 rounded-lg bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-xs flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" /> <span>{error}</span>
        </div>
      )}

      <Card className="p-6">
        <form onSubmit={handleUpload} className="space-y-5">
          <div className="border-2 border-dashed border-slate-300 dark:border-slate-700 rounded-xl p-8 text-center hover:border-teal-500 transition-colors">
            <FileUp className="w-10 h-10 text-teal-600 mx-auto mb-3" />
            <p className="text-sm font-semibold">
              {file ? file.name : "Choose a Bank Statement (.pdf, .csv, .xlsx)"}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Supports standard tabular bank PDFs & CSV exports with Date, Narration/Particulars, Withdrawal/Debit, Deposit/Credit, and Balance columns (max 15 MB)
            </p>
            <input
              type="file"
              accept=".pdf,.csv,.xlsx,.xls"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="mt-4 text-xs file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-teal-600 file:text-white hover:file:bg-teal-700 cursor-pointer"
            />
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1">Account Nickname (Optional)</label>
              <input
                value={nickname}
                onChange={(e) => setNickname(e.target.value)}
                placeholder="e.g. HDFC Primary Salary Account"
                className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950"
              />
            </div>

            <div className="flex items-center pt-5">
              <label className="flex items-start gap-2.5 text-xs text-slate-600 dark:text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={replaceExisting}
                  onChange={(e) => setReplaceExisting(e.target.checked)}
                  className="mt-0.5 rounded border-slate-300"
                />
                <span>
                  <strong>Analyze ONLY this statement</strong> (replace existing demo/previous accounts so dashboard, health score, forecast, and Copilot reflect strictly this file)
                </span>
              </label>
            </div>
          </div>

          <div className="flex items-center justify-between pt-2">
            <div className="flex items-center gap-3 text-xs text-slate-500">
              <span className="inline-flex items-center gap-1"><FileText className="w-3.5 h-3.5 text-rose-500" /> Bank PDF</span>
              <span className="inline-flex items-center gap-1"><FileSpreadsheet className="w-3.5 h-3.5 text-emerald-600" /> CSV / XLSX</span>
            </div>
            <Button type="submit" disabled={uploading || !file}>
              {uploading ? "Parsing & Analyzing Statement..." : "Upload & Analyze Statement"}
            </Button>
          </div>
        </form>
      </Card>

      {result && (
        <Card className="p-6 space-y-5 border-emerald-200 dark:border-emerald-800">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <CheckCircle2 className="w-6 h-6 text-emerald-600 shrink-0" />
              <div>
                <h2 className="text-base font-bold">Statement Imported & Analyzed</h2>
                <p className="text-xs text-slate-500">
                  {result.account.bank_name} · {result.summary.total_transactions} transactions ({formatDateIN(result.summary.date_from)} → {formatDateIN(result.summary.date_to)})
                </p>
              </div>
            </div>
            <Button onClick={() => navigate("/")}>
              View Full Dashboard Analysis <ArrowRight className="w-4 h-4" />
            </Button>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60">
              <p className="text-slate-500">Total Credited</p>
              <p className="text-base font-bold text-emerald-600 mt-0.5">{formatINR(result.summary.total_credited)}</p>
            </div>
            <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60">
              <p className="text-slate-500">Total Debited</p>
              <p className="text-base font-bold text-rose-600 mt-0.5">{formatINR(result.summary.total_debited)}</p>
            </div>
            <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60">
              <p className="text-slate-500">Closing Balance</p>
              <p className="text-base font-bold mt-0.5">{formatINR(result.account.closing_balance)}</p>
            </div>
            <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60">
              <p className="text-slate-500">Entries Parsed</p>
              <p className="text-base font-bold mt-0.5">{result.summary.total_transactions}</p>
            </div>
          </div>

          <div className="overflow-x-auto">
            <p className="text-xs font-semibold mb-2">Parsed Transaction Preview (Auto-Categorized)</p>
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500">
                <tr>
                  <th className="px-3 py-2">Date</th>
                  <th className="px-3 py-2">Narration / Merchant</th>
                  <th className="px-3 py-2">Category</th>
                  <th className="px-3 py-2 text-right">Amount</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {(result.preview || []).map((t: any, idx: number) => (
                  <tr key={idx}>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-500">{formatDateIN(t.txn_date)}</td>
                    <td className="px-3 py-2">
                      <p className="font-medium">{t.merchant}</p>
                      <p className="text-[11px] text-slate-500 truncate max-w-md">{t.description}</p>
                    </td>
                    <td className="px-3 py-2"><Badge variant={t.txn_type === "CREDIT" ? "success" : "default"}>{t.category}</Badge></td>
                    <td className={`px-3 py-2 text-right font-semibold ${t.txn_type === "CREDIT" ? "text-emerald-600" : ""}`}>
                      {t.txn_type === "CREDIT" ? "+" : "-"}{formatINR(t.amount)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
};
