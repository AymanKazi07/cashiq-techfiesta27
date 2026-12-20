import React, { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  LayoutDashboard, Building2, FileUp, ArrowLeftRight, PieChart, Repeat,
  TrendingUp, HeartPulse, Sliders, Bot, Lightbulb, Settings,
  Bell, Sun, Moon, LogOut, PanelLeftClose, PanelLeftOpen, Menu, X, ShieldAlert
} from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { useTheme } from "@/contexts/ThemeContext";
import { api } from "@/services/api";
import { cn } from "@/utils/format";

const NAV_ITEMS = [
  { to: "/overview", label: "Overview", icon: LayoutDashboard },
  { to: "/accounts", label: "Accounts", icon: Building2 },
  { to: "/transactions", label: "Transactions", icon: ArrowLeftRight },
  { to: "/analytics", label: "Spending Analytics", icon: PieChart },
  { to: "/recurring", label: "Recurring Payments", icon: Repeat },
  { to: "/forecast", label: "Cash-Flow Forecast", icon: TrendingUp },
  { to: "/health", label: "Financial Health", icon: HeartPulse },
  { to: "/simulator", label: "What-If Simulator", icon: Sliders },
  { to: "/copilot", label: "AI Copilot", icon: Bot },
  { to: "/recommendations", label: "Recommendations", icon: Lightbulb },
  { to: "/settings", label: "Settings", icon: Settings },
];

export const DashboardLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [unread, setUnread] = useState(0);

  const loadNotifications = async () => {
    try {
      const { data } = await api.get("/notifications");
      setNotifications(data.notifications || []);
      setUnread(data.unread_count || 0);
    } catch {}
  };

  useEffect(() => {
    loadNotifications();
  }, []);

  const markRead = async () => {
    await api.post("/notifications/mark-all-read");
    setUnread(0);
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
  };

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-navy-950 text-slate-900 dark:text-slate-100">
      {/* Desktop Sidebar */}
      <aside
        className={cn(
          "hidden lg:flex flex-col border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-navy-900 transition-all duration-200 sticky top-0 h-screen",
          collapsed ? "w-20" : "w-64"
        )}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-slate-200 dark:border-slate-800">
          {collapsed ? (
            <div className="w-9 h-9 rounded-full overflow-hidden shrink-0">
              <img
                src="/Light_Mode.png"
                alt="CashIQ"
                className="block dark:hidden w-full h-full object-cover object-[18%_52%] scale-[1.85]"
              />
              <img
                src="/Dark_Mode.png"
                alt="CashIQ"
                className="hidden dark:block w-full h-full object-cover object-[18%_52%] scale-[1.85]"
              />
            </div>
          ) : (
            <div className="flex items-center overflow-hidden">
              <img
                src="/Light_Mode.png"
                alt="CashIQ — Plan • Track • Grow"
                className="block dark:hidden h-11 w-auto object-contain mix-blend-multiply"
              />
              <img
                src="/Dark_Mode.png"
                alt="CashIQ — Plan • Track • Grow"
                className="hidden dark:block h-11 w-auto object-contain rounded-lg"
              />
            </div>
          )}
          <button
            onClick={() => setCollapsed((c) => !c)}
            className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <PanelLeftOpen className="w-4 h-4" /> : <PanelLeftClose className="w-4 h-4" />}
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto py-3 px-2.5 space-y-0.5">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors",
                  isActive
                    ? "bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300"
                    : "text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800/70 hover:text-slate-900 dark:hover:text-slate-100"
                )
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              {!collapsed && <span className="truncate">{label}</span>}
            </NavLink>
          ))}
        </nav>

        <div className="p-3 border-t border-slate-200 dark:border-slate-800">
          {!collapsed && user && (
            <div className="mb-2 px-2 py-1.5 rounded-lg bg-slate-50 dark:bg-slate-800/60">
              <p className="text-xs font-semibold truncate">{user.full_name}</p>
              <p className="text-[11px] text-slate-500 dark:text-slate-400 truncate">{user.email}</p>
            </div>
          )}
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40"
          >
            <LogOut className="w-4 h-4 shrink-0" />
            {!collapsed && <span>Logout</span>}
          </button>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/50" onClick={() => setMobileOpen(false)} />
          <div className="relative w-64 max-w-[80vw] bg-white dark:bg-navy-900 h-full flex flex-col z-10 p-3">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
              <span className="font-bold text-base">CashIQ</span>
              <button onClick={() => setMobileOpen(false)} className="p-1.5"><X className="w-5 h-5" /></button>
            </div>
            <nav className="flex-1 overflow-y-auto py-3 space-y-1">
              {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === "/"}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium",
                      isActive ? "bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300" : "text-slate-600 dark:text-slate-400"
                    )
                  }
                >
                  <Icon className="w-4 h-4" />
                  <span>{label}</span>
                </NavLink>
              ))}
            </nav>
            <button onClick={handleLogout} className="flex items-center gap-2 px-3 py-2 text-sm text-rose-600">
              <LogOut className="w-4 h-4" /> Logout
            </button>
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Visible Demo Indicator Banner */}
        <div className="bg-amber-50 dark:bg-amber-950/50 border-b border-amber-200/80 dark:border-amber-900/60 px-4 py-1.5 flex items-center justify-center gap-2 text-xs text-amber-800 dark:text-amber-300">
          <ShieldAlert className="w-3.5 h-3.5 shrink-0" />
          <span className="font-medium">DEMO DATA – Simulated financial information</span>
          <span className="hidden sm:inline text-amber-700/80 dark:text-amber-400/80">
            | Setu Account Aggregator & PAN adapters run in simulated mode unless live credentials are configured.
          </span>
        </div>

        {/* Top Navbar */}
        <header className="h-14 px-4 lg:px-6 border-b border-slate-200 dark:border-slate-800 bg-white/90 dark:bg-navy-900/90 backdrop-blur flex items-center justify-between sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button onClick={() => setMobileOpen(true)} className="lg:hidden p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800">
              <Menu className="w-5 h-5" />
            </button>
            <span className="text-sm font-medium text-slate-600 dark:text-slate-300 hidden sm:inline">
              Welcome back, <strong className="text-slate-900 dark:text-white">{user?.full_name}</strong>
            </span>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => navigate("/copilot")}
              className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-medium"
            >
              <Bot className="w-3.5 h-3.5" /> Ask CashIQ Copilot
            </button>

            <button
              onClick={toggleTheme}
              className="p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
              title="Toggle theme"
            >
              {theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>

            <div className="relative">
              <button
                onClick={() => setNotifOpen((o) => !o)}
                className="p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 relative"
              >
                <Bell className="w-4 h-4" />
                {unread > 0 && (
                  <span className="absolute top-1 right-1 w-2 h-2 rounded-full bg-rose-500" />
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-navy-900 shadow-lg p-3 z-50">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-semibold">Notifications</span>
                    <button onClick={markRead} className="text-[11px] text-teal-600 hover:underline">Mark all read</button>
                  </div>
                  <div className="space-y-2 max-h-64 overflow-y-auto">
                    {notifications.length === 0 ? (
                      <p className="text-xs text-slate-500 py-4 text-center">No notifications</p>
                    ) : (
                      notifications.map((n) => (
                        <div key={n.id} className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/70 text-xs">
                          <p className="font-semibold text-slate-800 dark:text-slate-100">{n.title}</p>
                          <p className="text-slate-600 dark:text-slate-400 mt-0.5">{n.message}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
