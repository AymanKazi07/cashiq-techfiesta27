import React, { useEffect, useState } from "react";
import { Shield, Save, XCircle, Sun, Moon } from "lucide-react";
import { api } from "@/services/api";
import { useTheme } from "@/contexts/ThemeContext";
import { formatDateIN } from "@/utils/format";
import { Badge, Button, Card, PageLoader } from "@/components/ui/Primitives";

export const SettingsPage: React.FC = () => {
  const { theme, toggleTheme } = useTheme();
  const [profileData, setProfileData] = useState<any>(null);
  const [consents, setConsents] = useState<any[]>([]);
  const [retentionNotice, setRetentionNotice] = useState("");
  const [form, setForm] = useState({ full_name: "", mobile_number: "", occupation: "", city: "", monthly_savings_goal: 25000, monthly_budget_limit: 65000 });
  const [savedMsg, setSavedMsg] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const [p, c] = await Promise.all([api.get("/users/profile"), api.get("/consents")]);
      setProfileData(p.data);
      setForm({
        full_name: p.data.user.full_name,
        mobile_number: p.data.user.mobile_number,
        occupation: p.data.profile.occupation,
        city: p.data.profile.city,
        monthly_savings_goal: p.data.profile.monthly_savings_goal,
        monthly_budget_limit: p.data.profile.monthly_budget_limit,
      });
      setConsents(c.data.history || []);
      setRetentionNotice(c.data.retention_notice || "");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.put("/users/profile", form);
    setSavedMsg("Profile and financial targets saved.");
    setTimeout(() => setSavedMsg(""), 3000);
  };

  const revokeConsent = async (id: number) => {
    if (!window.confirm("Revoke Account Aggregator consent for this institution?")) return;
    await api.post(`/consents/${id}/revoke`);
    load();
  };

  if (loading) return <PageLoader />;

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings & User Control</h1>
        <p className="text-xs text-slate-500">Manage profile, budget thresholds, theme, and Account Aggregator consents</p>
      </div>

      {savedMsg && <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 text-xs">{savedMsg}</div>}

      <Card className="p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold">Personal Profile & Financial Targets</h2>
          <Button variant="outline" size="sm" onClick={toggleTheme}>
            {theme === "dark" ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
            {theme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode"}
          </Button>
        </div>

        <form onSubmit={saveProfile} className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
          <div>
            <label className="block font-medium mb-1">Full Name</label>
            <input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950" />
          </div>
          <div>
            <label className="block font-medium mb-1">Mobile Number</label>
            <input value={form.mobile_number} onChange={(e) => setForm({ ...form, mobile_number: e.target.value })} className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950" />
          </div>
          <div>
            <label className="block font-medium mb-1">Occupation</label>
            <input value={form.occupation} onChange={(e) => setForm({ ...form, occupation: e.target.value })} className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950" />
          </div>
          <div>
            <label className="block font-medium mb-1">City</label>
            <input value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950" />
          </div>
          <div>
            <label className="block font-medium mb-1">Monthly Budget Limit (₹)</label>
            <input type="number" value={form.monthly_budget_limit} onChange={(e) => setForm({ ...form, monthly_budget_limit: Number(e.target.value) })} className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950" />
          </div>
          <div>
            <label className="block font-medium mb-1">Monthly Savings Goal (₹)</label>
            <input type="number" value={form.monthly_savings_goal} onChange={(e) => setForm({ ...form, monthly_savings_goal: Number(e.target.value) })} className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950" />
          </div>
          <div className="sm:col-span-2 flex items-center justify-between pt-2">
            <span className="text-slate-500">
              PAN Status: <strong>{profileData?.onboarding_status?.pan_verified ? `Verified (${profileData.onboarding_status.pan_masked})` : "Not Verified"}</strong>
            </span>
            <Button type="submit" size="sm"><Save className="w-3.5 h-3.5" /> Save Changes</Button>
          </div>
        </form>
      </Card>

      <Card className="p-5 space-y-4">
        <div className="flex items-center gap-2">
          <Shield className="w-4 h-4 text-teal-600" />
          <h2 className="text-sm font-semibold">Account Aggregator Consent Management</h2>
        </div>
        <p className="text-xs text-slate-500">{retentionNotice}</p>

        <div className="divide-y divide-slate-100 dark:divide-slate-800">
          {consents.map((c) => (
            <div key={c.id} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
              <div>
                <p className="font-semibold">{c.institution_name} <span className="font-mono text-[11px] text-slate-400">({c.consent_handle})</span></p>
                <p className="text-slate-500">Valid until: {formatDateIN(c.valid_until)} · Frequency: {c.frequency}</p>
              </div>
              <div className="flex items-center gap-2">
                <Badge variant={c.status === "ACTIVE" ? "success" : c.status === "REVOKED" ? "danger" : "warning"}>{c.status}</Badge>
                {c.status === "ACTIVE" && (
                  <Button variant="outline" size="sm" onClick={() => revokeConsent(c.id)}>
                    <XCircle className="w-3.5 h-3.5 text-rose-600" /> Revoke
                  </Button>
                )}
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
};
