import { apiFetch } from "./client";

// Staff dashboards (management overview, contributions month view) and the
// member's balance history. Money comes as decimal strings.

export type MonthPoint = { month: string; expected: string; paid: string; members: number };

export type ManagementDashboard = {
  as_at: string;
  fund_count: number;
  employers: number;
  members: { active: number; deferred: number; pensioners: number; exited: number };
  assets: string;
  unallocated: string;
  contributions_ytd: string;
  bonus_ytd: string;
  collection: { month: string; expected: string; paid: string; rate: string | null } | null;
  history: MonthPoint[];
  total_arrears: string;
  ageing: { label: string; amount: string }[];
  top_arrears: { scheme_id: string; employer: string; fund_name: string; amount: string; months: number }[];
  by_fund: { fund_id: string; code: string; name: string; fund_type: string; active_members: number; assets: string; arrears: string; unallocated: string }[];
  work: { approvals: number; notices: number; notices_amount: string; schedules_to_allocate: number; kyc_reviews_due: number };
};

export type RemittanceStage = "allocated" | "awaiting_allocation" | "payment_only" | "draft" | "not_started";

export type ContributionsDashboard = {
  as_at: string;
  month: string;
  employers: {
    scheme_id: string; employer: string; code: string; fund_name: string; stage: RemittanceStage; due_date: string; days_to_due: number;
    expected: string; schedule_total: string | null; received: string; notified: string; allocated: string; arrears: string;
  }[];
  stage_counts: Record<RemittanceStage, number>;
  expected: string;
  allocated: string;
  rate: string | null;
  queues: Record<"to_confirm" | "confirm_checker" | "unidentified" | "to_allocate" | "allocation_checker", { count: number; amount: string }>;
  receipts_by_month: { month: string; amount: string }[];
};

export type BalancePoint = { month: string; contributions: string; bonus: string; balance: string };

const q = (fundId?: string) => (fundId ? `?fund_id=${fundId}` : "");
export const getManagementDashboard = (fundId?: string) => apiFetch<ManagementDashboard>(`/dashboards/management${q(fundId)}`);
export const getContributionsDashboard = (fundId?: string) => apiFetch<ContributionsDashboard>(`/dashboards/contributions${q(fundId)}`);
export const getBalanceHistory = (memberId: string) => apiFetch<BalancePoint[]>(`/my/members/${memberId}/balance-history`);
