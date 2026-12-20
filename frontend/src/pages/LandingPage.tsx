import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BarChart3,
  Bot,
  CalendarClock,
  CheckCircle2,
  FileSpreadsheet,
  Github,
  HeartPulse,
  Lock,
  Mail,
  MapPin,
  MessageSquare,
  Moon,
  Phone,
  Repeat,
  Send,
  ShieldCheck,
  Sliders,
  Sparkles,
  Sun,
  TrendingUp,
  User,
} from "lucide-react";
import { api, publicApi } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useTheme } from "@/contexts/ThemeContext";

const SECTION_IDS = ["home", "features", "how-it-works", "about", "feedback", "contact"] as const;
type SectionId = (typeof SECTION_IDS)[number];

const NAV_LINKS: { id: SectionId; label: string; href: string }[] = [
  { id: "home", label: "Home", href: "#home" },
  { id: "features", label: "Features", href: "#features" },
  { id: "how-it-works", label: "How It Works", href: "#how-it-works" },
  { id: "about", label: "About Us", href: "#about" },
  { id: "feedback", label: "Feedback", href: "#feedback" },
  { id: "contact", label: "Contact Us", href: "#contact" },
];

const FEATURES = [
  {
    icon: FileSpreadsheet,
    title: "Setu Account Aggregator & PDF/CSV/XLSX Statement Upload",
    description:
      "Unify Indian bank accounts via a Setu AA-compatible consent flow or upload PDF, CSV, and Excel statements directly with instant parsing.",
  },
  {
    icon: BarChart3,
    title: "Hybrid ML Categorization & Exact Reconciliation",
    description:
      "Combines rule-based patterns with a Scikit-learn Naive Bayes classifier, excludes internal self-transfers, and learns from your edits.",
  },
  {
    icon: Repeat,
    title: "Recurring Bills, EMIs & SIP Radar",
    description:
      "Automatically detects monthly and weekly debits—rent, EMIs, SIPs, utilities, and subscriptions—with confidence scores and upcoming due dates.",
  },
  {
    icon: TrendingUp,
    title: "30/60/90-Day Ridge Cash-Flow Forecaster",
    description:
      "Blends historical baselines with Scikit-learn Ridge trend modeling to project ending balances and confidence bands across 30, 60, and 90 days.",
  },
  {
    icon: HeartPulse,
    title: "6-Factor Financial Health Score (0–100)",
    description:
      "Transparent scoring across Savings Rate, Expense-to-Income, Debt & EMI Burden, Recurring Commitments, Income Consistency, and Emergency Fund.",
  },
  {
    icon: Bot,
    title: "What-If Decision Simulator & Grounded Read-Only Copilot",
    description:
      "Test big purchases or new EMIs before committing, and ask the read-only AI Copilot questions backed by real database calculations.",
  },
];

const STEPS = [
  {
    step: "01",
    title: "Verify PAN & Connect Setu AA or Upload Statement",
    description:
      "Approve a Setu Account Aggregator consent or drop in your PDF, CSV, or XLSX bank statement. Everything is formatted for Indian personal finance (INR ₹, DD MMM YYYY).",
  },
  {
    step: "02",
    title: "ML Categorizes & Reconciles Every Transaction",
    description:
      "CashIQ extracts dates, narrations, debits, credits, and balances, filters out self-transfers, and classifies spending with user-trainable rules.",
  },
  {
    step: "03",
    title: "Forecast Balances, Simulate Decisions & Ask Copilot",
    description:
      "Explore your 0–100 Health Score, 30/60/90-day projections, What-If affordability checks, and grounded Copilot insights.",
  },
];

export const LandingPage: React.FC = () => {
  const navigate = useNavigate();
  const { setSession } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [activeSection, setActiveSection] = useState<SectionId>("home");
  const [demoLoading, setDemoLoading] = useState(false);
  const [demoError, setDemoError] = useState<string | null>(null);

  // Feedback / Error Report state
  const [feedbackType, setFeedbackType] = useState<"feedback" | "error">("feedback");
  const [fbName, setFbName] = useState("");
  const [fbEmail, setFbEmail] = useState("");
  const [fbMessage, setFbMessage] = useState("");
  const [fbSubmitting, setFbSubmitting] = useState(false);
  const [fbSuccess, setFbSuccess] = useState<string | null>(null);
  const [fbError, setFbError] = useState<string | null>(null);

  // Contact Us state
  const [contactName, setContactName] = useState("");
  const [contactNumber, setContactNumber] = useState("");
  const [contactEmail, setContactEmail] = useState("");
  const [inquiryType, setInquiryType] = useState("General Inquiry");
  const [contactMessage, setContactMessage] = useState("");
  const [contactSubmitting, setContactSubmitting] = useState(false);
  const [contactSuccess, setContactSuccess] = useState<string | null>(null);
  const [contactError, setContactError] = useState<string | null>(null);

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio);
        if (visible.length > 0) {
          const id = visible[0].target.id as SectionId;
          if (SECTION_IDS.includes(id)) {
            setActiveSection(id);
          }
        }
      },
      { rootMargin: "-25% 0px -55% 0px", threshold: [0.1, 0.25, 0.5] }
    );

    SECTION_IDS.forEach((id) => {
      const el = document.getElementById(id);
      if (el) observer.observe(el);
    });

    return () => observer.disconnect();
  }, []);

  const handleLaunchDemo = async () => {
    setDemoError(null);
    setDemoLoading(true);
    try {
      const { data } = await api.post("/auth/demo-login");
      setSession(data.access_token, data.user, true);
      navigate("/overview");
    } catch (err: any) {
      setDemoError(err?.response?.data?.detail || "Unable to start demo session. Please ensure the backend is running.");
    } finally {
      setDemoLoading(false);
    }
  };

  const handleFeedbackSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFbError(null);
    setFbSuccess(null);
    setFbSubmitting(true);
    try {
      const { data } = await publicApi.submitFeedback({
        type: feedbackType,
        name: fbName,
        email: fbEmail,
        message: fbMessage,
      });
      setFbSuccess(data.message);
      setFbName("");
      setFbEmail("");
      setFbMessage("");
    } catch (err: any) {
      setFbError(err?.response?.data?.detail || "Please check your inputs and try again.");
    } finally {
      setFbSubmitting(false);
    }
  };

  const handleContactSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setContactError(null);
    setContactSuccess(null);
    setContactSubmitting(true);
    try {
      const { data } = await publicApi.submitContact({
        name: contactName,
        contact_number: contactNumber,
        email: contactEmail,
        inquiry_type: inquiryType,
        message: contactMessage,
      });
      setContactSuccess(data.message);
      setContactName("");
      setContactNumber("");
      setContactEmail("");
      setInquiryType("General Inquiry");
      setContactMessage("");
    } catch (err: any) {
      setContactError(err?.response?.data?.detail || "Please fill in all required fields.");
    } finally {
      setContactSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100 scroll-smooth">
      {/* Sticky Top Navbar (h-20 / 80px) */}
      <header className="sticky top-0 z-50 h-20 border-b border-slate-200/80 dark:border-slate-800/80 bg-white/90 dark:bg-slate-950/90 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-full flex items-center justify-between gap-4">
          <a href="#home" className="shrink-0 flex items-center">
            <img
              src="/Light_Mode.png"
              alt="CashIQ — Plan • Track • Grow"
              className="block dark:hidden h-14 w-auto object-contain mix-blend-multiply"
            />
            <img
              src="/Dark_Mode.png"
              alt="CashIQ — Plan • Track • Grow"
              className="hidden dark:block h-14 w-auto object-contain rounded-lg"
            />
          </a>

          <nav className="hidden lg:flex items-center gap-6 text-base font-medium h-full">
            {NAV_LINKS.map((item) => {
              const isActive = activeSection === item.id;
              return (
                <a
                  key={item.id}
                  href={item.href}
                  className={`h-full inline-flex items-center px-1 transition-colors ${
                    isActive
                      ? "border-b-2 border-emerald-500 text-emerald-600 dark:text-emerald-400 font-semibold"
                      : "border-b-2 border-transparent text-slate-600 dark:text-slate-300 hover:text-emerald-600 dark:hover:text-emerald-400"
                  }`}
                >
                  {item.label}
                </a>
              );
            })}
          </nav>

          <div className="flex items-center gap-2.5">
            <button
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            >
              {theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            <Link
              to="/login"
              className="px-4 py-2 rounded-lg text-sm font-medium border border-slate-200 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            >
              Sign In
            </Link>
            <Link
              to="/register"
              className="px-4 py-2 rounded-lg text-sm font-semibold bg-emerald-600 hover:bg-emerald-500 text-white shadow-sm shadow-emerald-600/25 transition-all"
            >
              Sign Up
            </Link>
          </div>
        </div>
      </header>

      {/* Full-Viewport Hero Section */}
      <section
        id="home"
        className="relative overflow-hidden min-h-[calc(100vh-5rem)] flex flex-col justify-center scroll-mt-20 py-16"
      >
        {/* Subtle Rising Candlestick Chart Accent */}
        <svg
          aria-hidden="true"
          viewBox="0 0 800 520"
          fill="none"
          className="pointer-events-none select-none absolute inset-y-0 right-0 w-full lg:w-3/5 h-full z-0 opacity-20 dark:opacity-25"
          preserveAspectRatio="xMidYMid slice"
        >
          <defs>
            <linearGradient id="cashiqCandleGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#10b981" stopOpacity="0.85" />
              <stop offset="100%" stopColor="#10b981" stopOpacity="0.1" />
            </linearGradient>
          </defs>
          {/* Rising Trend Line */}
          <path
            d="M 40 440 L 140 390 L 240 410 L 340 315 L 440 335 L 550 215 L 660 230 L 760 105"
            stroke="#10b981"
            strokeWidth="3"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          {/* Candlesticks */}
          {[
            { x: 110, wickTop: 350, wickBot: 430, bodyY: 368, bodyH: 42 },
            { x: 185, wickTop: 330, wickBot: 410, bodyY: 348, bodyH: 38 },
            { x: 260, wickTop: 345, wickBot: 420, bodyY: 365, bodyH: 35 },
            { x: 335, wickTop: 265, wickBot: 350, bodyY: 282, bodyH: 48 },
            { x: 410, wickTop: 280, wickBot: 365, bodyY: 298, bodyH: 44 },
            { x: 485, wickTop: 215, wickBot: 310, bodyY: 235, bodyH: 52 },
            { x: 560, wickTop: 165, wickBot: 260, bodyY: 185, bodyH: 55 },
            { x: 635, wickTop: 175, wickBot: 265, bodyY: 192, bodyH: 48 },
            { x: 710, wickTop: 95, wickBot: 195, bodyY: 115, bodyH: 58 },
          ].map((c, idx) => (
            <g key={idx}>
              <line x1={c.x + 9} y1={c.wickTop} x2={c.x + 9} y2={c.wickBot} stroke="#10b981" strokeWidth="2" />
              <rect x={c.x} y={c.bodyY} width="18" height={c.bodyH} rx="3" fill="url(#cashiqCandleGrad)" />
            </g>
          ))}
        </svg>

        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-12 gap-12 items-center w-full">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800 dark:bg-emerald-950/70 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800/70">
              <Sparkles className="w-3.5 h-3.5" />
              AI-Powered Personal Financial Health &amp; Cash-Flow Copilot · INR (₹)
            </div>

            <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-slate-900 dark:text-white leading-tight">
              Stop Guessing Where Your Money Goes. Plan, Track, and Grow Every Rupee.
            </h1>

            <p className="text-lg text-slate-600 dark:text-slate-300 max-w-2xl leading-relaxed">
              Unify Indian bank accounts via Setu Account Aggregator consent or upload PDF, CSV, and Excel statements
              directly. CashIQ categorizes spending with ML, tracks recurring EMIs and SIPs, forecasts 30/60/90-day
              cash flows, and answers money questions grounded in your real transactions.
            </p>

            <div className="space-y-3 pt-2">
              <div className="flex flex-wrap items-center gap-4">
                <Link
                  to="/register"
                  className="px-6 py-3.5 rounded-xl text-base font-semibold bg-emerald-600 hover:bg-emerald-500 text-white shadow-lg shadow-emerald-600/25 transition-all flex items-center gap-2"
                >
                  Get Started — Sign Up
                  <ArrowRight className="w-4 h-4" />
                </Link>
                <Link
                  to="/login"
                  className="px-6 py-3.5 rounded-xl text-base font-semibold border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                >
                  Sign In
                </Link>
              </div>
              <div>
                <button
                  type="button"
                  onClick={handleLaunchDemo}
                  disabled={demoLoading}
                  className="text-sm font-medium text-emerald-700 dark:text-emerald-400 hover:underline disabled:opacity-60"
                >
                  {demoLoading ? "Launching Live Sample Demo..." : "Want to explore first? Launch Live Sample Demo →"}
                </button>
                {demoError && (
                  <p className="mt-2 text-xs text-rose-600 dark:text-rose-400">{demoError}</p>
                )}
              </div>
            </div>
          </div>

          {/* Right-Side Preview Card */}
          <div className="lg:col-span-5">
            <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white/95 dark:bg-slate-900/95 backdrop-blur-sm p-6 shadow-xl shadow-slate-900/5 dark:shadow-black/40 space-y-5">
              <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-4">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-emerald-600 dark:text-emerald-400">
                    CASHIQ ENGINE OVERVIEW
                  </p>
                  <p className="text-sm text-slate-500 dark:text-slate-400">Statement-Anchored Intelligence</p>
                </div>
                <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300">
                  Live Grounded
                </span>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="rounded-xl bg-slate-50 dark:bg-slate-800/60 p-4 border border-slate-200/70 dark:border-slate-700/60">
                  <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400 mb-1">
                    <Activity className="w-4 h-4 text-emerald-500" />
                    Financial Health Score
                  </div>
                  <p className="text-2xl font-bold text-slate-900 dark:text-white">78 / 100</p>
                  <p className="text-xs text-emerald-600 dark:text-emerald-400 mt-1">6 weighted factors</p>
                </div>

                <div className="rounded-xl bg-slate-50 dark:bg-slate-800/60 p-4 border border-slate-200/70 dark:border-slate-700/60">
                  <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400 mb-1">
                    <TrendingUp className="w-4 h-4 text-teal-500" />
                    90-Day Forecast
                  </div>
                  <p className="text-2xl font-bold text-emerald-600 dark:text-emerald-400">+₹1,98,953</p>
                  <div className="flex items-center justify-between mt-1">
                    <span className="text-xs text-teal-600 dark:text-teal-400">Ridge trend model</span>
                    <svg viewBox="0 0 64 20" className="w-12 h-4 text-emerald-500" fill="none">
                      <path
                        d="M2 16 L16 12 L28 14 L42 7 L52 9 L62 2"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    </svg>
                  </div>
                </div>
              </div>

              <div className="rounded-xl bg-slate-50 dark:bg-slate-800/60 p-4 border border-slate-200/70 dark:border-slate-700/60 space-y-2.5">
                <div className="flex items-center justify-between text-xs font-semibold text-slate-500 dark:text-slate-400">
                  <span className="flex items-center gap-1.5">
                    <CalendarClock className="w-4 h-4 text-emerald-500" />
                    Detected Recurring Obligations
                  </span>
                  <span>Monthly</span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-slate-700 dark:text-slate-200">Monthly House Rent</span>
                  <span className="font-semibold text-slate-900 dark:text-white">₹19,500</span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-slate-700 dark:text-slate-200">Car Loan EMI</span>
                  <span className="font-semibold text-slate-900 dark:text-white">₹11,200</span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-slate-700 dark:text-slate-200">Groww Flexi Cap SIP</span>
                  <span className="font-semibold text-emerald-600 dark:text-emerald-400">₹10,000</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section
        id="features"
        className="min-h-[calc(100vh-5rem)] flex flex-col justify-center scroll-mt-20 py-16 bg-white dark:bg-slate-900/50 border-y border-slate-200/70 dark:border-slate-800/70"
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 w-full">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <h2 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              Everything Built Into CashIQ
            </h2>
            <p className="mt-3 text-slate-600 dark:text-slate-300">
              From raw bank statements to grounded, actionable personal finance intelligence.
            </p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {FEATURES.map((f) => {
              const Icon = f.icon;
              return (
                <div
                  key={f.title}
                  className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900 p-6 hover:border-emerald-500/50 transition-colors"
                >
                  <div className="w-11 h-11 rounded-xl bg-emerald-100 dark:bg-emerald-950 text-emerald-600 dark:text-emerald-400 flex items-center justify-center mb-4">
                    <Icon className="w-5 h-5" />
                  </div>
                  <h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-2">{f.title}</h3>
                  <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{f.description}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* How It Works Section */}
      <section
        id="how-it-works"
        className="min-h-[calc(100vh-5rem)] flex flex-col justify-center scroll-mt-20 py-16"
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 w-full">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <h2 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">How It Works</h2>
            <p className="mt-3 text-slate-600 dark:text-slate-300">
              Three steps from scattered statements to confident financial decisions.
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-8">
            {STEPS.map((s) => (
              <div
                key={s.step}
                className="relative rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-sm"
              >
                <span className="inline-block text-xs font-bold tracking-widest uppercase px-3 py-1 rounded-full bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 mb-4">
                  Step {s.step}
                </span>
                <h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-2">{s.title}</h3>
                <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{s.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* About Us Section (Product-Focused, Zero Personal Names) */}
      <section
        id="about"
        className="min-h-[calc(100vh-5rem)] flex flex-col justify-center scroll-mt-20 py-16 bg-white dark:bg-slate-900/50 border-y border-slate-200/70 dark:border-slate-800/70"
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 w-full space-y-12">
          <div className="grid lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-7 space-y-5">
              <h2 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">About CashIQ</h2>
              <p className="text-lg font-medium text-emerald-700 dark:text-emerald-400">
                Built to bring clarity, discipline, and foresight to Indian personal finance.
              </p>
              <p className="text-slate-600 dark:text-slate-300 leading-relaxed">
                Managing money across multiple Indian bank accounts, daily UPI payments, monthly EMIs, and recurring
                SIPs often leaves individuals guessing their true monthly surplus. Standard expense trackers either stop
                at basic pie charts or require invasive SMS permissions.
              </p>
              <p className="text-slate-600 dark:text-slate-300 leading-relaxed">
                CashIQ turns raw bank statements and Setu Account Aggregator feeds into reconciled cash-flow
                intelligence—combining ML categorization, a transparent 0–100 Financial Health Score, 30/60/90-day
                Ridge balance forecasts, a What-If decision simulator, and a read-only AI Copilot grounded strictly in
                verified ledger data (<span className="font-semibold">INR ₹</span>,{" "}
                <span className="font-semibold">DD MMM YYYY</span>).
              </p>
              <div className="flex flex-wrap gap-2.5 pt-1">
                <span className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-100 text-emerald-800 dark:bg-emerald-950/70 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800/70">
                  INR (₹) Native
                </span>
                <span className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-100 text-emerald-800 dark:bg-emerald-950/70 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800/70">
                  Read-Only by Design
                </span>
                <span className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-100 text-emerald-800 dark:bg-emerald-950/70 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800/70">
                  Grounded ML &amp; Forecasting
                </span>
              </div>
            </div>

            <div className="lg:col-span-5">
              <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900 p-6 space-y-3.5">
                <h3 className="font-semibold text-slate-900 dark:text-white flex items-center gap-2">
                  <ShieldCheck className="w-5 h-5 text-emerald-500" />
                  Read-Only Privacy &amp; Security Guarantees
                </h3>
                <ul className="space-y-3 text-sm text-slate-600 dark:text-slate-300">
                  <li className="flex items-start gap-2.5">
                    <Lock className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                    <span>
                      Masked PAN verification (<code className="font-mono">AB***12**F</code>) stored via one-way keyed
                      HMAC-SHA256 hashing.
                    </span>
                  </li>
                  <li className="flex items-start gap-2.5">
                    <Lock className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                    <span>
                      Zero banking passwords or OTPs stored—consent-driven Account Aggregator &amp; local file parsing
                      (PDF, CSV, XLSX).
                    </span>
                  </li>
                  <li className="flex items-start gap-2.5">
                    <Sliders className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                    <span>
                      Grounded, non-custodial Copilot executing verified read-only analytical tools with zero
                      hallucinated figures.
                    </span>
                  </li>
                  <li className="flex items-start gap-2.5">
                    <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                    <span>
                      Deterministic reconciliation separating internal self-transfers and SIPs from living expenses.
                    </span>
                  </li>
                </ul>
              </div>
            </div>
          </div>

          <div className="grid md:grid-cols-3 gap-6">
            <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900 p-6">
              <h3 className="text-base font-semibold text-slate-900 dark:text-white mb-2">The Problem We Solve</h3>
              <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                Eliminates spreadsheet fatigue and blind spots across fragmented UPI debits, credit-card bills, loan
                EMIs, and investments.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900 p-6">
              <h3 className="text-base font-semibold text-slate-900 dark:text-white mb-2">Forward-Looking Clarity</h3>
              <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                Moves beyond backward-looking spend logs to project 30, 60, and 90-day balances and test affordability
                before you commit.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900 p-6">
              <h3 className="text-base font-semibold text-slate-900 dark:text-white mb-2">
                Zero Cross-Selling or Ads
              </h3>
              <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                Built purely as an analytical personal finance copilot—no loan spam, no credit-card pushes, and no
                selling of user transaction data.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Feedback & Error Report Section */}
      <section
        id="feedback"
        className="min-h-[calc(100vh-5rem)] flex flex-col justify-center scroll-mt-20 py-16"
      >
        <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 w-full">
          <div className="text-center mb-8">
            <h2 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              Feedback &amp; Error Reports
            </h2>
            <p className="mt-2 text-slate-600 dark:text-slate-300">
              Share product feedback or report an issue—your submission is logged directly for our team.
            </p>
          </div>

          <form
            onSubmit={handleFeedbackSubmit}
            className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 sm:p-8 shadow-sm space-y-5"
          >
            <div className="grid sm:grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setFeedbackType("feedback")}
                className={`p-4 rounded-xl border text-left transition-all flex items-start gap-3 ${
                  feedbackType === "feedback"
                    ? "border-emerald-500 bg-emerald-50/70 dark:bg-emerald-950/40"
                    : "border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700"
                }`}
              >
                <MessageSquare className="w-5 h-5 text-emerald-600 dark:text-emerald-400 shrink-0 mt-0.5" />
                <div>
                  <div className="font-semibold text-sm text-slate-900 dark:text-white">Give Feedback</div>
                  <div className="text-xs text-slate-500 dark:text-slate-400">Suggestions, UX ideas, or feature requests</div>
                </div>
              </button>

              <button
                type="button"
                onClick={() => setFeedbackType("error")}
                className={`p-4 rounded-xl border text-left transition-all flex items-start gap-3 ${
                  feedbackType === "error"
                    ? "border-amber-500 bg-amber-50/70 dark:bg-amber-950/40"
                    : "border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700"
                }`}
              >
                <AlertTriangle className="w-5 h-5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
                <div>
                  <div className="font-semibold text-sm text-slate-900 dark:text-white">Report an Error</div>
                  <div className="text-xs text-slate-500 dark:text-slate-400">Bugs, parsing issues, or unexpected behavior</div>
                </div>
              </button>
            </div>

            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1.5">Your Name</label>
                <input
                  type="text"
                  required
                  value={fbName}
                  onChange={(e) => setFbName(e.target.value)}
                  placeholder="Enter your name"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1.5">Email Address</label>
                <input
                  type="email"
                  required
                  value={fbEmail}
                  onChange={(e) => setFbEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1.5">
                {feedbackType === "feedback" ? "Message" : "Error Details"}
              </label>
              <textarea
                required
                rows={4}
                value={fbMessage}
                onChange={(e) => setFbMessage(e.target.value)}
                placeholder={
                  feedbackType === "feedback"
                    ? "Tell us what you liked or what we can improve..."
                    : "Describe what happened and steps to reproduce..."
                }
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>

            {fbSuccess && (
              <div className="flex items-center gap-2 p-3.5 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300 text-sm">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>{fbSuccess}</span>
              </div>
            )}
            {fbError && (
              <div className="p-3.5 rounded-xl bg-red-50 dark:bg-red-950/60 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-sm">
                {fbError}
              </div>
            )}

            <button
              type="submit"
              disabled={fbSubmitting}
              className="w-full sm:w-auto px-6 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold transition-colors disabled:opacity-60 flex items-center justify-center gap-2"
            >
              <Send className="w-4 h-4" />
              {fbSubmitting ? "Submitting..." : feedbackType === "feedback" ? "Submit Feedback" : "Submit Error Report"}
            </button>
          </form>
        </div>
      </section>

      {/* Contact Us Section */}
      <section
        id="contact"
        className="min-h-[calc(100vh-5rem)] flex flex-col justify-center scroll-mt-20 py-16 bg-white dark:bg-slate-900/50 border-t border-slate-200/70 dark:border-slate-800/70"
      >
        <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 w-full">
          <div className="text-center mb-8">
            <h2 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">Contact Us</h2>
            <p className="mt-2 text-slate-600 dark:text-slate-300">
              Questions about CashIQ, demos, or collaboration? Reach out below.
            </p>
          </div>

          <form
            onSubmit={handleContactSubmit}
            className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 sm:p-8 shadow-sm space-y-5"
          >
            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1.5 flex items-center gap-1.5">
                  <User className="w-3.5 h-3.5 text-slate-400" /> Full Name
                </label>
                <input
                  type="text"
                  required
                  value={contactName}
                  onChange={(e) => setContactName(e.target.value)}
                  placeholder="Your full name"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1.5 flex items-center gap-1.5">
                  <Phone className="w-3.5 h-3.5 text-slate-400" /> Contact Number
                </label>
                <input
                  type="tel"
                  required
                  value={contactNumber}
                  onChange={(e) => setContactNumber(e.target.value)}
                  placeholder="+91 98765 43210"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
              </div>
            </div>

            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1.5 flex items-center gap-1.5">
                  <Mail className="w-3.5 h-3.5 text-slate-400" /> Email Address
                </label>
                <input
                  type="email"
                  required
                  value={contactEmail}
                  onChange={(e) => setContactEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1.5">Inquiry Type</label>
                <select
                  value={inquiryType}
                  onChange={(e) => setInquiryType(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
                >
                  <option value="General Inquiry">General Inquiry</option>
                  <option value="Hackathon / Demo Query">Hackathon / Demo Query</option>
                  <option value="Collaboration">Collaboration</option>
                  <option value="Support">Support</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1.5">Message / Essential Details</label>
              <textarea
                required
                rows={4}
                value={contactMessage}
                onChange={(e) => setContactMessage(e.target.value)}
                placeholder="How can we help you?"
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>

            {contactSuccess && (
              <div className="flex items-center gap-2 p-3.5 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300 text-sm">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>{contactSuccess}</span>
              </div>
            )}
            {contactError && (
              <div className="p-3.5 rounded-xl bg-red-50 dark:bg-red-950/60 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-sm">
                {contactError}
              </div>
            )}

            <button
              type="submit"
              disabled={contactSubmitting}
              className="w-full sm:w-auto px-6 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold transition-colors disabled:opacity-60 flex items-center justify-center gap-2"
            >
              <Send className="w-4 h-4" />
              {contactSubmitting ? "Sending..." : "Send Message"}
            </button>
          </form>
        </div>
      </section>

      {/* 4-Column Website Footer */}
      <footer className="bg-slate-100/70 dark:bg-slate-950 border-t border-slate-200 dark:border-slate-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-10 py-14 border-t border-transparent">
            {/* Column 1: Brand */}
            <div className="space-y-4">
              <div className="inline-flex items-center">
                <img
                  src="/Light_Mode.png"
                  alt="CashIQ — Plan • Track • Grow"
                  className="block dark:hidden h-16 w-auto object-contain mix-blend-multiply"
                />
                <img
                  src="/Dark_Mode.png"
                  alt="CashIQ — Plan • Track • Grow"
                  className="hidden dark:block h-16 w-auto object-contain rounded-lg"
                />
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                AI-powered personal financial health and cash-flow copilot built for Indian personal finance (INR ₹).
              </p>
            </div>

            {/* Column 2: Navigation */}
            <div>
              <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-900 dark:text-white mb-4">
                Navigation
              </h3>
              <ul className="space-y-2.5 text-sm text-slate-600 dark:text-slate-400">
                {NAV_LINKS.map((item) => (
                  <li key={item.id}>
                    <a href={item.href} className="hover:text-emerald-600 dark:hover:text-emerald-400 transition-colors">
                      {item.label}
                    </a>
                  </li>
                ))}
              </ul>
            </div>

            {/* Column 3: Core Modules */}
            <div>
              <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-900 dark:text-white mb-4">
                Core Modules
              </h3>
              <ul className="space-y-2.5 text-sm text-slate-600 dark:text-slate-400">
                <li>PDF &amp; CSV Statement Upload</li>
                <li>Recurring EMIs &amp; SIP Radar</li>
                <li>30/60/90-Day Forecast</li>
                <li>0–100 Health Score</li>
                <li>What-If Simulator &amp; Copilot</li>
              </ul>
            </div>

            {/* Column 4: Account & Project */}
            <div>
              <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-900 dark:text-white mb-4">
                Account &amp; Project
              </h3>
              <ul className="space-y-2.5 text-sm text-slate-600 dark:text-slate-400">
                <li>
                  <Link to="/register" className="hover:text-emerald-600 dark:hover:text-emerald-400 transition-colors">
                    Create Account
                  </Link>
                </li>
                <li>
                  <Link to="/login" className="hover:text-emerald-600 dark:hover:text-emerald-400 transition-colors">
                    Sign In
                  </Link>
                </li>
                <li>
                  <a
                    href="https://github.com/AymanKazi07/CashIQ"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 hover:text-emerald-600 dark:hover:text-emerald-400 transition-colors"
                  >
                    <Github className="w-4 h-4" />
                    GitHub Repository
                  </a>
                </li>
                <li className="inline-flex items-center gap-1.5 text-slate-500 dark:text-slate-400">
                  <MapPin className="w-4 h-4 shrink-0" />
                  Pune, Maharashtra, India
                </li>
              </ul>
            </div>
          </div>

          <div className="border-t border-slate-200 dark:border-slate-800 py-6 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-500 dark:text-slate-400">
            <span>© 2026 CashIQ. All rights reserved.</span>
            <span>Read-Only Analytics · Masked PAN Privacy · INR (₹)</span>
          </div>
        </div>
      </footer>
    </div>
  );
};
