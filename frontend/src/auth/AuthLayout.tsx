import type { FormEvent, ReactNode } from "react";
import Box from "@mui/material/Box";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { BRAND } from "../brand";

// The centred card used by the signed-out pages (sign in, forgot / reset password).
export function AuthLayout({ children, onSubmit }: { children: ReactNode; onSubmit?: (e: FormEvent) => void }) {
  return (
    <Box
      sx={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        px: 2,
        background: `linear-gradient(180deg, ${BRAND.colors.authGradientTop} 0%, ${BRAND.colors.background} 100%)`,
      }}
    >
      <Paper component={onSubmit ? "form" : "div"} onSubmit={onSubmit} sx={{ p: { xs: 3, sm: 4 }, maxWidth: 420, width: "100%" }}>
        <Stack spacing={2.5}>
          <Box component="img" src={BRAND.logo} alt={BRAND.name} sx={{ height: 40, alignSelf: "flex-start", display: "block" }} />
          {children}
          <Stack direction="row" spacing={1} sx={{ alignItems: "center", pt: 1, color: "text.secondary" }}>
            <Typography variant="caption" sx={{ letterSpacing: "0.08em" }}>
              BY
            </Typography>
            <Box component="img" src={BRAND.vendorLogo} alt={BRAND.vendor} sx={{ height: 10, display: "block", opacity: 0.75 }} />
          </Stack>
        </Stack>
      </Paper>
    </Box>
  );
}
