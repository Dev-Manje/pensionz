import { apiFetch } from "./client";

// What is waiting for the signed-in person (GET /me/tasks) — staff, principal officers and members alike.
export interface Task {
  id: string;
  kind: string;
  group: string;
  title: string;
  detail: string;
  link: string;
  action: string;
  // action: something to do; waiting: with someone else; info: nothing to do.
  state: "action" | "waiting" | "info";
  date: string | null;
}

export const getMyTasks = () => apiFetch<Task[]>("/me/tasks");
