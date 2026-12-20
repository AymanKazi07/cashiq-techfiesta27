import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, CheckCircle2, MailCheck } from "lucide-react";
import { api } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { Button, Card } from "@/components/ui/Primitives";

export const RegisterPage: React.FC = () => {
  const { setSession } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    mobile_number: "",
    password: "",
    confirm_password: "",
    otp_code: "",
  });
  const [otpSent, setOtpSent] = useState(false);
  const [otpMessage, setOtpMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const sendOtp = async () => {
    if (!form.email) {
      setError("Enter your email address first to receive a verification OTP.");
      return;
    }
    setError("");
    try {
      const { data } = await api.post("/auth/send-otp", { email: form.email });
      setOtpSent(true);
      setOtpMessage(data.message);
      if (data.demo_otp) {
        setForm((f) => ({ ...f, otp_code: data.demo_otp }));
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || "Could not send OTP.");
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (form.password !== form.confirm_password) {
      setError("Passwords do not match.");
      return;
    }
    setLoading(true);
    try {
      const payload: any = {
        full_name: form.full_name,
        email: form.email,
        mobile_number: form.mobile_number,
        password: form.password,
        confirm_password: form.confirm_password,
      };
      if (form.otp_code.trim().length === 6) {
        payload.otp_code = form.otp_code.trim();
      }
      const { data } = await api.post("/auth/register", payload);
      setSession(data.access_token, data.user, data.demo_mode);
      navigate("/onboarding");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Registration failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleSignUp = async () => {
    setLoading(true);
    try {
      const { data } = await api.post("/auth/google", {
        demo_email: form.email || "new.google.user@cashiq.in",
        demo_name: form.full_name || "Google New User",
      });
      setSession(data.access_token, data.user, data.demo_mode);
      navigate("/onboarding");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Google Sign-Up failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-navy-950 p-4">
      <div className="w-full max-w-md space-y-5">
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
          <h1 className="mt-3 text-2xl font-bold tracking-tight">Create your CashIQ account</h1>
          <p className="text-sm text-slate-500">Unified Indian personal finance & AI cash-flow intelligence</p>
        </div>

        <Card className="p-6 space-y-4">
          {error && <div className="p-3 rounded-lg bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-xs">{error}</div>}
          {otpMessage && (
            <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/50 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 text-xs flex items-start gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" /> <span>{otpMessage}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3.5">
            <div>
              <label className="block text-xs font-medium mb-1">Full Name</label>
              <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="Tejas Bhabad" className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950" />
            </div>

            <div>
              <label className="block text-xs font-medium mb-1">Email Address</label>
              <div className="flex gap-2">
                <input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="you@example.com" className="flex-1 px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950" />
                <Button type="button" variant="outline" size="sm" onClick={sendOtp}>
                  <MailCheck className="w-3.5 h-3.5" /> {otpSent ? "Resend OTP" : "Send OTP"}
                </Button>
              </div>
            </div>

            {otpSent && (
              <div>
                <label className="block text-xs font-medium mb-1">6-Digit Email OTP</label>
                <input maxLength={6} value={form.otp_code} onChange={(e) => setForm({ ...form, otp_code: e.target.value })} placeholder="Enter 6-digit code" className="w-full px-3 py-2 text-sm tracking-widest font-mono rounded-lg border border-teal-400 bg-white dark:bg-navy-950" />
              </div>
            )}

            <div>
              <label className="block text-xs font-medium mb-1">Mobile Number</label>
              <input required value={form.mobile_number} onChange={(e) => setForm({ ...form, mobile_number: e.target.value })} placeholder="+91 9876543210" className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950" />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium mb-1">Password</label>
                <input type="password" required minLength={6} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="Min 6 chars" className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950" />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Confirm Password</label>
                <input type="password" required minLength={6} value={form.confirm_password} onChange={(e) => setForm({ ...form, confirm_password: e.target.value })} placeholder="Repeat password" className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950" />
              </div>
            </div>

            <Button type="submit" disabled={loading} className="w-full">
              {loading ? "Creating account..." : "Create Account & Continue"} <ArrowRight className="w-4 h-4" />
            </Button>
          </form>

          <Button type="button" variant="outline" onClick={handleGoogleSignUp} disabled={loading} className="w-full">
            Sign up with Google (OAuth 2.0)
          </Button>

          <p className="text-center text-xs text-slate-500">
            Already have an account? <Link to="/login" className="text-teal-600 font-medium hover:underline">Sign in</Link>
          </p>
        </Card>
      </div>
    </div>
  );
};
