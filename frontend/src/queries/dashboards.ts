import { useQuery } from "@tanstack/react-query";
import { getBalanceHistory, getContributionsDashboard, getManagementDashboard } from "../api/dashboards";

export const dashboardKeys = {
  management: (fundId?: string) => ["dashboards", "management", fundId ?? "all"] as const,
  contributions: (fundId?: string) => ["dashboards", "contributions", fundId ?? "all"] as const,
  balanceHistory: (memberId: string) => ["dashboards", "balance-history", memberId] as const,
};

export function useManagementDashboard(fundId?: string) {
  return useQuery({ queryKey: dashboardKeys.management(fundId), queryFn: () => getManagementDashboard(fundId) });
}

export function useContributionsDashboard(fundId?: string) {
  return useQuery({ queryKey: dashboardKeys.contributions(fundId), queryFn: () => getContributionsDashboard(fundId) });
}

export function useBalanceHistory(memberId: string | undefined) {
  return useQuery({ queryKey: dashboardKeys.balanceHistory(memberId ?? ""), queryFn: () => getBalanceHistory(memberId!), enabled: !!memberId });
}
