import { useState } from "react";
import { Link as RouterLink, useParams } from "react-router-dom";
import Alert from "@mui/material/Alert";
import Breadcrumbs from "@mui/material/Breadcrumbs";
import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import Link from "@mui/material/Link";
import MenuItem from "@mui/material/MenuItem";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import useMediaQuery from "@mui/material/useMediaQuery";
import type { Theme } from "@mui/material/styles";
import { DetailField, DetailSection } from "../../components/DetailSection";
import { LoadingState } from "../../components/LoadingState";
import { ResponsiveTable } from "../../components/ResponsiveTable";
import { StatusChip } from "../../components/StatusChip";
import { useFeedback } from "../../components/feedback/FeedbackProvider";
import { cancelPortalMember, correctPortalMember, requestSalaryChange, sendExitNotice } from "../../api/po";
import type { MemberCorrectionInput, PortalMemberDetail } from "../../api/types";
import { usePortalMember, usePortalMemberRequest } from "../../queries/po";
import { useListRows } from "../../queries/setup";
import { formatDate, todayIso } from "../../utils/date";
import { formatMoney } from "../../utils/format";
import { EXIT_REASONS } from "./poLabels";
import { RequestList } from "./PoRequests";
import { schemePath } from "./PoSchemePage";

function SalaryDialog({ m, onClose }: { m: PortalMemberDetail; onClose: () => void }) {
  const feedback = useFeedback();
  const send = usePortalMemberRequest((body: Parameters<typeof requestSalaryChange>[1]) => requestSalaryChange(m.id, body));
  const [v, setV] = useState({ effective_from: todayIso().slice(0, 8) + "01", basic: "", pensionable: "", note: "" });
  const [error, setError] = useState<string | null>(null);
  const clean = (s: string) => s.replace(/,/g, "").trim();

  async function go() {
    setError(null);
    try {
      await send.mutateAsync({ effective_from: v.effective_from, basic_salary: clean(v.basic), pensionable_salary: clean(v.pensionable) || null, note: v.note.trim() || null });
      feedback.success("Salary change sent for approval.");
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't send the change.");
    }
  }

  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="xs">
      <DialogTitle>Change {m.full_name}'s salary</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          {m.salary && <Typography color="text.secondary">On record: {formatMoney(m.salary)} from {formatDate(m.salary_from)}.</Typography>}
          <TextField label="New monthly basic salary (MWK)" value={v.basic} onChange={(e) => setV({ ...v, basic: e.target.value })} inputMode="decimal" autoFocus />
          <TextField label="Pensionable salary (MWK)" value={v.pensionable} onChange={(e) => setV({ ...v, pensionable: e.target.value })} inputMode="decimal"
            helperText="Leave blank if it's the same as the basic salary" />
          <TextField label="From" type="date" value={v.effective_from} onChange={(e) => setV({ ...v, effective_from: e.target.value })}
            slotProps={{ inputLabel: { shrink: true } }} />
          <TextField label="Note (optional)" value={v.note} onChange={(e) => setV({ ...v, note: e.target.value })} placeholder="e.g. annual increase" />
          {error && <Alert severity="error">{error}</Alert>}
        </Stack>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" onClick={go} disabled={!(Number(clean(v.basic)) > 0) || !v.effective_from || send.isPending}>
          {send.isPending ? "Sending…" : "Send for approval"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

function ExitDialog({ m, onClose }: { m: PortalMemberDetail; onClose: () => void }) {
  const feedback = useFeedback();
  const send = usePortalMemberRequest((body: Parameters<typeof sendExitNotice>[1]) => sendExitNotice(m.id, body));
  const [v, setV] = useState({ last_day: todayIso(), reason: "", note: "" });
  const [error, setError] = useState<string | null>(null);
  const died = v.reason === "died";

  async function go() {
    setError(null);
    try {
      await send.mutateAsync({ last_day: v.last_day, reason: v.reason, note: v.note.trim() || null });
      feedback.success("Exit notice sent — we'll stop expecting contributions once it's approved and contact you about the claim.");
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't send the notice.");
    }
  }

  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="xs">
      <DialogTitle>{m.full_name} has left</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          <TextField select label="Why" value={v.reason} onChange={(e) => setV({ ...v, reason: e.target.value })} autoFocus>
            {EXIT_REASONS.map(([code, label]) => (
              <MenuItem key={code} value={code}>{label}</MenuItem>
            ))}
          </TextField>
          <TextField label={died ? "Date of death" : "Last working day"} type="date" value={v.last_day} onChange={(e) => setV({ ...v, last_day: e.target.value })}
            slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: todayIso() } }} />
          <TextField label={v.reason === "other" ? "Why (required)" : "Note (optional)"} value={v.note} onChange={(e) => setV({ ...v, note: e.target.value })} multiline minRows={2} />
          <Typography variant="body2" color="text.secondary">
            {died
              ? "We're sorry. We will contact the beneficiaries about the death benefit — keep the death certificate ready."
              : "Include this month's contributions up to the last working day on the schedule. We'll contact the member about their benefit."}
          </Typography>
          {error && <Alert severity="error">{error}</Alert>}
        </Stack>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" onClick={go} disabled={!v.reason || !v.last_day || (v.reason === "other" && !v.note.trim()) || send.isPending}>
          {send.isPending ? "Sending…" : "Send exit notice"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

const GENDERS: [string, string][] = [["female", "Female"], ["male", "Male"]];
const CIVIL: [string, string][] = [["single", "Single"], ["married", "Married"], ["divorced", "Divorced"], ["widowed", "Widow / widower"]];
const label = (pairs: [string, string][], code: string | null) => pairs.find(([c]) => c === code)?.[1] ?? "—";

type Form = Record<keyof MemberCorrectionInput, string>;
const FORM_KEYS: (keyof MemberCorrectionInput)[] = ["salutation", "first_name", "other_names", "last_name", "maiden_name", "gender",
  "date_of_birth", "nationality", "id_type", "id_number", "employee_no", "civil_status_current", "date_joined_employer", "mobile", "telephone",
  "email", "physical_address", "postal_address", "bank_id", "bank_branch_id", "bank_account_name", "next_of_kin_name",
  "next_of_kin_relationship", "next_of_kin_phone"];

function toForm(m: PortalMemberDetail): Form {
  const out = { bank_account_number: "" } as Form;
  for (const k of FORM_KEYS) out[k] = String((m.person as unknown as Record<string, unknown>)[k] ?? "");
  return out;
}

type Row = Record<string, unknown>;

// Corrects the details the employer gave. Applied at once and recorded in the audit trail (UAT 2026-11-18).
function CorrectDialog({ m, onClose }: { m: PortalMemberDetail; onClose: () => void }) {
  const fullScreen = useMediaQuery((t: Theme) => t.breakpoints.down("sm"));
  const feedback = useFeedback();
  const send = usePortalMemberRequest((body: MemberCorrectionInput) => correctPortalMember(m.id, body));
  const [v, setV] = useState<Form>(() => toForm(m));
  const [error, setError] = useState<string | null>(null);
  const countries = useListRows("countries");
  const idTypes = useListRows("id_types");
  const titles = useListRows("salutations");
  const relationships = useListRows("relationships");
  const banks = useListRows("banks");
  const branches = useListRows(v.bank_id ? "bank_branches" : null, v.bank_id || null);
  const set = (k: keyof Form) => (e: { target: { value: string } }) => setV({ ...v, [k]: e.target.value });
  const bankChanged = v.bank_id !== (m.person.bank_id ?? "");
  const needsNumber = bankChanged && !!v.bank_id;
  const ready = v.first_name.trim() && v.last_name.trim() && v.gender && v.date_of_birth && (!needsNumber || v.bank_account_number.trim());

  async function go() {
    setError(null);
    const body: Record<string, string | null> = {};
    for (const [k, value] of Object.entries(v)) body[k] = value.trim() || null;
    if (!body.bank_account_number) delete body.bank_account_number; // left blank: keep the number on record
    try {
      await send.mutateAsync(body as unknown as MemberCorrectionInput);
      feedback.success("Details corrected.");
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't save the correction.");
    }
  }

  const pick = (k: keyof Form, text: string, rows: Row[] | undefined, by: "code" | "id" = "code") => (
    <TextField select label={text} value={v[k]} onChange={set(k)} fullWidth>
      <MenuItem value="">Not given</MenuItem>
      {(rows ?? []).map((r) => (
        <MenuItem key={String(r[by])} value={String(r[by])}>{String(r.name)}</MenuItem>
      ))}
    </TextField>
  );

  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="md" fullScreen={fullScreen}>
      <DialogTitle>Correct {m.full_name}'s details</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          <Typography color="text.secondary">
            Changes are saved at once and recorded with your name. To change the date the member joined the fund, use “Added in error” and add them again.
          </Typography>
          <Typography variant="subtitle2" component="h3">Personal</Typography>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            {pick("salutation", "Title", titles.data as Row[] | undefined)}
            <TextField label="First name" value={v.first_name} onChange={set("first_name")} required fullWidth autoFocus />
            <TextField label="Other names" value={v.other_names} onChange={set("other_names")} fullWidth />
            <TextField label="Surname" value={v.last_name} onChange={set("last_name")} required fullWidth />
          </Stack>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField label="Maiden name" value={v.maiden_name} onChange={set("maiden_name")} fullWidth />
            <TextField select label="Gender" value={v.gender} onChange={set("gender")} required fullWidth>
              {GENDERS.map(([c, l]) => <MenuItem key={c} value={c}>{l}</MenuItem>)}
            </TextField>
            <TextField label="Date of birth" type="date" value={v.date_of_birth} onChange={set("date_of_birth")} required fullWidth
              slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: todayIso() } }} />
            <TextField select label="Civil status" value={v.civil_status_current} onChange={set("civil_status_current")} fullWidth>
              <MenuItem value="">Not given</MenuItem>
              {CIVIL.map(([c, l]) => <MenuItem key={c} value={c}>{l}</MenuItem>)}
            </TextField>
          </Stack>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            {pick("nationality", "Nationality", countries.data as Row[] | undefined)}
            {pick("id_type", "ID type", idTypes.data as Row[] | undefined)}
            <TextField label="ID number" value={v.id_number} onChange={set("id_number")} fullWidth />
          </Stack>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField label="Employee number" value={v.employee_no} onChange={set("employee_no")} fullWidth />
            <TextField label="Started with you on" type="date" value={v.date_joined_employer} onChange={set("date_joined_employer")} fullWidth
              slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: todayIso() } }} />
          </Stack>
          <Typography variant="subtitle2" component="h3">Contact</Typography>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField label="Mobile" value={v.mobile} onChange={set("mobile")} type="tel" fullWidth />
            <TextField label="Telephone" value={v.telephone} onChange={set("telephone")} type="tel" fullWidth />
            <TextField label="Email" value={v.email} onChange={set("email")} type="email" fullWidth />
          </Stack>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField label="Physical address" value={v.physical_address} onChange={set("physical_address")} fullWidth />
            <TextField label="Postal address" value={v.postal_address} onChange={set("postal_address")} fullWidth />
          </Stack>
          <Typography variant="subtitle2" component="h3">Bank (for paying benefits)</Typography>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField select label="Bank" value={v.bank_id} onChange={(e) => setV({ ...v, bank_id: e.target.value, bank_branch_id: "" })} fullWidth>
              <MenuItem value="">Not given</MenuItem>
              {((banks.data ?? []) as Row[]).map((b) => <MenuItem key={String(b.id)} value={String(b.id)}>{String(b.name)}</MenuItem>)}
            </TextField>
            {pick("bank_branch_id", "Branch", branches.data as Row[] | undefined, "id")}
          </Stack>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField label="Account name" value={v.bank_account_name} onChange={set("bank_account_name")} fullWidth />
            <TextField label="Account number" value={v.bank_account_number} onChange={set("bank_account_number")} fullWidth inputMode="numeric"
              required={needsNumber}
              helperText={needsNumber ? "Needed for the new bank"
                : m.person.bank_account_number_masked ? `Leave blank to keep ${m.person.bank_account_number_masked}` : undefined} />
          </Stack>
          <Typography variant="subtitle2" component="h3">Next of kin</Typography>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField label="Name" value={v.next_of_kin_name} onChange={set("next_of_kin_name")} fullWidth />
            {pick("next_of_kin_relationship", "Relationship", relationships.data as Row[] | undefined)}
            <TextField label="Phone" value={v.next_of_kin_phone} onChange={set("next_of_kin_phone")} type="tel" fullWidth />
          </Stack>
          {error && <Alert severity="error">{error}</Alert>}
        </Stack>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" onClick={go} disabled={!ready || send.isPending}>{send.isPending ? "Saving…" : "Save corrections"}</Button>
      </DialogActions>
    </Dialog>
  );
}

// Added in error: cancels the member at once while nothing has been posted for them.
function CancelDialog({ m, onClose }: { m: PortalMemberDetail; onClose: () => void }) {
  const feedback = useFeedback();
  const send = usePortalMemberRequest((note: string | null) => cancelPortalMember(m.id, note));
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function go() {
    setError(null);
    try {
      await send.mutateAsync(note.trim() || null);
      feedback.success(`${m.full_name} (${m.account_code}) cancelled as added in error.`);
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't cancel the member.");
    }
  }

  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="xs">
      <DialogTitle>Cancel {m.full_name}?</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          <Typography>
            Use this only if {m.full_name} ({m.account_code}) was added by mistake, for example twice or with the wrong join date.
            They leave your member list and won't be expected on contribution schedules. If they worked for you and have left, use “Has left” instead.
          </Typography>
          <Typography variant="body2" color="text.secondary">
            This can't be undone. The record is kept, marked as cancelled, for the audit trail. You can add the person again with the right details.
          </Typography>
          <TextField label="What was wrong (optional)" value={note} onChange={(e) => setNote(e.target.value)} placeholder="e.g. added twice" multiline minRows={2} />
          {error && <Alert severity="error">{error}</Alert>}
        </Stack>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose}>Keep the member</Button>
        <Button variant="contained" color="error" onClick={go} disabled={send.isPending}>{send.isPending ? "Cancelling…" : "Cancel the member"}</Button>
      </DialogActions>
    </Dialog>
  );
}

// One member, HR-level: the facts the employer keeps up to date, salary history and requests.
export function PoMemberPage() {
  const { memberId } = useParams();
  const query = usePortalMember(memberId);
  const [dialog, setDialog] = useState<"salary" | "exit" | "correct" | "cancel" | null>(null);
  if (query.isLoading) return <LoadingState />;
  if (query.error || !query.data) return <Alert severity="error">{query.error?.message ?? "Member not found"}</Alert>;
  const m = query.data;
  const waiting = m.requests.some((r) => r.status === "pending");

  return (
    <Stack spacing={2}>
      <Breadcrumbs>
        <Link component={RouterLink} to="/po" underline="hover" color="inherit">My schemes</Link>
        <Link component={RouterLink} to={schemePath(m.scheme_id, "members")} underline="hover" color="inherit">{m.scheme_name}</Link>
        <Typography color="text.primary">{m.account_code}</Typography>
      </Breadcrumbs>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={2} sx={{ justifyContent: "space-between", alignItems: { sm: "flex-start" } }}>
        <div>
          <Typography variant="h1">{m.full_name}</Typography>
          <Stack direction="row" spacing={1} sx={{ alignItems: "center", mt: 0.5 }}>
            <Typography color="text.secondary">{m.account_code}</Typography>
            <StatusChip status={m.status} label={m.status_label} />
          </Stack>
        </div>
        <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: "wrap" }}>
          {m.can_correct && <Button variant="outlined" onClick={() => setDialog("correct")} disabled={waiting}>Correct details</Button>}
          {m.can_change_salary && <Button variant="outlined" onClick={() => setDialog("salary")} disabled={waiting}>Change salary</Button>}
          {m.can_give_notice && <Button variant="outlined" color="warning" onClick={() => setDialog("exit")} disabled={waiting}>Has left</Button>}
          {m.can_cancel && <Button variant="outlined" color="error" onClick={() => setDialog("cancel")}>Added in error</Button>}
        </Stack>
      </Stack>
      {m.status === "cancelled" && (
        <Alert severity="info">Cancelled as added in error on {formatDate(m.status_effective)}. The record is kept for the audit trail; nothing is expected for this member.</Alert>
      )}
      {waiting && <Alert severity="info">A change for this member is waiting for approval — you can send another once it's decided.</Alert>}
      <DetailSection title="Personal details">
        <DetailField label="Name">{[m.person.salutation, m.person.first_name, m.person.other_names, m.person.last_name].filter(Boolean).join(" ")}</DetailField>
        <DetailField label="Maiden name">{m.person.maiden_name ?? "—"}</DetailField>
        <DetailField label="Gender">{label(GENDERS, m.person.gender)}</DetailField>
        <DetailField label="Nationality">{m.person.nationality_label ?? "—"}</DetailField>
        <DetailField label="ID">{m.person.id_number ? `${m.person.id_type_label ?? ""} ${m.person.id_number}`.trim() : "—"}</DetailField>
        <DetailField label="Civil status">{label(CIVIL, m.person.civil_status_current)}</DetailField>
      </DetailSection>
      <DetailSection title="Contact">
        <DetailField label="Mobile">{m.person.mobile ?? "—"}</DetailField>
        <DetailField label="Telephone">{m.person.telephone ?? "—"}</DetailField>
        <DetailField label="Email">{m.person.email ?? "—"}</DetailField>
        <DetailField label="Physical address">{m.person.physical_address ?? "—"}</DetailField>
        <DetailField label="Postal address">{m.person.postal_address ?? "—"}</DetailField>
      </DetailSection>
      <DetailSection title="Bank and next of kin">
        <DetailField label="Bank">{m.person.bank_label ? [m.person.bank_label, m.person.bank_branch_label].filter(Boolean).join(", ") : "—"}</DetailField>
        <DetailField label="Account">
          {m.person.bank_account_number_masked ? `${m.person.bank_account_name ?? ""} ${m.person.bank_account_number_masked}`.trim() : "—"}
        </DetailField>
        <DetailField label="Next of kin">
          {m.person.next_of_kin_name
            ? [m.person.next_of_kin_name, m.person.next_of_kin_relationship_label, m.person.next_of_kin_phone].filter(Boolean).join(" · ")
            : "—"}
        </DetailField>
      </DetailSection>
      <DetailSection title="Employment">
        <DetailField label="Employee number">{m.employee_no ?? "—"}</DetailField>
        <DetailField label="Category">{m.category ?? "—"}</DetailField>
        <DetailField label="Started with you">{formatDate(m.date_joined_employer)}</DetailField>
        <DetailField label="Joined the fund">{formatDate(m.date_joined_fund)}</DetailField>
        <DetailField label="Date of birth">{formatDate(m.date_of_birth)}</DetailField>
        <DetailField label="Status since">{formatDate(m.status_effective)}</DetailField>
      </DetailSection>
      <Paper sx={{ p: { xs: 2, sm: 3 } }}>
        <Typography variant="subtitle1" component="h2" sx={{ fontWeight: 600, mb: 1 }}>Salary</Typography>
        {m.salaries.length === 0 ? (
          <Typography color="text.secondary">No salary on record — contributions can't be worked out until there is one. Use “Change salary”.</Typography>
        ) : (
          <TableContainer>
            <ResponsiveTable size="small">
              <TableHead>
                <TableRow>
                  <TableCell>From</TableCell>
                  <TableCell align="right">Basic</TableCell>
                  <TableCell align="right">Pensionable</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {m.salaries.map((s) => (
                  <TableRow key={s.effective_from}>
                    <TableCell>{formatDate(s.effective_from)}</TableCell>
                    <TableCell align="right">{formatMoney(s.basic_salary)}</TableCell>
                    <TableCell align="right">{formatMoney(s.pensionable_salary)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </ResponsiveTable>
          </TableContainer>
        )}
      </Paper>
      <RequestList rows={m.requests} title="Requests for this member" empty="No requests for this member yet." />
      {dialog === "salary" && <SalaryDialog m={m} onClose={() => setDialog(null)} />}
      {dialog === "exit" && <ExitDialog m={m} onClose={() => setDialog(null)} />}
      {dialog === "correct" && <CorrectDialog m={m} onClose={() => setDialog(null)} />}
      {dialog === "cancel" && <CancelDialog m={m} onClose={() => setDialog(null)} />}
    </Stack>
  );
}
