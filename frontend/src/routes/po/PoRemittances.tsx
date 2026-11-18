import { useRef, useState } from "react";
import { Link as RouterLink, useNavigate } from "react-router-dom";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import Divider from "@mui/material/Divider";
import FormControlLabel from "@mui/material/FormControlLabel";
import Link from "@mui/material/Link";
import MenuItem from "@mui/material/MenuItem";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Checkbox from "@mui/material/Checkbox";
import Radio from "@mui/material/Radio";
import RadioGroup from "@mui/material/RadioGroup";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import useMediaQuery from "@mui/material/useMediaQuery";
import type { Theme } from "@mui/material/styles";
import { useQueryClient } from "@tanstack/react-query";
import { LoadingState } from "../../components/LoadingState";
import { StatusChip } from "../../components/StatusChip";
import { useFeedback } from "../../components/feedback/FeedbackProvider";
import { sendPaymentNotice, startSubmission, uploadPaymentProof, type NoticeInput } from "../../api/po";
import { PAYMENT_METHOD_LABELS, type PaymentMethod } from "../../api/receipts";
import type { RemittanceMonth, SubmissionKind } from "../../api/types";
import { useDraftSubmission, useRemittances } from "../../queries/po";
import { formatDate, formatPeriod, todayIso } from "../../utils/date";
import { formatMoney } from "../../utils/format";
import { PAYMENT_TEXT, SCHEDULE_TEXT, STAGE_TEXT, recentMonths } from "./poLabels";
import { RemitCodeDialog } from "./RemitCodeDialog";

function lastMonth(): string {
  return recentMonths(new Date(), 2)[1];
}

// Starts the combined submission (UAT 2026-11-08): the month due, or several earlier months of arrears.
function StartSubmissionDialog({ schemeId, onClose }: { schemeId: string; onClose: () => void }) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const due = lastMonth();
  const earlier = recentMonths(new Date(), 14).filter((m) => m < due);
  const [kind, setKind] = useState<SubmissionKind>("normal");
  const [month, setMonth] = useState(due);
  const [arrears, setArrears] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const months = kind === "normal" ? [month] : arrears;

  async function go() {
    setError(null);
    setBusy(true);
    try {
      const sub = await startSubmission(schemeId, kind, months);
      queryClient.invalidateQueries({ queryKey: ["po"] });
      navigate(`/po/submissions/${sub.id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't start.");
      setBusy(false);
    }
  }

  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="sm">
      <DialogTitle>Send contributions</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          <Typography color="text.secondary">
            Three steps, sent together with one code: the <b>schedule</b> (who gets what), the <b>payment</b> with its proof, and the
            <b> new members' documents</b> if anyone joined.
          </Typography>
          <RadioGroup value={kind} onChange={(e) => setKind(e.target.value as SubmissionKind)}>
            <FormControlLabel value="normal" control={<Radio />} label={<span><b>Normal</b> — the month due ({formatPeriod(due)}) or another single month</span>} />
            <FormControlLabel value="arrears" control={<Radio />} label={<span><b>Arrears</b> — one or more earlier months not yet paid, with one payment</span>} />
          </RadioGroup>
          {kind === "normal" ? (
            <TextField select label="Contributions for" value={month} onChange={(e) => setMonth(e.target.value)}>
              {recentMonths(new Date()).map((m) => (
                <MenuItem key={m} value={m}>{formatPeriod(m)}{m === due ? " (due now)" : ""}</MenuItem>
              ))}
            </TextField>
          ) : (
            <Box>
              <Typography variant="body2" sx={{ mb: 0.5 }}>Months in arrears:</Typography>
              <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr 1fr", sm: "repeat(3, 1fr)" } }}>
                {earlier.map((m) => (
                  <FormControlLabel key={m} label={formatPeriod(m)} control={
                    <Checkbox checked={arrears.includes(m)} onChange={(e) => setArrears(e.target.checked ? [...arrears, m] : arrears.filter((x) => x !== m))} />
                  } />
                ))}
              </Box>
            </Box>
          )}
          <Typography variant="body2" color="text.secondary">
            Each month's schedule starts with every active member at the amounts their salary and rates give, including GLA, brokerage and admin.
          </Typography>
          {error && <Alert severity="error">{error}</Alert>}
        </Stack>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" onClick={go} disabled={busy || months.length === 0}>{busy ? "Starting…" : "Start"}</Button>
      </DialogActions>
    </Dialog>
  );
}

const MAX_PROOF_BYTES = 10 * 1024 * 1024;
const PROOF_TYPES = ["application/pdf", "image/jpeg", "image/png", "image/webp"];

function NoticeDialog({ schemeId, onClose }: { schemeId: string; onClose: () => void }) {
  const fullScreen = useMediaQuery((t: Theme) => t.breakpoints.down("sm"));
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const feedback = useFeedback();
  const [v, setV] = useState({ amount: "", payment_date: todayIso(), payment_method: "eft" as PaymentMethod, payer_reference: "", month: lastMonth(), notes: "" });
  const [confirming, setConfirming] = useState(false);
  // Proof of payment can go with the notice (UAT-018); it can still be added later on the payment's page.
  const [proof, setProof] = useState<File | null>(null);
  const [proofError, setProofError] = useState<string | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const amount = v.amount.replace(/,/g, "").trim();
  const valid = Number(amount) > 0 && !!v.payment_date && v.payment_date <= todayIso();
  const body: NoticeInput = {
    amount, payment_date: v.payment_date, payment_method: v.payment_method, payer_reference: v.payer_reference.trim() || null,
    contribution_month: v.month || null, notes: v.notes.trim() || null,
  };

  function pickProof(file: File | undefined) {
    setProofError(null);
    if (!file) return;
    if (file.size > MAX_PROOF_BYTES) {
      setProofError("The file is larger than 10 MB — attach a smaller scan or photo.");
      return;
    }
    if (!PROOF_TYPES.includes(file.type)) {
      setProofError("Attach a PDF or a photo (JPEG, PNG or WebP).");
      return;
    }
    setProof(file);
  }

  async function send(code: string) {
    const notice = await sendPaymentNotice(schemeId, body, code);
    let attached = false;
    if (proof) {
      try {
        await uploadPaymentProof(notice.id, proof);
        attached = true;
      } catch (e) {
        feedback.error(`Notice ${notice.notice_number} sent, but the proof of payment couldn't be attached (${e instanceof Error ? e.message : "upload failed"}). Attach it again on this page.`);
      }
    }
    queryClient.invalidateQueries({ queryKey: ["po"] });
    if (!proof || attached) {
      feedback.success(`Payment notice ${notice.notice_number} sent${attached ? " with the proof of payment" : ""} — received, pending confirmation.`);
    }
    navigate(`/po/remittances/${notice.id}`);
  }

  if (confirming) {
    return (
      <RemitCodeDialog title="Confirm the payment notice" confirmLabel="Send notice" onConfirm={send} onClose={() => setConfirming(false)}>
        <Typography>
          {formatMoney(amount)} paid by {PAYMENT_METHOD_LABELS[v.payment_method]} on {formatDate(v.payment_date)}
          {v.month ? `, for ${formatPeriod(v.month)} contributions` : ""}.
        </Typography>
        <Typography color="text.secondary">{proof ? `Proof of payment: ${proof.name}` : "No proof of payment attached — you can add it on the next page."}</Typography>
      </RemitCodeDialog>
    );
  }

  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="sm" fullScreen={fullScreen}>
      <DialogTitle>Tell us about a payment (payment only)</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          <Typography color="text.secondary">
            For a payment on its own — one payment covering several months, or a late part payment. To send a month's schedule with
            its payment, use “Send contributions” instead. We confirm the payment against the bank statement and send you a receipt.
          </Typography>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField label="Amount paid (MWK)" value={v.amount} onChange={(e) => setV({ ...v, amount: e.target.value })} inputMode="decimal" fullWidth autoFocus />
            <TextField label="Payment date" type="date" value={v.payment_date} onChange={(e) => setV({ ...v, payment_date: e.target.value })}
              slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: todayIso() } }} fullWidth />
          </Stack>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField select label="Paid by" value={v.payment_method} onChange={(e) => setV({ ...v, payment_method: e.target.value as PaymentMethod })} fullWidth>
              {(Object.keys(PAYMENT_METHOD_LABELS) as PaymentMethod[]).map((m) => (
                <MenuItem key={m} value={m}>
                  {PAYMENT_METHOD_LABELS[m]}
                </MenuItem>
              ))}
            </TextField>
            <TextField label="Your reference" value={v.payer_reference} onChange={(e) => setV({ ...v, payer_reference: e.target.value })}
              helperText="As it shows on the bank transfer" fullWidth />
          </Stack>
          <TextField select label="For contributions of" value={v.month} onChange={(e) => setV({ ...v, month: e.target.value })}>
            {recentMonths(new Date()).map((m) => (
              <MenuItem key={m} value={m}>
                {formatPeriod(m)}
              </MenuItem>
            ))}
            <MenuItem value="">Several months / not sure</MenuItem>
          </TextField>
          <TextField label="Note (optional)" value={v.notes} onChange={(e) => setV({ ...v, notes: e.target.value })} multiline minRows={2} />
          <Box>
            <Typography variant="subtitle2" component="h3">Proof of payment</Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
              The bank slip or transfer confirmation: a PDF or a photo, up to 10 MB. It helps us confirm the payment sooner.
            </Typography>
            <Stack direction="row" spacing={1} sx={{ alignItems: "center", flexWrap: "wrap" }} useFlexGap>
              <Button variant="outlined" onClick={() => fileInput.current?.click()}>{proof ? "Choose another file" : "Attach file"}</Button>
              {proof && (
                <>
                  <Typography sx={{ overflowWrap: "anywhere" }}>{proof.name}</Typography>
                  <Button size="small" onClick={() => setProof(null)}>Remove</Button>
                </>
              )}
              {!proof && <Typography variant="body2" color="text.secondary">Optional — you can also add it later.</Typography>}
            </Stack>
            <input ref={fileInput} type="file" hidden accept="application/pdf,image/jpeg,image/png,image/webp"
              onChange={(e) => { pickProof(e.target.files?.[0]); e.target.value = ""; }} />
            {proofError && <Alert severity="error" sx={{ mt: 1 }}>{proofError}</Alert>}
          </Box>
        </Stack>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" onClick={() => setConfirming(true)} disabled={!valid}>
          Continue
        </Button>
      </DialogActions>
    </Dialog>
  );
}

function MonthCard({ m }: { m: RemittanceMonth }) {
  const stage = STAGE_TEXT[m.stage];
  const outstanding = Number(m.schedule_total) - Number(m.paid) - Number(m.noted);
  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={1} sx={{ justifyContent: "space-between", alignItems: { sm: "center" }, mb: 1 }}>
        <Typography variant="subtitle1" component="h3" sx={{ fontWeight: 600 }}>
          {m.month ? `${formatPeriod(m.month)} contributions` : "Payments not linked to a month"}
        </Typography>
        {m.month && <StatusChip status={m.stage} label={stage.label} tone={stage.tone} sx={{ alignSelf: { xs: "flex-start", sm: "center" } }} />}
      </Stack>
      <Stack spacing={1} divider={<Divider flexItem />}>
        {m.schedules.map((s) => (
          <Stack key={s.id} direction={{ xs: "column", sm: "row" }} spacing={1} sx={{ justifyContent: "space-between" }}>
            <Box>
              <Link component={RouterLink} to={s.submission_id && s.status === "draft" ? `/po/submissions/${s.submission_id}` : `/po/schedules/${s.id}`}
                underline="hover" sx={{ fontWeight: 600 }}>
                Schedule {s.reference}
              </Link>
              {s.supplementary && " (supplementary)"}
              <Typography variant="body2" color="text.secondary">
                {s.line_count} member{s.line_count === 1 ? "" : "s"} · {formatMoney(String(Number(s.total) + Number(s.total_charges)))}
                {s.error_count > 0 && s.status === "draft" ? ` · ${s.error_count} row${s.error_count === 1 ? "" : "s"} to fix` : ""}
                {s.credited_at ? ` · credited ${formatDate(s.credited_at)}` : s.submitted_at ? ` · sent ${formatDate(s.submitted_at)}` : ""}
                {!s.from_portal ? " · prepared by your administrator" : ""}
              </Typography>
            </Box>
            <StatusChip status={s.status} label={SCHEDULE_TEXT[s.status].label} tone={SCHEDULE_TEXT[s.status].tone} sx={{ alignSelf: { xs: "flex-start", sm: "center" } }} />
          </Stack>
        ))}
        {m.payments.map((p) => (
          <Stack key={p.id} direction={{ xs: "column", sm: "row" }} spacing={1} sx={{ justifyContent: "space-between" }}>
            <Box>
              <Link component={RouterLink} to={`/po/remittances/${p.id}`} underline="hover" sx={{ fontWeight: 600 }}>
                {p.receipt_number ? `Receipt ${p.receipt_number}` : `Payment notice ${p.notice_number}`}
              </Link>
              <Typography variant="body2" color="text.secondary">
                {formatMoney(p.amount ?? p.notified_amount)} paid {formatDate(p.payment_date)}
                {p.rejection_reason ? ` · ${p.rejection_reason}` : ""}
              </Typography>
            </Box>
            <StatusChip status={p.status} label={PAYMENT_TEXT[p.status].label} tone={PAYMENT_TEXT[p.status].tone} sx={{ alignSelf: { xs: "flex-start", sm: "center" } }} />
          </Stack>
        ))}
        {m.schedules.length === 0 && m.payments.length === 0 && (
          <Typography variant="body2" color="text.secondary">
            Nothing sent yet. {stage.next}
          </Typography>
        )}
      </Stack>
      {m.month && m.schedules.length > 0 && outstanding > 0.005 && (
        <Typography variant="body2" sx={{ mt: 1, color: "warning.dark" }}>
          Payments cover {formatMoney(Number(m.paid) + Number(m.noted))} of the {formatMoney(m.schedule_total)} on the schedule —{" "}
          {formatMoney(outstanding)} still to pay.
        </Typography>
      )}
    </Paper>
  );
}

// The employer's remittances (FR-PRT-001): month by month, the schedules sent and
// the payments made, with where each has got to; start a schedule or a payment notice.
export function PoRemittances({ schemeId }: { schemeId: string }) {
  const query = useRemittances(schemeId);
  const draft = useDraftSubmission(schemeId);
  const navigate = useNavigate();
  const [dialog, setDialog] = useState<"submission" | "notice" | null>(null);

  return (
    <Stack spacing={2}>
      <Paper sx={{ p: { xs: 2, sm: 2.5 } }}>
        <Stack direction={{ xs: "column", sm: "row" }} spacing={1.5} sx={{ justifyContent: "space-between", alignItems: { sm: "center" } }}>
          <Typography color="text.secondary" sx={{ maxWidth: 560 }}>
            Each month: pay into the fund's bank account, then send the contributions — the schedule, the payment with its proof and any
            new members' documents, together.
          </Typography>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
            {draft.data ? (
              <Button variant="contained" onClick={() => navigate(`/po/submissions/${draft.data!.id}`)}>
                Continue sending ({draft.data.months.map((m) => formatPeriod(m)).join(", ")})
              </Button>
            ) : (
              <Button variant="contained" onClick={() => setDialog("submission")} disabled={draft.isLoading}>
                Send contributions
              </Button>
            )}
            <Button variant="outlined" onClick={() => setDialog("notice")}>
              Payment only
            </Button>
          </Stack>
        </Stack>
      </Paper>
      {query.isLoading && <LoadingState />}
      {query.error && (
        <Alert severity="error" action={<Button color="inherit" size="small" onClick={() => query.refetch()}>Try again</Button>}>
          {query.error.message}
        </Alert>
      )}
      {query.data?.map((m) => <MonthCard key={m.month ?? "none"} m={m} />)}
      {dialog === "submission" && <StartSubmissionDialog schemeId={schemeId} onClose={() => setDialog(null)} />}
      {dialog === "notice" && <NoticeDialog schemeId={schemeId} onClose={() => setDialog(null)} />}
    </Stack>
  );
}
