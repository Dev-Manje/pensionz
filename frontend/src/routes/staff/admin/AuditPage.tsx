import { useState } from "react";
import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import MenuItem from "@mui/material/MenuItem";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TablePagination from "@mui/material/TablePagination";
import TableRow from "@mui/material/TableRow";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { DiffView } from "../../../components/DiffView";
import { PageHeader } from "../../../components/PageHeader";
import { ResponsiveTable } from "../../../components/ResponsiveTable";
import { TableStateRow } from "../../../components/TableStateRow";
import type { AuditEvent } from "../../../api/audit";
import { useAuditFilters, useAuditSearch } from "../../../queries/audit";
import { formatDateTime } from "../../../utils/date";

function words(value: string) {
  const text = value.replace(/[_.]/g, " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

const hasDetails = (e: AuditEvent) => !!(e.before || e.after);

function EventDialog({ event, onClose }: { event: AuditEvent; onClose: () => void }) {
  return (
    <Dialog open onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>{words(event.action)}</DialogTitle>
      <DialogContent>
        <Stack spacing={2}>
          <Typography variant="body2" color="text.secondary">
            {event.actor_name || event.actor_email || "System"}, {formatDateTime(event.created_at)}
            {event.ip_address ? `, from ${event.ip_address}` : ""}
            <br />
            {words(event.entity_type)}
            {event.entity_label ? `: ${event.entity_label}` : ""}
          </Typography>
          <DiffView after={event.after ?? event.before ?? {}} before={event.after ? event.before : null} beforeLabel="Before" afterLabel="After" />
        </Stack>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose}>Close</Button>
      </DialogActions>
    </Dialog>
  );
}

// Who did what, read-only (FR-SEC-003). The control behind adding users without a second approver.
export function AuditPage() {
  const [person, setPerson] = useState("");
  const [entityType, setEntityType] = useState("");
  const [action, setAction] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [page, setPage] = useState(0);
  const [pageSize, setPageSize] = useState(50);
  const [open, setOpen] = useState<AuditEvent | null>(null);

  const events = useAuditSearch({
    person: person.trim(), entity_type: entityType, action, date_from: dateFrom, date_to: dateTo, offset: page * pageSize, limit: pageSize,
  });
  const filters = useAuditFilters();
  const rows = events.data?.items ?? [];
  const filtered = !!(person.trim() || entityType || action || dateFrom || dateTo);

  function shortcut(type: string, act: string) {
    setEntityType(type);
    setAction(act);
    setPage(0);
  }

  function clear() {
    setPerson("");
    setDateFrom("");
    setDateTo("");
    shortcut("", "");
  }

  return (
    <>
      <PageHeader title="Audit" description="Who did what, when and from where. Records here can't be changed. ID and bank numbers are masked." />
      <Stack direction={{ xs: "column", md: "row" }} spacing={1.5} useFlexGap sx={{ mb: 1.5, flexWrap: "wrap" }}>
        <TextField label="Person (name or email)" size="small" value={person} onChange={(e) => { setPerson(e.target.value); setPage(0); }} sx={{ minWidth: 220 }} />
        <TextField select label="Record" size="small" value={entityType} onChange={(e) => { setEntityType(e.target.value); setPage(0); }} sx={{ minWidth: 180 }}>
          <MenuItem value="">All records</MenuItem>
          {(filters.data?.entity_types ?? []).map((t) => <MenuItem key={t} value={t}>{words(t)}</MenuItem>)}
        </TextField>
        <TextField select label="Action" size="small" value={action} onChange={(e) => { setAction(e.target.value); setPage(0); }} sx={{ minWidth: 200 }}>
          <MenuItem value="">All actions</MenuItem>
          {(filters.data?.actions ?? []).map((a) => <MenuItem key={a} value={a}>{words(a)}</MenuItem>)}
        </TextField>
        <TextField label="From" type="date" size="small" value={dateFrom} onChange={(e) => { setDateFrom(e.target.value); setPage(0); }} slotProps={{ inputLabel: { shrink: true } }} />
        <TextField label="To" type="date" size="small" value={dateTo} onChange={(e) => { setDateTo(e.target.value); setPage(0); }} slotProps={{ inputLabel: { shrink: true } }} />
      </Stack>
      <Stack direction="row" spacing={1} useFlexGap sx={{ mb: 2, flexWrap: "wrap" }}>
        <Button size="small" variant="outlined" onClick={() => shortcut("user", "created")}>New users</Button>
        <Button size="small" variant="outlined" onClick={() => shortcut("user", "updated")}>Changes to users</Button>
        {filtered && <Button size="small" onClick={clear}>Clear filters</Button>}
      </Stack>
      <Paper>
        <TableContainer>
          <ResponsiveTable size="small">
            <TableHead>
              <TableRow>
                <TableCell>When</TableCell>
                <TableCell>Who</TableCell>
                <TableCell>Action</TableCell>
                <TableCell>Record</TableCell>
                <TableCell>IP address</TableCell>
                <TableCell align="right">Details</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              <TableStateRow
                colSpan={6}
                loading={events.isLoading}
                error={events.error?.message ?? null}
                onRetry={() => events.refetch()}
                empty={filtered ? "Nothing matches these filters." : "Nothing has been recorded yet."}
                count={rows.length}
              />
              {rows.map((e) => (
                <TableRow key={e.id} hover>
                  <TableCell sx={{ whiteSpace: "nowrap" }}>{formatDateTime(e.created_at)}</TableCell>
                  <TableCell>{e.actor_name || e.actor_email || "System"}</TableCell>
                  <TableCell>{words(e.action)}</TableCell>
                  <TableCell>
                    {words(e.entity_type)}
                    {e.entity_label && <Typography variant="body2" color="text.secondary">{e.entity_label}</Typography>}
                  </TableCell>
                  <TableCell>{e.ip_address ?? "—"}</TableCell>
                  <TableCell align="right">
                    {hasDetails(e) ? <Button size="small" onClick={() => setOpen(e)}>View</Button> : "—"}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </ResponsiveTable>
        </TableContainer>
        <TablePagination component="div" count={events.data?.total ?? 0} page={page} rowsPerPage={pageSize} rowsPerPageOptions={[25, 50, 100]}
          onPageChange={(_, p) => setPage(p)} onRowsPerPageChange={(e) => { setPageSize(Number(e.target.value)); setPage(0); }} />
      </Paper>
      {open && <EventDialog event={open} onClose={() => setOpen(null)} />}
    </>
  );
}
