import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { getAuditFilters, searchAudit, type AuditSearch } from "../api/audit";

export function useAuditSearch(search: AuditSearch) {
  return useQuery({ queryKey: ["audit", "search", search], queryFn: () => searchAudit(search), placeholderData: keepPreviousData });
}

export function useAuditFilters() {
  return useQuery({ queryKey: ["audit", "filters"], queryFn: getAuditFilters });
}
