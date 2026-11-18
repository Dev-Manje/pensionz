import { useQuery } from "@tanstack/react-query";
import { getMyTasks } from "../api/tasks";

// Refreshed every minute and whenever the window regains focus, so new work shows up without a reload.
export function useMyTasks() {
  return useQuery({ queryKey: ["me", "tasks"], queryFn: getMyTasks, refetchInterval: 60_000, refetchOnWindowFocus: true });
}
