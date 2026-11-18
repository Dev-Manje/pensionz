import { apiFetch, downloadFile, openFile } from "./client";
import type { Schedule, ScheduleLineInput } from "./schedules";
import type { PaymentMethod } from "./receipts";
import type {
  KycApplication, MemberCorrectionInput, MemberImport, NewMemberInput, Organisation, PaymentDetail, PoDashboard, PortalMember, PortalMemberDetail, PortalRequest, PortalScheme,
  RemittanceMonth, Submission, SubmissionKind,
} from "./types";

// Principal officer portal (/po). The server returns only the employers the
// signed-in officer is linked to — possibly several, in several funds.
export function listMySchemes() {
  return apiFetch<PortalScheme[]>("/po/schemes");
}

export function getDashboard() {
  return apiFetch<PoDashboard>("/po/dashboard");
}

export function getOrganisation(schemeId: string) {
  return apiFetch<Organisation>(`/po/schemes/${schemeId}/organisation`);
}

// The employer's KYC, or a change to approved details (prefilled from them).
export function startSchemeKyc(schemeId: string) {
  return apiFetch<KycApplication>(`/po/schemes/${schemeId}/kyc`, { method: "POST" });
}

// ---- remittances: schedules, payment notices, receipts

export const getRemittances = (schemeId: string) => apiFetch<RemittanceMonth[]>(`/po/schemes/${schemeId}/remittances`);

export const downloadPortalTemplate = (schemeId: string, month: string) =>
  downloadFile(`/po/schemes/${schemeId}/schedules/template?month=${month}`, `schedule-${month}.xlsx`);

export const startPortalSchedule = (schemeId: string, contribution_month: string, supplementary: boolean) =>
  apiFetch<Schedule>(`/po/schemes/${schemeId}/schedules`, { method: "POST", body: JSON.stringify({ contribution_month, supplementary }) });

export const getPortalSchedule = (id: string) => apiFetch<Schedule>(`/po/schedules/${id}`);

// ---- combined submission (schedule(s) + payment + proof + new members' documents; one code)

const upload = <T,>(path: string, file: File) => {
  const form = new FormData();
  form.append("file", file);
  return apiFetch<T>(path, { method: "POST", body: form });
};

export const getDraftSubmission = (schemeId: string) => apiFetch<Submission | null>(`/po/schemes/${schemeId}/submissions/draft`);
export const startSubmission = (schemeId: string, kind: SubmissionKind, months: string[]) =>
  apiFetch<Submission>(`/po/schemes/${schemeId}/submissions`, { method: "POST", body: JSON.stringify({ kind, months }) });
export const getSubmission = (id: string) => apiFetch<Submission>(`/po/submissions/${id}`);
export const saveSubmissionPayment = (id: string, body: { amount: string | null; payment_date: string | null; payment_method: PaymentMethod | null;
  payer_reference: string | null; notes: string | null }) =>
  apiFetch<Submission>(`/po/submissions/${id}/payment`, { method: "PUT", body: JSON.stringify(body) });
export const attachSubmissionProof = (id: string, file: File) => upload<Submission>(`/po/submissions/${id}/proof`, file);
export const attachSubmissionDocuments = (id: string, file: File) => upload<Submission>(`/po/submissions/${id}/documents`, file);
export const viewSubmissionProof = (id: string) => openFile(`/po/submissions/${id}/proof`);
export const viewSubmissionDocuments = (id: string) => openFile(`/po/submissions/${id}/documents`);
export const sendSubmission = (id: string, code: string) =>
  apiFetch<Submission>(`/po/submissions/${id}/submit`, { method: "POST", body: JSON.stringify({ code }) });
export const cancelSubmission = (id: string) => apiFetch<Submission>(`/po/submissions/${id}/cancel`, { method: "POST" });
export const downloadScheduleSpreadsheet = (scheduleId: string, month: string) =>
  downloadFile(`/po/schedules/${scheduleId}/spreadsheet`, `schedule-${month.slice(0, 7)}.xlsx`);

export function uploadPortalSchedule(id: string, file: File) {
  const form = new FormData();
  form.append("file", file);
  return apiFetch<Schedule>(`/po/schedules/${id}/upload`, { method: "POST", body: form });
}

export const fillPortalSchedule = (id: string) => apiFetch<Schedule>(`/po/schedules/${id}/fill-expected`, { method: "POST" });

export const savePortalLine = (id: string, lineId: string | null, body: ScheduleLineInput) =>
  apiFetch<Schedule>(lineId ? `/po/schedules/${id}/lines/${lineId}` : `/po/schedules/${id}/lines`, {
    method: lineId ? "PUT" : "POST",
    body: JSON.stringify(body),
  });

export const removePortalLine = (id: string, lineId: string) => apiFetch<Schedule>(`/po/schedules/${id}/lines/${lineId}`, { method: "DELETE" });

export const cancelPortalSchedule = (id: string) => apiFetch<Schedule>(`/po/schedules/${id}/cancel`, { method: "POST" });

// Sending money-related things needs a one-time code emailed to the officer.
export const sendRemitCode = () => apiFetch<{ sent_to: string }>("/po/remit-code", { method: "POST" });

export const submitPortalSchedule = (id: string, code: string) =>
  apiFetch<Schedule>(`/po/schedules/${id}/submit`, { method: "POST", body: JSON.stringify({ code }) });

export interface NoticeInput {
  amount: string;
  payment_date: string;
  payment_method: PaymentMethod;
  payer_reference: string | null;
  contribution_month: string | null;
  notes: string | null;
}

export const sendPaymentNotice = (schemeId: string, body: NoticeInput, code: string) =>
  apiFetch<PaymentDetail>(`/po/schemes/${schemeId}/payment-notices`, { method: "POST", body: JSON.stringify({ ...body, code }) });

export const getPayment = (id: string) => apiFetch<PaymentDetail>(`/po/remittances/${id}`);

export function uploadPaymentProof(id: string, file: File) {
  const form = new FormData();
  form.append("file", file);
  return apiFetch<PaymentDetail>(`/po/remittances/${id}/proof`, { method: "POST", body: form });
}

export const viewPaymentProof = (id: string) => openFile(`/po/remittances/${id}/proof`);
export const openPaymentDocument = (id: string) => openFile(`/po/remittances/${id}/document`);

// ---- members: HR-level list, requests a member checker approves

export function listPortalMembers(schemeId: string, q: string, currentOnly: boolean) {
  const params = new URLSearchParams({ current_only: String(currentOnly) });
  if (q.trim()) params.set("q", q.trim());
  return apiFetch<PortalMember[]>(`/po/schemes/${schemeId}/members?${params}`);
}

export const listPortalCategories = (schemeId: string) =>
  apiFetch<{ id: string; code: string; name: string }[]>(`/po/schemes/${schemeId}/categories`);
export const getPortalMember = (id: string) => apiFetch<PortalMemberDetail>(`/po/members/${id}`);

const post = <T,>(path: string, body: unknown) => apiFetch<T>(path, { method: "POST", body: JSON.stringify(body) });

// Added at once — no checker (UAT 2026-11-08); refused if they look like a member already on record.
export const applyNewMember = (schemeId: string, body: NewMemberInput) =>
  post<{ id: string; account_code: string; full_name: string }>(`/po/schemes/${schemeId}/members`, body);
export const requestSalaryChange = (memberId: string, body: { effective_from: string; basic_salary: string; pensionable_salary: string | null; note: string | null }) =>
  post<PortalRequest>(`/po/members/${memberId}/salary`, body);
export const sendExitNotice = (memberId: string, body: { last_day: string; reason: string; note: string | null }) =>
  post<PortalRequest>(`/po/members/${memberId}/exit`, body);

// Corrections and cancelling apply at once — no checker (UAT 2026-11-18); both are in the audit trail.
export const correctPortalMember = (memberId: string, body: MemberCorrectionInput) =>
  apiFetch<PortalMemberDetail>(`/po/members/${memberId}`, { method: "PUT", body: JSON.stringify(body) });
export const cancelPortalMember = (memberId: string, note: string | null) =>
  post<PortalMemberDetail>(`/po/members/${memberId}/cancel`, { note });

export const listPortalRequests = (schemeId: string) => apiFetch<PortalRequest[]>(`/po/schemes/${schemeId}/requests`);
export const getPortalRequest = (id: string) => apiFetch<PortalRequest>(`/po/requests/${id}`);

export const downloadMemberTemplate = (schemeId: string) => downloadFile(`/po/schemes/${schemeId}/members/import-template`, "members.xlsx");
export const openApplicationForm = (schemeId: string) => openFile(`/po/schemes/${schemeId}/members/application-form`);

export function uploadMemberList(schemeId: string, file: File) {
  const form = new FormData();
  form.append("file", file);
  return apiFetch<MemberImport>(`/po/schemes/${schemeId}/members/imports`, { method: "POST", body: form });
}

export const getPortalImport = (id: string) => apiFetch<MemberImport>(`/po/member-imports/${id}`);
export const downloadImportErrors = (id: string) => downloadFile(`/po/member-imports/${id}/errors`, "member-upload-errors.xlsx");
export const submitPortalImport = (id: string) => apiFetch<MemberImport>(`/po/member-imports/${id}/submit`, { method: "POST" });

// ---- statements (PDF)

export const openInvoice = (schemeId: string, month: string) => openFile(`/po/schemes/${schemeId}/statements/invoice?month=${month}`);
export const openContributionStatement = (schemeId: string, from: string, to: string) =>
  openFile(`/po/schemes/${schemeId}/statements/contributions?from_month=${from}&to_month=${to}`);
export const openArrearsStatement = (schemeId: string) => openFile(`/po/schemes/${schemeId}/statements/arrears`);
