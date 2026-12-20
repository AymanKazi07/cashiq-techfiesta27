export interface User {
  id: number;
  full_name: string;
  email: string;
  mobile_number: string;
  auth_provider: string;
  email_verified: boolean;
  is_demo_user: boolean;
  onboarding_completed: boolean;
  created_at: string;
}

export interface FinancialOverview {
  total_balance: number;
  monthly_income: number;
  monthly_expenses: number;
  net_savings: number;
  savings_rate: number;
  linked_accounts_count: number;
  mom_income_change_pct: number;
  mom_expense_change_pct: number;
  mom_savings_change_pct: number;
  current_period_label: string;
  previous_period_label?: string;
  transfers_excluded_total: number;
}

export interface BankAccount {
  id: number;
  institution_id: number;
  bank_name: string;
  short_code: string;
  logo_color: string;
  nickname: string;
  masked_account_number: string;
  account_type: string;
  ifsc_code?: string;
  opening_balance: number;
  current_balance: number;
  currency: string;
  is_active: boolean;
  is_simulated: boolean;
  consent_status: string;
  transaction_count: number;
  last_synced_at?: string;
}

export interface Transaction {
  id: number;
  bank_account_id: number;
  bank_name: string;
  account_masked: string;
  external_txn_id: string;
  txn_date: string;
  description: string;
  merchant: string;
  amount: number;
  txn_type: "CREDIT" | "DEBIT";
  category: string;
  is_transfer: boolean;
  is_manual_category: boolean;
  payment_method: string;
  balance_after: number;
  notes?: string;
}

export interface RecurringItem {
  merchant: string;
  category: string;
  payment_kind: string;
  average_amount: number;
  frequency: string;
  last_payment_date: string;
  next_estimated_date: string;
  occurrences: number;
  confidence: number;
  is_confirmed_obligation: boolean;
  status_label: string;
}

export interface AlertItem {
  severity: "info" | "warning" | "critical";
  type: string;
  title: string;
  message: string;
}
