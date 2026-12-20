import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { PageLoader } from "@/components/ui/Primitives";
import { LoginPage } from "@/pages/LoginPage";
import { RegisterPage } from "@/pages/RegisterPage";
import { ForgotPasswordPage } from "@/pages/ForgotPasswordPage";
import { OnboardingPage } from "@/pages/OnboardingPage";
import { LandingPage } from "@/pages/LandingPage";
import { OverviewPage } from "@/pages/OverviewPage";
import { AccountsPage } from "@/pages/AccountsPage";
import { StatementUploadPage } from "@/pages/StatementUploadPage";
import { TransactionsPage } from "@/pages/TransactionsPage";
import { AnalyticsPage } from "@/pages/AnalyticsPage";
import { RecurringPage } from "@/pages/RecurringPage";
import { ForecastPage } from "@/pages/ForecastPage";
import { HealthPage } from "@/pages/HealthPage";
import { SimulatorPage } from "@/pages/SimulatorPage";
import { CopilotPage } from "@/pages/CopilotPage";
import { RecommendationsPage } from "@/pages/RecommendationsPage";
import { SettingsPage } from "@/pages/SettingsPage";

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) return <div className="min-h-screen flex items-center justify-center"><PageLoader /></div>;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/onboarding" element={<ProtectedRoute><OnboardingPage /></ProtectedRoute>} />
      <Route element={<ProtectedRoute><DashboardLayout /></ProtectedRoute>}>
        <Route path="/overview" element={<OverviewPage />} />
        <Route path="/accounts" element={<AccountsPage />} />
        <Route path="/upload-statement" element={<StatementUploadPage />} />
        <Route path="/transactions" element={<TransactionsPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/recurring" element={<RecurringPage />} />
        <Route path="/forecast" element={<ForecastPage />} />
        <Route path="/health" element={<HealthPage />} />
        <Route path="/simulator" element={<SimulatorPage />} />
        <Route path="/copilot" element={<CopilotPage />} />
        <Route path="/recommendations" element={<RecommendationsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
