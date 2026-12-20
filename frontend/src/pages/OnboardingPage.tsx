import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ShieldCheck, Building2, FileCheck2, KeyRound, CheckCircle2,
  AlertTriangle, ArrowRight, FileUp, Download
} from "lucide-react";
import { api } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { formatDateIN, formatINR } from "@/utils/format";
import { Badge, Button, Card } from "@/components/ui/Primitives";

export const OnboardingPage: React.FC = () => {
  const { refreshUser } = useAuth();
  const navigate = useNavigate();
  const [step, setStep] = useState<1 | 2 | 3 | 4>(1);
  const [connectMode, setConnectMode] = useState<"statement" | "aa">("statement");

  // PAN state
  const [pan, setPan] = useState("ABCDE1234F");
  const [panConsent, setPanConsent] = useState(false);
  const [panResult, setPanResult] = useState<any>(null);
  const [panLoading, setPanLoading] = useState(false);

  // Bank discovery & selection state
  const [banks, setBanks] = useState<any[]>([]);
  const [discoveryNotice, setDiscoveryNotice] = useState("");
  const [selectedBankIds, setSelectedBankIds] = useState<number[]>([]);

  // Statement upload state (inside bank connection flow)
  const [statementFile, setStatementFile] = useState<File | null>(null);
  const [accountNickname, setAccountNickname] = useState("");
  const [replaceExisting, setReplaceExisting] = useState(true);
  const [uploadReport, setUploadReport] = useState<any>(null);

  // AA consent state
  const [pendingConsents, setPendingConsents] = useState<any[]>([]);
  const [otpCode, setOtpCode] = useState("123456");
  const [syncSummary, setSyncSummary] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.get("/pan/status").then(({ data }) => {
      if (data.status === "verified") {
        setPanResult(data);
      }
    }).catch(() => {});
  }, []);

  const verifyPan = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setPanLoading(true);
    try {
      const { data } = await api.post("/pan/verify", { pan_number: pan.toUpperCase(), consent_given: panConsent });
      setPanResult(data);
      if (data.status === "failed") setError(data.failure_reason || "PAN verification failed.");
    } catch (err: any) {
      setError(err.response?.data?.detail || "PAN verification error.");
    } finally {
      setPanLoading(false);
    }
  };

  const loadBanks = async () => {
    setBusy(true);
    setError("");
    try {
      const { data } = await api.get("/banks/discover");
      const insts = data.institutions || [];
      setBanks(insts);
      if (insts.length > 0 && selectedBankIds.length === 0) {
        setSelectedBankIds([insts[0].id]);
      }
      setDiscoveryNotice(data.notice || "");
      setStep(2);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Bank discovery failed.");
    } finally {
      setBusy(false);
    }
  };

  const toggleBank = (id: number) => {
    if (connectMode === "statement") {
      setSelectedBankIds([id]);
    } else {
      setSelectedBankIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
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

  const handleStatementImport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!statementFile) {
      setError("Please select a .pdf, .csv, or .xlsx bank statement file.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const formData = new FormData();
      formData.append("file", statementFile);
      if (selectedBankIds[0]) {
        formData.append("bank_institution_id", String(selectedBankIds[0]));
      }
      formData.append("account_nickname", accountNickname);
      formData.append("replace_existing_data", String(replaceExisting));

      const { data } = await api.post("/statements/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setUploadReport(data);
      setSyncSummary([
        `Bank: ${data.account.bank_name} (${data.account.nickname})`,
        `Imported ${data.summary.total_transactions} transactions (${formatDateIN(data.summary.date_from)} → ${formatDateIN(data.summary.date_to)})`,
        `Total Credited: ${formatINR(data.summary.total_credited)} · Total Debited: ${formatINR(data.summary.total_debited)} · Closing Balance: ${formatINR(data.account.closing_balance)}`,
      ]);
      await refreshUser();
      setStep(4);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Could not parse bank statement file.");
    } finally {
      setBusy(false);
    }
  };

  const initiateConsents = async () => {
    if (selectedBankIds.length === 0) {
      setError("Select at least one bank to continue.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post("/consents/initiate", {
        institution_ids: selectedBankIds,
        fi_types: ["DEPOSIT"],
        duration_months: 6,
        frequency: "Daily",
      });
      setPendingConsents(data.consents || []);
      setStep(3);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Could not initiate consent.");
    } finally {
      setBusy(false);
    }
  };

  const approveAllConsents = async () => {
    setBusy(true);
    setError("");
    try {
      const messages: string[] = [];
      for (const c of pendingConsents) {
        const { data } = await api.post(`/consents/${c.id}/approve`, { otp_code: otpCode });
        messages.push(data.message);
      }
      setSyncSummary(messages);
      await refreshUser();
      setStep(4);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Consent approval failed.");
    } finally {
      setBusy(false);
    }
  };

  const rejectConsents = async () => {
    for (const c of pendingConsents) {
      await api.post(`/consents/${c.id}/reject`);
    }
    setPendingConsents([]);
    setStep(2);
  };

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-navy-950 py-10 px-4">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <Badge variant="info">Unified Bank Connection & Statement Analysis</Badge>
            <h1 className="text-2xl font-bold mt-2">Connect Your Bank Account</h1>
          </div>
          <div className="flex gap-2">
            {step === 1 && (
              <Button variant="outline" size="sm" onClick={loadBanks}>
                Skip PAN → Add Bank / Upload PDF
              </Button>
            )}
            <Button variant="ghost" size="sm" onClick={() => navigate("/overview")}>Back to Dashboard</Button>
          </div>
        </div>

        {/* Stepper */}
        <div className="grid grid-cols-4 gap-2">
          {[
            { n: 1, label: "PAN Verification" },
            { n: 2, label: "Select Bank & Method" },
            { n: 3, label: "Verify / Consent" },
            { n: 4, label: "Analytics Ready" },
          ].map((s) => (
            <div
              key={s.n}
              className={`p-3 rounded-lg border text-xs font-medium ${
                step >= s.n
                  ? "border-teal-600 bg-teal-50 dark:bg-teal-950/50 text-teal-800 dark:text-teal-300"
                  : "border-slate-200 dark:border-slate-800 bg-white dark:bg-navy-900 text-slate-500"
              }`}
            >
              Step {s.n}: {s.label}
            </div>
          ))}
        </div>

        {error && (
          <div className="p-3 rounded-lg bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-xs flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" /> {error}
          </div>
        )}

        {/* STEP 1: PAN Verification */}
        {step === 1 && (
          <Card className="p-6 space-y-4">
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="w-5 h-5 text-teal-600" />
              <h2 className="text-lg font-semibold">PAN Verification (Simulated)</h2>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400">
              Your PAN is validated, masked in the UI, and protected via keyed hashing in backend storage.
            </p>
            <form onSubmit={verifyPan} className="space-y-4">
              <div>
                <label className="block text-xs font-medium mb-1">PAN Number (Format: AAAAA9999A)</label>
                <input
                  value={pan}
                  onChange={(e) => setPan(e.target.value.toUpperCase())}
                  maxLength={10}
                  placeholder="ABCDE1234F"
                  className="w-full px-3 py-2 text-sm font-mono uppercase rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950"
                />
              </div>
              <label className="flex items-start gap-2.5 text-xs text-slate-600 dark:text-slate-400 cursor-pointer">
                <input type="checkbox" checked={panConsent} onChange={(e) => setPanConsent(e.target.checked)} className="mt-0.5 rounded border-slate-300" />
                <span>I explicitly consent to verify my PAN for CashIQ onboarding.</span>
              </label>
              <div className="flex flex-wrap gap-3">
                <Button type="submit" disabled={panLoading}>{panLoading ? "Verifying..." : "Verify PAN"}</Button>
                <Button type="button" variant="secondary" onClick={loadBanks}>
                  Continue to Bank Selection <ArrowRight className="w-4 h-4" />
                </Button>
              </div>
            </form>

            {panResult && (
              <div className={`p-4 rounded-lg border text-xs ${panResult.status === "verified" ? "bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-800" : "bg-rose-50 dark:bg-rose-950/40 border-rose-200"}`}>
                <p className="font-semibold">Status: {panResult.status.toUpperCase()} ({panResult.is_simulated ? "Simulated" : panResult.provider})</p>
                <p className="mt-1">Masked PAN: <span className="font-mono">{panResult.pan_masked}</span> · Ref: {panResult.reference_id || "—"}</p>
              </div>
            )}
          </Card>
        )}

        {/* STEP 2: Unified Bank Selection + Upload Statement File OR AA Consent */}
        {step === 2 && (
          <Card className="p-6 space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <Building2 className="w-5 h-5 text-teal-600" />
                <h2 className="text-lg font-semibold">Select Bank & Connection Method</h2>
              </div>
              <Button variant="outline" size="sm" onClick={downloadSample}>
                <Download className="w-3.5 h-3.5" /> Sample Bank CSV
              </Button>
            </div>

            {/* Bank Picker */}
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-2">
                1. Choose Your Bank Institution
              </label>
              <div className="grid sm:grid-cols-2 gap-3">
                {banks.map((b) => {
                  const selected = selectedBankIds.includes(b.id);
                  return (
                    <button
                      key={b.id}
                      type="button"
                      onClick={() => toggleBank(b.id)}
                      className={`p-3.5 rounded-xl border text-left transition-all ${
                        selected
                          ? "border-teal-600 bg-teal-50/70 dark:bg-teal-950/40 ring-1 ring-teal-600"
                          : "border-slate-200 dark:border-slate-800 hover:border-slate-400"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-sm">{b.name}</span>
                        <Badge variant={selected ? "success" : "muted"}>{selected ? "Selected" : b.short_code}</Badge>
                      </div>
                      <p className="text-[11px] text-slate-500 mt-1">
                        {b.sample_accounts?.[0]?.nickname}
                      </p>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Method Toggle: Upload Statement File vs Account Aggregator */}
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-2">
                2. How would you like to load transactions?
              </label>
              <div className="grid sm:grid-cols-2 gap-3">
                <button
                  type="button"
                  onClick={() => setConnectMode("statement")}
                  className={`p-3.5 rounded-xl border text-left ${
                    connectMode === "statement"
                      ? "border-teal-600 bg-teal-50/70 dark:bg-teal-950/40"
                      : "border-slate-200 dark:border-slate-800"
                  }`}
                >
                  <p className="text-sm font-semibold flex items-center gap-1.5">
                    <FileUp className="w-4 h-4 text-teal-600" /> Upload Bank Statement (PDF / CSV / XLSX)
                  </p>
                  <p className="text-[11px] text-slate-500 mt-1">
                    Analyze your uploaded statement exclusively across all charts, forecasts, health score & Copilot.
                  </p>
                </button>

                <button
                  type="button"
                  onClick={() => setConnectMode("aa")}
                  className={`p-3.5 rounded-xl border text-left ${
                    connectMode === "aa"
                      ? "border-teal-600 bg-teal-50/70 dark:bg-teal-950/40"
                      : "border-slate-200 dark:border-slate-800"
                  }`}
                >
                  <p className="text-sm font-semibold flex items-center gap-1.5">
                    <FileCheck2 className="w-4 h-4 text-sky-600" /> Account Aggregator Consent (Demo AA)
                  </p>
                  <p className="text-[11px] text-slate-500 mt-1">
                    Simulated Setu AA consent + OTP flow with 6-month synthetic bank transactions.
                  </p>
                </button>
              </div>
            </div>

            {connectMode === "statement" ? (
              <form onSubmit={handleStatementImport} className="space-y-4 pt-2 border-t border-slate-200 dark:border-slate-800">
                <div className="border-2 border-dashed border-slate-300 dark:border-slate-700 rounded-xl p-6 text-center hover:border-teal-500 transition-colors">
                  <FileUp className="w-8 h-8 text-teal-600 mx-auto mb-2" />
                  <p className="text-sm font-semibold">
                    {statementFile ? statementFile.name : "Select Bank Statement File (.pdf, .csv, .xlsx)"}
                  </p>
                  <p className="text-[11px] text-slate-500 mt-1">
                    Extracts salary credits, rent debits, EMIs, UPI/card spends, and closing balance automatically
                  </p>
                  <input
                    type="file"
                    accept=".pdf,.csv,.xlsx,.xls"
                    onChange={(e) => setStatementFile(e.target.files?.[0] || null)}
                    className="mt-3 text-xs file:mr-3 file:py-1.5 file:px-3.5 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-teal-600 file:text-white hover:file:bg-teal-700 cursor-pointer"
                  />
                </div>

                <div className="grid sm:grid-cols-2 gap-3 items-center">
                  <div>
                    <label className="block text-xs font-medium mb-1">Account Nickname (Optional)</label>
                    <input
                      value={accountNickname}
                      onChange={(e) => setAccountNickname(e.target.value)}
                      placeholder="e.g. Primary Salary Account"
                      className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950"
                    />
                  </div>
                  <label className="flex items-start gap-2 text-xs text-slate-600 dark:text-slate-300 pt-4 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={replaceExisting}
                      onChange={(e) => setReplaceExisting(e.target.checked)}
                      className="mt-0.5 rounded border-slate-300"
                    />
                    <span>Show <strong>ONLY this PDF/CSV data</strong> across all UI graphs, forecasts, health score & Copilot</span>
                  </label>
                </div>

                <div className="flex justify-end gap-3">
                  <Button type="button" variant="outline" onClick={() => setStep(1)}>Back</Button>
                  <Button type="submit" disabled={busy || !statementFile}>
                    {busy ? "Analyzing Statement..." : "Upload & Analyze Statement"} <ArrowRight className="w-4 h-4" />
                  </Button>
                </div>
              </form>
            ) : (
              <div className="space-y-3 pt-2 border-t border-slate-200 dark:border-slate-800">
                <p className="text-xs text-slate-500">{discoveryNotice}</p>
                <div className="flex justify-end gap-3">
                  <Button variant="outline" onClick={() => setStep(1)}>Back</Button>
                  <Button onClick={initiateConsents} disabled={busy || selectedBankIds.length === 0}>
                    Review AA Consent ({selectedBankIds.length} selected) <ArrowRight className="w-4 h-4" />
                  </Button>
                </div>
              </div>
            )}
          </Card>
        )}

        {/* STEP 3: AA Consent Screen + Simulated OTP */}
        {step === 3 && (
          <Card className="p-6 space-y-5">
            <div className="flex items-center gap-2.5">
              <FileCheck2 className="w-5 h-5 text-teal-600" />
              <h2 className="text-lg font-semibold">Account Aggregator Data Consent</h2>
            </div>
            <div className="space-y-3 text-xs">
              {pendingConsents.map((c) => (
                <div key={c.id} className="p-4 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 grid sm:grid-cols-2 gap-2">
                  <div><strong>Institution:</strong> {c.institution_name}</div>
                  <div><strong>FI Types:</strong> {c.fi_types?.join(", ")}</div>
                  <div><strong>Purpose:</strong> {c.purpose}</div>
                  <div><strong>Frequency:</strong> {c.frequency}</div>
                  <div><strong>Data Range:</strong> {c.data_range_from} → {c.data_range_to}</div>
                  <div><strong>Consent Handle:</strong> <span className="font-mono">{c.consent_handle}</span></div>
                </div>
              ))}
            </div>

            <div className="p-4 rounded-lg border border-teal-200 dark:border-teal-800 bg-teal-50/50 dark:bg-teal-950/30 space-y-2">
              <div className="flex items-center gap-2 text-xs font-semibold text-teal-800 dark:text-teal-300">
                <KeyRound className="w-4 h-4" /> Simulated Account Aggregator OTP Verification
              </div>
              <input
                value={otpCode}
                onChange={(e) => setOtpCode(e.target.value)}
                maxLength={6}
                className="w-44 px-3 py-1.5 text-sm font-mono tracking-widest rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950"
              />
            </div>

            <div className="flex justify-end gap-3">
              <Button variant="outline" onClick={rejectConsents}>Reject Consent</Button>
              <Button onClick={approveAllConsents} disabled={busy}>
                {busy ? "Syncing Transactions..." : "Approve Consent & Fetch Transactions"}
              </Button>
            </div>
          </Card>
        )}

        {/* STEP 4: Done */}
        {step === 4 && (
          <Card className="p-6 text-center space-y-4">
            <CheckCircle2 className="w-12 h-12 text-emerald-600 mx-auto" />
            <h2 className="text-xl font-bold">
              {uploadReport ? "Bank Statement Analyzed & Ready" : "Accounts Linked & Reconciled"}
            </h2>
            <div className="space-y-1 text-xs text-slate-600 dark:text-slate-400">
              {syncSummary.map((m, i) => <p key={i}>{m}</p>)}
            </div>
            <Button onClick={() => navigate("/overview")}>Open Full Dashboard & Predictions <ArrowRight className="w-4 h-4" /></Button>
          </Card>
        )}
      </div>
    </div>
  );
};
