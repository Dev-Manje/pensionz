import { Link as RouterLink } from "react-router-dom";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Divider from "@mui/material/Divider";
import Paper from "@mui/material/Paper";
import Skeleton from "@mui/material/Skeleton";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import AssignmentLateOutlinedIcon from "@mui/icons-material/AssignmentLateOutlined";
import HourglassEmptyOutlinedIcon from "@mui/icons-material/HourglassEmptyOutlined";
import InfoOutlinedIcon from "@mui/icons-material/InfoOutlined";
import TaskAltOutlinedIcon from "@mui/icons-material/TaskAltOutlined";
import type { Task } from "../api/tasks";
import { useMyTasks } from "../queries/tasks";
import { formatDate } from "../utils/date";

const STATE = {
  action: { icon: AssignmentLateOutlinedIcon, color: "warning.dark", label: "To do" },
  waiting: { icon: HourglassEmptyOutlinedIcon, color: "info.main", label: "Waiting" },
  info: { icon: InfoOutlinedIcon, color: "text.secondary", label: "For information" },
} as const;

function Row({ t }: { t: Task }) {
  const s = STATE[t.state];
  const Icon = s.icon;
  return (
    <Stack direction={{ xs: "column", sm: "row" }} spacing={{ xs: 1, sm: 2 }} sx={{ py: 1.5, alignItems: { sm: "center" } }}>
      <Stack direction="row" spacing={1.5} sx={{ flex: 1, minWidth: 0, alignItems: "flex-start" }}>
        <Icon sx={{ color: s.color, mt: "2px", flexShrink: 0 }} aria-label={s.label} />
        <Box sx={{ minWidth: 0 }}>
          <Typography sx={{ fontWeight: t.state === "action" ? 600 : 400, overflowWrap: "anywhere" }}>{t.title}</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ overflowWrap: "anywhere" }}>
            {t.detail}
            {t.date && t.kind !== "remittance.send" ? ` · ${formatDate(t.date)}` : ""}
          </Typography>
        </Box>
      </Stack>
      <Button component={RouterLink} to={t.link} variant={t.state === "action" ? "contained" : "outlined"} size="small"
        sx={{ alignSelf: { xs: "flex-start", sm: "center" }, flexShrink: 0, minHeight: 36 }}>
        {t.action}
      </Button>
    </Stack>
  );
}

// "Your tasks": what is waiting for the signed-in person — first thing on every landing page (UAT 2026-11-18).
export function TaskList({ title = "Your tasks" }: { title?: string }) {
  const query = useMyTasks();
  const tasks = query.data ?? [];
  const todo = tasks.filter((t) => t.state === "action").length;
  const groups = Array.from(new Set(tasks.map((t) => t.group)));

  return (
    <Paper sx={{ p: { xs: 2, sm: 2.5 } }} component="section" aria-label={title}>
      <Stack direction="row" spacing={1} sx={{ alignItems: "center", mb: 1 }}>
        <Typography variant="subtitle1" component="h2" sx={{ fontWeight: 600 }}>{title}</Typography>
        {!query.isLoading && todo > 0 && <Chip size="small" color="warning" label={`${todo} to do`} />}
      </Stack>
      {query.isLoading && <Stack spacing={1}>{[0, 1, 2].map((i) => <Skeleton key={i} height={48} />)}</Stack>}
      {query.error && (
        <Alert severity="error" action={<Button color="inherit" size="small" onClick={() => query.refetch()}>Try again</Button>}>
          {query.error.message}
        </Alert>
      )}
      {!query.isLoading && !query.error && tasks.length === 0 && (
        <Stack direction="row" spacing={1.5} sx={{ alignItems: "center", py: 1 }}>
          <TaskAltOutlinedIcon color="success" />
          <Typography color="text.secondary">Nothing is waiting for you right now. New tasks appear here as they arrive.</Typography>
        </Stack>
      )}
      {groups.map((g) => (
        <Box key={g} sx={{ mt: 1 }}>
          <Typography variant="overline" color="text.secondary">{g}</Typography>
          <Stack divider={<Divider flexItem />}>
            {tasks.filter((t) => t.group === g).map((t) => <Row key={t.id} t={t} />)}
          </Stack>
        </Box>
      ))}
    </Paper>
  );
}
