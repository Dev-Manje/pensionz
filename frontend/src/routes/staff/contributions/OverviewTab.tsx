import { Link as RouterLink } from "react-router-dom";
import Alert from "@mui/material/Alert";
import Grid from "@mui/material/Grid";
import Link from "@mui/material/Link";
import Stack from "@mui/material/Stack";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Typography from "@mui/material/Typography";
import type { RemittanceStage } from "../../../api/dashboards";
import { BarList, ChartCard, MonthlyBars, RateMeter, StatTile } from "../../../components/charts";
import { LoadingState } from "../../../components/LoadingState";
import { ResponsiveTable } from "../../../components/ResponsiveTable";
import { StatusChip } from "../../../components/StatusChip";
import type { StatusTone } from "../../../utils/labels";
import { TableStateRow } from "../../../components/TableStateRow";
import { useContributionsDashboard } from "../../../queries/dashboards";
import { formatDate, formatPeriod } from "../../../utils/date";
import { formatAmount, formatMoney } from "../../../utils/format";

// Staff wording for where each employer's month has got to.
const STAGE: Record<RemittanceStage, { label: string; tone: StatusTone }> = {
  allocated: { label: "Allocated", tone: "success" },
  awaiting_allocation: { label: "Schedule in, to allocate", tone: "info" },
  payment_only: { label: "Paid, no schedule", tone: "warning" },
  draft: { label: "Schedule not sent", tone: "warning" },
  not_started: { label: "Nothing received", tone: "default" },
};
const ORDER: RemittanceStage[] = ["not_started", "draft", "payment_only", "awaiting_allocation", "allocated"];
const right = { textAlign: "right", fontVariantNumeric: "tabular-nums" } as const;

// Contributions team: this month's remittances employer by employer, the queues
// to work through, and money confirmed over the last year.
export function OverviewTab({ fundId }: { fundId: string }) {
  const dash = useContributionsDashboard(fundId);
  const d = dash.data;
  if (dash.isLoading) return <LoadingState />;
  if (dash.error) return <Alert severity="error">{dash.error.message}</Alert>;
  if (!d) return null;
  const q = d.queues;
  const rows = [...d.employers].sort((a, b) => ORDER.indexOf(a.stage) - ORDER.indexOf(b.stage) || a.employer.localeCompare(b.employer));

  return (
    <Stack spacing={2}>
      <Grid container spacing={2}>
        <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
          <StatTile label="Payment notices to confirm" value={q.to_confirm.count} hint={formatMoney(q.to_confirm.amount)}
            to={`/contributions?fund=${fundId}&tab=receipts`} action="Money received" />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
          <StatTile label="Waiting for a checker" value={q.confirm_checker.count + q.allocation_checker.count}
            hint={`${q.confirm_checker.count} receipts · ${q.allocation_checker.count} allocations`} to="/approvals" action="Approvals" />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
          <StatTile label="Schedules to allocate" value={q.to_allocate.count} hint={formatMoney(q.to_allocate.amount)}
            to={`/contributions?fund=${fundId}&tab=schedules`} action="Schedules" />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
          <StatTile label="Money without an employer" value={q.unidentified.count} hint={formatMoney(q.unidentified.amount)}
            tone={q.unidentified.count ? "warning" : undefined} to={`/contributions?fund=${fundId}&tab=receipts`} action="Identify" />
        </Grid>
      </Grid>

      <Grid container spacing={2}>
        <Grid size={{ xs: 12, md: 4 }}>
          <ChartCard title={`${formatPeriod(d.month)} contributions`} subtitle="Allocated against expected, all employers">
            <RateMeter rate={d.rate ? Number(d.rate) : null} caption={`${formatMoney(d.allocated)} of ${formatMoney(d.expected)}`} />
            <Typography variant="overline" component="h3" color="text.secondary" sx={{ display: "block", mt: 3 }}>Employers by stage</Typography>
            <BarList format={(v) => String(v)} rows={[...ORDER].reverse().map((s) => ({ key: s, label: STAGE[s].label, value: d.stage_counts[s] ?? 0 }))} />
          </ChartCard>
        </Grid>
        <Grid size={{ xs: 12, md: 8 }}>
          <ChartCard title="Money confirmed by month" subtitle="Receipts confirmed against the bank, by value date">
            <MonthlyBars label="Money confirmed by month" data={d.receipts_by_month}
              series={[{ key: "amount", label: "Confirmed", tone: "primary" }]} />
          </ChartCard>
        </Grid>
      </Grid>

      <ChartCard title={`Employers — ${formatPeriod(d.month)}`} subtitle="Those still to send come first">
        <ResponsiveTable size="small">
          <TableHead>
            <TableRow>
              <TableCell>Employer</TableCell>
              <TableCell>Stage</TableCell>
              <TableCell>Due</TableCell>
              <TableCell sx={right}>Expected (MWK)</TableCell>
              <TableCell sx={right}>Allocated (MWK)</TableCell>
              <TableCell sx={right}>Total arrears (MWK)</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            <TableStateRow colSpan={6} count={rows.length} empty="No active employers in this fund." />
            {rows.map((r) => {
              const late = r.stage !== "allocated" && r.days_to_due < 0;
              return (
                <TableRow key={r.scheme_id} hover>
                  <TableCell>
                    <Link component={RouterLink} to={`/funds/${fundId}/employers/${r.scheme_id}`} underline="hover">{r.employer}</Link>
                    <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>{r.code}</Typography>
                  </TableCell>
                  <TableCell><StatusChip status={r.stage} label={STAGE[r.stage].label} tone={STAGE[r.stage].tone} /></TableCell>
                  <TableCell sx={{ color: late ? "error.main" : undefined, fontWeight: late ? 600 : undefined }}>
                    {formatDate(r.due_date)}{late && ` · ${-r.days_to_due} days late`}
                  </TableCell>
                  <TableCell sx={right}>{formatAmount(r.expected)}</TableCell>
                  <TableCell sx={right}>{formatAmount(r.allocated)}</TableCell>
                  <TableCell sx={{ ...right, color: Number(r.arrears) > 0 ? "error.main" : undefined }}>{formatAmount(r.arrears)}</TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </ResponsiveTable>
      </ChartCard>
    </Stack>
  );
}
