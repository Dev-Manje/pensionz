import { useRef, useState, type ReactNode } from "react";
import { Link as RouterLink, useNavigate, useParams } from "react-router-dom";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Breadcrumbs from "@mui/material/Breadcrumbs";
import Button from "@mui/material/Button";
import Link from "@mui/material/Link";
import MenuItem from "@mui/material/MenuItem";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Step from "@mui/material/Step";
import StepButton from "@mui/material/StepButton";
import Stepper from "@mui/material/Stepper";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import useMediaQuery from "@mui/material/useMediaQuery";
import type { Theme } from "@mui/material/styles";
import { useQueryClient } from "@tanstack/react-query";
import { BRAND } from "../../brand";
import { LoadingState } from "../../components/LoadingState";
import { StatusChip } from "../../components/StatusChip";
import { useFeedback } from "../../components/feedback/FeedbackProvider";
import {
  attachSubmissionDocuments, attachSubmissionProof, cancelSubmission, downloadScheduleSpreadsheet, openPaymentDocument, saveSubmissionPayment,
  sendSubmission, uploadPortalSchedule, viewSubmissionDocuments, viewSubmissionProof,
} from "../../api/po";
import { PAYMENT_METHOD_LABELS, type PaymentMethod } from "../../api/receipts";
import type { Submission } from "../../api/types";
import { poKeys, useSubmission } from "../../queries/po";
import { formatDate, formatDateTime, formatPeriod, todayIso } from "../../utils/date";
import { formatMoney } from "../../utils/format";
import { SCHEDULE_TEXT } from "./poLabels";
import { schemePath } from "./PoSchemePage";
import { RemitCodeDialog } from "./RemitCodeDialog";

const MAX_PROOF_BYTES = 10 * 1024 * 1024;
const MAX_DOCUMENT_BYTES = 20 * 1024 * 1024;
const FILE_TYPES = ["application/pdf", "image/jpeg", "image/png", "image/webp"];
const ACCEPT = FILE_TYPES.join(",");

const monthsLabel = (s: Submission) => s.months.map((m) => formatPeriod(m)).join(", ");

// A file to attach (proof of payment, members' documents): PDF or photo, checked before it is sent.
function FilePick({ label, help, filename, maxBytes, onPick, onView, busy, required }: {
  label: string;
  help: string;
  filename: string | null;
  maxBytes: number;
  onPick: (f: File) => Promise<unknown>;
  onView: () => void;
  busy: boolean;
  required?: boolean;
}) {
  const input = useRef<HTMLInputElement>(null);
  const [error, setError] = useState<string | null>(null);

  async function pick(file: File | undefined) {
    setError(null);
    if (!file) return;
    if (file.size > maxBytes) return setError(`The file is larger than ${maxBytes / (1024 * 1024)} MB.`);
    if (!FILE_TYPES.includes(file.type)) return setError("Attach a PDF or a photo (JPEG, PNG or WebP).");
    try {
      await onPick(file);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't attach the file.");
    }
  }

  return (
    <Box>
      <Typography variant="subtitle2" component="h3">{label}{required ? " *" : ""}</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>{help}</Typography>
      <Stack direction="row" spacing={1} useFlexGap sx={{ alignItems: "center", flexWrap: "wrap" }}>
        <Button variant={filename ? "outlined" : "contained"} onClick={() => input.current?.click()} disabled={busy}>
          {busy ? "Attaching…" : filename ? "Replace file" : "Attach file"}
        </Button>
        {filename ? (
          <>
            <Typography sx={{ overflowWrap: "anywhere" }}>{filename}</Typography>
            <Button size="small" onClick={onView}>View</Button>
          </>
        ) : (
          <Typography variant="body2" color={required ? "warning.dark" : "text.secondary"}>{required ? "Not attached yet" : "Optional"}</Typography>
        )}
      </Stack>
      <input ref={input} type="file" hidden accept={ACCEPT} onChange={(e) => { pick(e.target.files?.[0]); e.target.value = ""; }} />
      {error && <Alert severity="error" sx={{ mt: 1 }}>{error}</Alert>}
    </Box>
  );
}

function StepNav({ step, setStep, last }: { step: number; setStep: (n: number) => void; last: number }) {
  return (
    <Stack direction="row" spacing={1} sx={{ justifyContent: "space-between", pt: 1 }}>
      <Button onClick={() => setStep(step - 1)} disabled={step === 0}>Back</Button>
      {step < last && <Button variant="contained" onClick={() => setStep(step + 1)}>Next</Button>}
    </Stack>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Paper sx={{ p: { xs: 2, sm: 3 } }}>
      <Typography variant="subtitle1" component="h2" sx={{ fontWeight: 600, mb: 1.5 }}>{title}</Typography>
      {children}
    </Paper>
  );
}

// Step 1: the schedule for each month — check and edit on screen, or by spreadsheet.
function SchedulesStep({ s, refresh }: { s: Submission; refresh: (next?: Submission) => void }) {
  const feedback = useFeedback();
  const [busy, setBusy] = useState<string | null>(null);
  const inputs = useRef<Record<string, HTMLInputElement | null>>({});

  async function upload(scheduleId: string, file: File) {
    setBusy(scheduleId);
    try {
      const out = await uploadPortalSchedule(scheduleId, file);
      feedback.success(out.error_count ? `Spreadsheet read — ${out.error_count} row(s) need fixing.` : "Spreadsheet read — every row checks out.");
      refresh();
    } catch (e) {
      feedback.error(e instanceof Error ? e.message : "Couldn't read the spreadsheet.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <Stack spacing={2}>
      <Typography color="text.secondary">
        Each schedule is prefilled with your active members at the amounts their salary on record gives — EE and ER from the category rates,
        GLA, brokerage and admin from your employer's rates. Change what's different on screen, or download the spreadsheet, fill it in and
        upload it. Rows marked NEW joined this month; AMEND means a salary or details change this month.
      </Typography>
      {s.schedules.map((sch) => (
        <Paper key={sch.id} variant="outlined" sx={{ p: 2 }}>
          <Stack direction={{ xs: "column", md: "row" }} spacing={2} sx={{ justifyContent: "space-between" }}>
            <Box>
              <Typography sx={{ fontWeight: 600 }}>{formatPeriod(sch.month)} · {sch.reference}</Typography>
              <Typography variant="body2" color="text.secondary">
                {sch.line_count} member{sch.line_count === 1 ? "" : "s"} · contributions {formatMoney(sch.total)} · GLA, brokerage, admin{" "}
                {formatMoney(sch.total_charges)} · <b>total {formatMoney(String(Number(sch.total) + Number(sch.total_charges)))}</b>
              </Typography>
              <Stack direction="row" spacing={1} sx={{ mt: 1 }}>
                {sch.error_count > 0 && <StatusChip status="rejected" tone="error" label={`${sch.error_count} row${sch.error_count === 1 ? "" : "s"} to fix`} />}
                {sch.error_count === 0 && sch.warning_count > 0 && <StatusChip status="pending" tone="warning" label={`${sch.warning_count} warning${sch.warning_count === 1 ? "" : "s"}`} />}
                {sch.error_count === 0 && sch.warning_count === 0 && sch.line_count > 0 && <StatusChip status="active" tone="success" label="Every row checks out" />}
              </Stack>
            </Box>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={1} sx={{ alignItems: { sm: "flex-start" } }}>
              <Button variant="outlined" component={RouterLink} to={`/po/schedules/${sch.id}`}>Check and edit on screen</Button>
              <Button onClick={() => downloadScheduleSpreadsheet(sch.id, sch.month).catch((e) => feedback.error(e.message))}>Download spreadsheet</Button>
              <Button onClick={() => inputs.current[sch.id]?.click()} disabled={busy === sch.id}>{busy === sch.id ? "Reading…" : "Upload spreadsheet"}</Button>
              <input ref={(el) => { inputs.current[sch.id] = el; }} type="file" hidden accept=".xlsx,.csv"
                onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) upload(sch.id, f); }} />
            </Stack>
          </Stack>
        </Paper>
      ))}
    </Stack>
  );
}

// Step 2: the payment and its proof.
function PaymentStep({ s, refresh }: { s: Submission; refresh: (next?: Submission) => void }) {
  const feedback = useFeedback();
  const [v, setV] = useState({
    amount: s.amount ?? s.due, payment_date: s.payment_date ?? todayIso(), payment_method: (s.payment_method ?? "eft") as PaymentMethod,
    payer_reference: s.payer_reference ?? "", notes: s.notes ?? "",
  });
  const [saving, setSaving] = useState(false);
  const [attaching, setAttaching] = useState(false);
  const amount = v.amount.replace(/,/g, "").trim();
  const diff = Number(amount) - Number(s.due);
  const saved = s.amount !== null && Number(s.amount) === Number(amount) && s.payment_date === v.payment_date && s.payment_method === v.payment_method &&
    (s.payer_reference ?? "") === v.payer_reference.trim() && (s.notes ?? "") === v.notes.trim();

  async function save() {
    setSaving(true);
    try {
      const next = await saveSubmissionPayment(s.id, {
        amount: amount || null, payment_date: v.payment_date || null, payment_method: v.payment_method,
        payer_reference: v.payer_reference.trim() || null, notes: v.notes.trim() || null,
      });
      refresh(next);
      feedback.success("Payment details saved.");
    } catch (e) {
      feedback.error(e instanceof Error ? e.message : "Couldn't save the payment.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Stack spacing={2}>
      <Alert severity="info">
        Due for {monthsLabel(s)}: <b>{formatMoney(s.due)}</b> — contributions {formatMoney(s.contributions)} plus GLA, brokerage and admin{" "}
        {formatMoney(s.charges)}. Pay it into the fund's collection account, then give the details here.
      </Alert>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
        <TextField label="Amount paid (MWK)" value={v.amount} onChange={(e) => setV({ ...v, amount: e.target.value })} inputMode="decimal" required fullWidth
          helperText={amount && Math.abs(diff) > 0.005 ? `${formatMoney(String(Math.abs(diff)))} ${diff < 0 ? "less" : "more"} than due — members are credited once payments match the schedule` : undefined}
          error={!!amount && Math.abs(diff) > 0.005} />
        <TextField label="Payment date" type="date" value={v.payment_date} onChange={(e) => setV({ ...v, payment_date: e.target.value })} required fullWidth
          slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: todayIso() } }} />
      </Stack>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
        <TextField select label="Paid by" value={v.payment_method} onChange={(e) => setV({ ...v, payment_method: e.target.value as PaymentMethod })} fullWidth>
          {(Object.keys(PAYMENT_METHOD_LABELS) as PaymentMethod[]).map((m) => <MenuItem key={m} value={m}>{PAYMENT_METHOD_LABELS[m]}</MenuItem>)}
        </TextField>
        <TextField label="Your reference" value={v.payer_reference} onChange={(e) => setV({ ...v, payer_reference: e.target.value })} fullWidth
          helperText="As it shows on the bank transfer" />
      </Stack>
      <TextField label="Note (optional)" value={v.notes} onChange={(e) => setV({ ...v, notes: e.target.value })} multiline minRows={2} />
      <Box>
        <Button variant={saved ? "outlined" : "contained"} onClick={save} disabled={saving || !(Number(amount) > 0) || !v.payment_date}>
          {saving ? "Saving…" : saved ? "Saved" : "Save payment details"}
        </Button>
      </Box>
      <FilePick label="Proof of payment" required filename={s.proof_filename} maxBytes={MAX_PROOF_BYTES} busy={attaching}
        help="The bank slip or transfer confirmation: a PDF or a photo, up to 10 MB."
        onView={() => viewSubmissionProof(s.id).catch((e) => feedback.error(e.message))}
        onPick={async (f) => {
          setAttaching(true);
          try {
            refresh(await attachSubmissionProof(s.id, f));
            feedback.success("Proof of payment attached.");
          } finally {
            setAttaching(false);
          }
        }} />
    </Stack>
  );
}

// Step 3: new members' documents (required when anyone on the schedule is NEW).
function DocumentsStep({ s, refresh }: { s: Submission; refresh: (next?: Submission) => void }) {
  const feedback = useFeedback();
  const [attaching, setAttaching] = useState(false);
  if (s.new_members.length === 0) {
    return <Alert severity="success">Nobody on the schedule is new this month, so there are no documents to attach.</Alert>;
  }
  return (
    <Stack spacing={2}>
      <Typography>
        {s.new_members.length} member{s.new_members.length === 1 ? " is" : "s are"} new on the schedule. Attach their signed application forms and
        copies of their IDs — one combined file is fine.
      </Typography>
      <Box component="ul" sx={{ m: 0, pl: 3 }}>
        {s.new_members.map((m) => <li key={m}><Typography>{m}</Typography></li>)}
      </Box>
      <FilePick label="New members' documents" required filename={s.documents_filename} maxBytes={MAX_DOCUMENT_BYTES} busy={attaching}
        help="Application forms and ID copies: a PDF or photos, up to 20 MB."
        onView={() => viewSubmissionDocuments(s.id).catch((e) => feedback.error(e.message))}
        onPick={async (f) => {
          setAttaching(true);
          try {
            refresh(await attachSubmissionDocuments(s.id, f));
            feedback.success("Documents attached.");
          } finally {
            setAttaching(false);
          }
        }} />
    </Stack>
  );
}

function Summary({ s }: { s: Submission }) {
  const rows: [string, ReactNode][] = [
    ["Contributions for", `${s.kind === "arrears" ? "Arrears — " : ""}${monthsLabel(s)}`],
    ["Members", `${s.lines} line${s.lines === 1 ? "" : "s"}`],
    ["Contributions", formatMoney(s.contributions)],
    ["GLA, brokerage, admin", formatMoney(s.charges)],
    ["Total due", <b key="due">{formatMoney(s.due)}</b>],
    ["Paid", s.amount ? `${formatMoney(s.amount)} by ${PAYMENT_METHOD_LABELS[s.payment_method ?? "eft"]} on ${formatDate(s.payment_date)}` : "—"],
    ["Your reference", s.payer_reference ?? "—"],
    ["Proof of payment", s.proof_filename ?? "—"],
    ["New members' documents", s.new_members.length ? (s.documents_filename ?? "—") : "None needed"],
  ];
  return (
    <Box component="dl" sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", sm: "220px 1fr" }, columnGap: 2, rowGap: 0.75, m: 0 }}>
      {rows.map(([k, v]) => (
        <Box key={k} sx={{ display: "contents" }}>
          <Typography component="dt" color="text.secondary">{k}</Typography>
          <Typography component="dd" sx={{ m: 0, overflowWrap: "anywhere" }}>{v}</Typography>
        </Box>
      ))}
    </Box>
  );
}

const STEPS = ["Schedule", "Payment", "New members' documents", "Check and send"];

// The officer's contributions for a month (or arrears): schedule → payment + proof → documents → one code.
export function PoSubmissionPage() {
  const { submissionId = "" } = useParams();
  const query = useSubmission(submissionId);
  const qc = useQueryClient();
  const navigate = useNavigate();
  const feedback = useFeedback();
  const narrow = useMediaQuery((t: Theme) => t.breakpoints.down("sm"));
  const [step, setStep] = useState(0);
  const [sending, setSending] = useState(false);

  if (query.isLoading) return <LoadingState />;
  if (query.error || !query.data) {
    return <Alert severity="error" action={<Button color="inherit" onClick={() => query.refetch()}>Try again</Button>}>{query.error?.message ?? "Couldn't load it."}</Alert>;
  }
  const s = query.data;

  function refresh(next?: Submission) {
    if (next) qc.setQueryData(poKeys.submission(s.id), next);
    else qc.invalidateQueries({ queryKey: poKeys.submission(s.id) });
    qc.invalidateQueries({ queryKey: ["po", "remittances"] });
    qc.invalidateQueries({ queryKey: ["po", "draft-submission"] });
  }

  const header = (
    <>
      <Breadcrumbs>
        <Link component={RouterLink} to="/po" underline="hover" color="inherit">My schemes</Link>
        <Link component={RouterLink} to={schemePath(s.scheme_id)} underline="hover" color="inherit">{s.scheme_name}</Link>
        <Typography color="text.primary">{s.kind === "arrears" ? "Arrears" : "Contributions"} {monthsLabel(s)}</Typography>
      </Breadcrumbs>
      <Stack direction="row" spacing={1} useFlexGap sx={{ alignItems: "center", flexWrap: "wrap" }}>
        <Typography variant="h1">{s.kind === "arrears" ? "Arrears" : "Contributions"} — {monthsLabel(s)}</Typography>
        <StatusChip status={s.status} label={{ draft: "Not sent yet", submitted: "Sent", cancelled: "Cancelled" }[s.status]}
          tone={{ draft: "warning", submitted: "info", cancelled: "default" }[s.status] as "warning" | "info" | "default"} />
      </Stack>
    </>
  );

  if (s.status !== "draft") {
    return (
      <Stack spacing={2}>
        {header}
        {s.status === "submitted" ? (
          <Alert severity="success" action={s.receipt_id ? (
            <Button color="inherit" onClick={() => openPaymentDocument(s.receipt_id!).catch((e) => feedback.error(e.message))}>Acknowledgement (PDF)</Button>
          ) : undefined}>
            Sent {s.submitted_at ? formatDateTime(s.submitted_at) : ""} — reference <b>{s.notice_number}</b>. Received, pending confirmation:{" "}
            {BRAND.administrator} confirms the payment in the bank, then credits the members.
          </Alert>
        ) : (
          <Alert severity="info">This submission was cancelled. Nothing was sent.</Alert>
        )}
        <Section title="What was sent"><Summary s={s} /></Section>
        <Section title="Schedules">
          <Stack spacing={1}>
            {s.schedules.map((sch) => (
              <Stack key={sch.id} direction={{ xs: "column", sm: "row" }} spacing={1} sx={{ justifyContent: "space-between" }}>
                <Link component={RouterLink} to={`/po/schedules/${sch.id}`} underline="hover">{formatPeriod(sch.month)} · {sch.reference}</Link>
                <StatusChip status={sch.status} label={SCHEDULE_TEXT[sch.status].label} tone={SCHEDULE_TEXT[sch.status].tone} />
              </Stack>
            ))}
          </Stack>
        </Section>
        {s.receipt_id && <Box><Button component={RouterLink} to={`/po/remittances/${s.receipt_id}`}>Open the payment</Button></Box>}
      </Stack>
    );
  }

  const done = [s.errors === 0 && s.lines > 0, !!s.amount && !!s.proof_filename, s.new_members.length === 0 || !!s.documents_filename, false];

  return (
    <Stack spacing={2}>
      {header}
      <Paper sx={{ p: { xs: 1.5, sm: 2 } }}>
        <Stepper nonLinear activeStep={step} orientation={narrow ? "vertical" : "horizontal"}>
          {STEPS.map((label, i) => (
            <Step key={label} completed={done[i]}>
              <StepButton color="inherit" onClick={() => setStep(i)}>{label}</StepButton>
            </Step>
          ))}
        </Stepper>
      </Paper>
      <Section title={`${step + 1}. ${STEPS[step]}`}>
        {step === 0 && <SchedulesStep s={s} refresh={refresh} />}
        {step === 1 && <PaymentStep key={s.id} s={s} refresh={refresh} />}
        {step === 2 && <DocumentsStep s={s} refresh={refresh} />}
        {step === 3 && (
          <Stack spacing={2}>
            <Summary s={s} />
            {s.problems.length > 0 ? (
              <Alert severity="warning">
                Before sending:
                <Box component="ul" sx={{ m: 0, pl: 3 }}>{s.problems.map((p) => <li key={p}>{p}</li>)}</Box>
              </Alert>
            ) : (
              <Alert severity="success">Everything is ready. Sending needs the code we email you; you'll get one acknowledgement for it all.</Alert>
            )}
            <Box>
              <Button variant="contained" size="large" disabled={s.problems.length > 0} onClick={() => setSending(true)}>Send contributions</Button>
            </Box>
          </Stack>
        )}
        <StepNav step={step} setStep={setStep} last={STEPS.length - 1} />
      </Section>
      <Box>
        <Button color="error" onClick={async () => {
          if (!window.confirm("Cancel this submission? Its draft schedules are thrown away; nothing has been sent.")) return;
          try {
            await cancelSubmission(s.id);
            refresh();
            feedback.success("Submission cancelled.");
            navigate(schemePath(s.scheme_id));
          } catch (e) {
            feedback.error(e instanceof Error ? e.message : "Couldn't cancel it.");
          }
        }}>
          Cancel submission
        </Button>
      </Box>
      {sending && (
        <RemitCodeDialog title="Send contributions" confirmLabel="Send" onClose={() => setSending(false)}
          onConfirm={async (code) => {
            const out = await sendSubmission(s.id, code);
            refresh(out);
            setSending(false);
            feedback.success(`Sent — reference ${out.notice_number}. Received, pending confirmation.`);
          }}>
          <Typography>
            {s.kind === "arrears" ? "Arrears for " : ""}{monthsLabel(s)}: {s.lines} member lines, {formatMoney(s.due)} due; payment of{" "}
            {formatMoney(s.amount)} with proof{s.documents_filename ? " and the new members' documents" : ""}. Once sent it can't be changed here.
          </Typography>
        </RemitCodeDialog>
      )}
    </Stack>
  );
}
