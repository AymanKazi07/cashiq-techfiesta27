import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { GoogleLogin } from "@react-oauth/google";
import { ShieldCheck, Sparkles, ArrowRight, Lock, Mail } from "lucide-react";
import { api } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { Button, Card } from "@/components/ui/Primitives";

export const LoginPage: React.FC = () => {
  const { setSession } = useAuth();
  const navigate = useNavigate();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [googleConfigured, setGoogleConfigured] = useState(false);

  useEffect(() => {
    api.get("/auth/config").then(({ data }) => {
      setGoogleConfigured(Boolean(data.google_oauth_configured));
    }).catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const { data } = await api.post("/auth/login", { identifier, password });
      setSession(data.access_token, data.user, data.demo_mode);
      navigate(data.user.onboarding_completed ? "/overview" : "/onboarding");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Login failed. Check your credentials.");
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async () => {
    setError("");
    setLoading(true);
    try {
      const { data } = await api.post("/auth/demo-login");
      setSession(data.access_token, data.user, true);
      navigate("/overview");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Unable to start demo session.");
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleSuccess = async (credential?: string) => {
    setError("");
    setLoading(true);
    try {
      const { data } = await api.post("/auth/google", {
        id_token: credential,
        demo_email: credential ? undefined : "google.user@cashiq.in",
        demo_name: credential ? undefined : "Google User",
      });
      setSession(data.access_token, data.user, data.demo_mode);
      navigate(data.user.onboarding_completed ? "/overview" : "/onboarding");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Google Sign-In failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-navy-950 p-4">
      <div className="w-full max-w-md space-y-6">
        <div>
          <Link
            to="/"
            className="inline-flex items-center text-sm font-medium text-slate-500 hover:text-emerald-600 dark:text-slate-400 dark:hover:text-emerald-400 transition-colors"
          >
            ← Back to Home
          </Link>
        </div>
        <div className="text-center">
          <div className="flex justify-center">
            <img
              src="/Light_Mode.png"
              alt="CashIQ — Plan • Track • Grow"
              className="block dark:hidden h-12 w-auto object-contain mix-blend-multiply"
            />
            <img
              src="/Dark_Mode.png"
              alt="CashIQ — Plan • Track • Grow"
              className="hidden dark:block h-12 w-auto object-contain rounded-lg"
            />
          </div>
          <h1 className="mt-4 text-2xl font-bold tracking-tight">Sign in to CashIQ</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            AI-Powered Personal Financial Copilot for India (INR)
          </p>
        </div>

        <Card className="p-6 space-y-5">
          {error && (
            <div className="p-3 rounded-lg bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-xs">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                Email Address or Mobile Number
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  required
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="you@example.com or 9876543210"
                  className="w-full pl-9 pr-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 focus:ring-2 focus:ring-teal-500/40 focus:outline-none"
                />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="text-xs font-medium text-slate-700 dark:text-slate-300">Password</label>
                <Link to="/forgot-password" className="text-xs text-teal-600 hover:underline">Forgot password?</Link>
              </div>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-9 pr-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 focus:ring-2 focus:ring-teal-500/40 focus:outline-none"
                />
              </div>
            </div>

            <Button type="submit" disabled={loading} className="w-full">
              {loading ? "Signing in..." : "Sign In"} <ArrowRight className="w-4 h-4" />
            </Button>
          </form>

          <div className="relative">
            <div className="absolute inset-0 flex items-center"><span className="w-full border-t border-slate-200 dark:border-slate-800" /></div>
            <div className="relative flex justify-center text-xs"><span className="bg-white dark:bg-navy-900 px-2 text-slate-500">or continue with</span></div>
          </div>

          <div className="space-y-2.5">
            {googleConfigured ? (
              <div className="flex justify-center">
                <GoogleLogin
                  onSuccess={(res) => handleGoogleSuccess(res.credential)}
                  onError={() => setError("Google Sign-In was cancelled or failed.")}
                  width="360"
                />
              </div>
            ) : (
              <Button variant="outline" type="button" onClick={() => handleGoogleSuccess(undefined)} disabled={loading} className="w-full">
                <svg className="w-4 h-4" viewBox="0 0 24 24"><path fill="#4285F4" d="M23.745 12.27c0-.79-.07-1.54-.19-2.27h-11.3v4.51h6.47c-.29 1.48-1.14 2.73-2.4 3.58v3h3.86c2.26-2.09 3.56-5.17 3.56-8.82z"/><path fill="#34A853" d="M12.255 24c3.24 0 5.95-1.08 7.93-2.91l-3.86-3c-1.08.72-2.45 1.16-4.07 1.16-3.13 0-5.78-2.11-6.73-4.96h-3.98v3.09C3.515 21.3 7.565 24 12.255 24z"/><path fill="#FBBC05" d="M5.525 14.29c-.25-.72-.38-1.49-.38-2.29s.14-1.57.38-2.29V6.62h-3.98a11.86 11.86 0 000 10.76l3.98-3.09z"/><path fill="#EA4335" d="M12.255 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C18.205 1.19 15.495 0 12.255 0c-4.69 0-8.74 2.7-10.71 6.62l3.98 3.09c.95-2.85 3.6-4.96 6.73-4.96z"/></svg>
                Continue with Google (Demo OAuth)
              </Button>
            )}

            <Button variant="secondary" type="button" onClick={handleDemoLogin} disabled={loading} className="w-full">
              <Sparkles className="w-4 h-4 text-teal-400" /> One-Click Judge Demo Login (Aarav Sharma)
            </Button>
          </div>

          <p className="text-center text-xs text-slate-500">
            New to CashIQ?{" "}
            <Link to="/register" className="text-teal-600 font-medium hover:underline">Create an account</Link>
          </p>
        </Card>

        <p className="text-center text-[11px] text-slate-500 flex items-center justify-center gap-1.5">
          <ShieldCheck className="w-3.5 h-3.5 text-teal-600" /> Consent-based Account Aggregator architecture · Demo credentials: demo@cashiq.in / Demo@1234
        </p>
      </div>
    </div>
  );
};
