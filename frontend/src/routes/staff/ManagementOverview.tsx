import { useState } from "react";
import { Link as RouterLink } from "react-router-dom";
import Alert from "@mui/material/Alert";
import Grid from "@mui/material/Grid";
import Link from "@mui/material/Link";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { BarList, ChartCard, MonthlyBars, RateMeter, StatTile, TileMoney } from "../../components/charts";
import { LoadingState } from "../../components/LoadingState";
import { ResponsiveTable } from "../../components/ResponsiveTable";
import { FUND_TYPE_LABELS, type FundType } from "../../api/types";
import { useFunds } from "../../queries/funds";
import { useManagementDashboard } from "../../queries/dashboards";
import { formatDate, formatPeriod } from "../../utils/date";
import { formatAmount, formatMoney } from "../../utils/format";

const n = (v: string | number) => Number(v);
const right = { textAlign: "right", fontVariantNumeric: "tabular-nums" } as const;

// Management overview (staff home): the funds the user administers at a glance —
// money under administration, collections against what employers owe, arrears and
// the work waiting. Every figure links to the screen it comes from.
export function ManagementOverview() {
  const funds = useFunds();
  const [fundId, setFundId] = useState("");
  const dash = useManagementDashboard(fundId || undefined);
  const d = dash.data;
  const w = d?.work;
  const loading = dash.isLoading;

  return (
    <Stack spacing={2}>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={2} sx={{ justifyContent: "space-between", alignItems: { sm: "center" } }}>
        <div>
          <Typography variant="h2" sx={{ fontSize: "1.25rem", fontWeight: 600 }}>Overview</Typography>
          <Typography variant="body2" color="text.secondary">
            {d ? `As at ${formatDate(d.as_at)} · ${d.fund_count} fund${d.fund_count === 1 ? "" : "s"}, ${d.employers} employers` : " "}
          </Typography>
        </div>
        <TextField select size="small" label="Fund" value={fundId} onChange={(e) => setFundId(e.target.value)} sx={{ minWidth: 260 }}
          slotProps={{ select: { displayEmpty: true }, inputLabel: { shrink: true } }}>
          <MenuItem value="">All your funds</MenuItem>
          {(funds.data ?? []).map((f) => <MenuItem key={f.id} value={f.id}>{f.code} — {f.name}</MenuItem>)}
        </TextField>
      </Stack>

      {dash.error && <Alert severity="error">{dash.error.message}</Alert>}
      {loading && <LoadingState />}
      {d && (
        <>
          <Grid container spacing={2}>
            <Grid size={{ xs: 12, sm: 6, lg: 2.4 }}>
              <StatTile label="Assets under administration" value={<TileMoney value={d.assets} />} hint="Members' balances in the ledger" />
            </Grid>
            <Grid size={{ xs: 12, sm: 6, lg: 2.4 }}>
              <StatTile label="Active members" value={d.members.active.toLocaleString("en-US")}
                hint={`${d.members.deferred} deferred · ${d.members.pensioners} pensioners`} to="/members" action="Members" />
            </Grid>
            <Grid size={{ xs: 12, sm: 6, lg: 2.4 }}>
              <StatTile label="Contributions this year" value={<TileMoney value={d.contributions_ytd} />}
                hint={`Bonus credited ${formatMoney(d.bonus_ytd)}`} />
            </Grid>
            <Grid size={{ xs: 12, sm: 6, lg: 2.4 }}>
              <StatTile label="Employer arrears" value={<TileMoney value={d.total_arrears} />} tone={n(d.total_arrears) > 0 ? "error" : undefined}
                hint="Past the due date" to="/contributions?tab=arrears" action="Arrears" />
            </Grid>
            <Grid size={{ xs: 12, sm: 6, lg: 2.4 }}>
              <StatTile label="Money not yet allocated" value={<TileMoney value={d.unallocated} />} tone={n(d.unallocated) > 0 ? "warning" : undefined}
                hint="Confirmed, waiting for a schedule" to="/contributions" action="Money received" />
            </Grid>
          </Grid>

          <Grid container spacing={2}>
            <Grid size={{ xs: 12, md: 8 }}>
              <ChartCard title="Contributions allocated against expected" subtitle="Last 12 contribution months, all employers">
                <MonthlyBars label="Contributions allocated and expected by month" data={d.history}
                  series={[{ key: "paid", label: "Allocated to members", tone: "primary" }]} target={{ key: "expected", label: "Expected" }} />
              </ChartCard>
            </Grid>
            <Grid size={{ xs: 12, md: 4 }}>
              <ChartCard title="Collection rate" subtitle={d.collection ? `${formatPeriod(d.collection.month)} contributions` : undefined}>
                <RateMeter rate={d.collection?.rate ? n(d.collection.rate) : null}
                  caption={d.collection ? `${formatMoney(d.collection.paid)} of ${formatMoney(d.collection.expected)} allocated` : "No contributions expected yet."} />
                <Typography variant="overline" component="h3" color="text.secondary" sx={{ display: "block", mt: 3 }}>Work waiting</Typography>
                <Stack spacing={0.75}>
                  <WorkLine count={w!.approvals} text="approvals for you" to="/approvals" />
                  <WorkLine count={w!.notices} text={`payment notices to confirm (${formatMoney(w!.notices_amount)})`} to="/contributions" />
                  <WorkLine count={w!.schedules_to_allocate} text="schedules to allocate" to="/contributions?tab=schedules" />
                  <WorkLine count={w!.kyc_reviews_due} text="employer KYC reviews due in 60 days" to="/kyc" />
                </Stack>
              </ChartCard>
            </Grid>
          </Grid>

          <Grid container spacing={2}>
            <Grid size={{ xs: 12, md: 6 }}>
              <ChartCard title="Arrears by age" subtitle="Days past the due date">
                <BarList tone="error" empty="No arrears." rows={d.ageing.map((a) => ({ key: a.label, label: a.label, value: a.amount }))} />
              </ChartCard>
            </Grid>
            <Grid size={{ xs: 12, md: 6 }}>
              <ChartCard title="Employers with the most arrears">
                <BarList tone="warning" empty="No employer is in arrears."
                  rows={d.top_arrears.map((t) => ({
                    key: t.scheme_id, label: t.employer, value: t.amount,
                    hint: `${t.fund_name} · ${t.months} month${t.months === 1 ? "" : "s"} overdue`,
                  }))} />
              </ChartCard>
            </Grid>
          </Grid>

          {d.by_fund.length > 1 && (
            <ChartCard title="By fund">
              <ResponsiveTable size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Fund</TableCell>
                    <TableCell>Type</TableCell>
                    <TableCell sx={right}>Active members</TableCell>
                    <TableCell sx={right}>Assets (MWK)</TableCell>
                    <TableCell sx={right}>Arrears (MWK)</TableCell>
                    <TableCell sx={right}>Not allocated (MWK)</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {d.by_fund.map((f) => (
                    <TableRow key={f.fund_id} hover>
                      <TableCell>
                        <Link component={RouterLink} to={`/funds/${f.fund_id}`} underline="hover">{f.code}</Link> — {f.name}
                      </TableCell>
                      <TableCell>{FUND_TYPE_LABELS[f.fund_type as FundType] ?? f.fund_type}</TableCell>
                      <TableCell sx={right}>{f.active_members}</TableCell>
                      <TableCell sx={right}>{formatAmount(f.assets)}</TableCell>
                      <TableCell sx={right}>{formatAmount(f.arrears)}</TableCell>
                      <TableCell sx={right}>{formatAmount(f.unallocated)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </ResponsiveTable>
            </ChartCard>
          )}
        </>
      )}
    </Stack>
  );
}

function WorkLine({ count, text, to }: { count: number; text: string; to: string }) {
  return (
    <Typography variant="body2" color={count ? "text.primary" : "text.secondary"}>
      <Link component={RouterLink} to={to} underline="hover" sx={{ fontWeight: 600, mr: 0.75 }}>{count}</Link>
      {text}
    </Typography>
  );
}
