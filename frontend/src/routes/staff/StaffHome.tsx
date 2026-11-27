import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useAuth } from "../../auth/AuthContext";
import { TaskList } from "../../components/TaskList";
import { ManagementOverview } from "./ManagementOverview";

// Staff landing page: what needs this person's attention, then the overview of
// the funds they administer (assets, collections, arrears, work waiting).
export function StaffHome() {
  const { user } = useAuth();
  const firstName = user?.full_name.split(" ")[0] || "there";

  return (
    <Stack spacing={3}>
      <div>
        <Typography variant="h1" sx={{ mb: 0.5 }}>
          Hello, {firstName}
        </Typography>
        <Typography color="text.secondary">Here is what is waiting for you today, and how your funds stand.</Typography>
      </div>
      <TaskList />
      <ManagementOverview />
    </Stack>
  );
}
