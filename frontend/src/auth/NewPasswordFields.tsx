import TextField from "@mui/material/TextField";

export const PASSWORD_RULE = "At least 12 characters, with capital and small letters and a number. Avoid common words and your name.";

// The server's rule (services/passwords.check_policy) as far as it can be told while typing; the server
// also refuses common words and the person's name. Returns why a new password isn't acceptable yet, or null.
export function newPasswordProblem(password: string, confirm: string): string | null {
  if (password.length < 12) return "Use at least 12 characters";
  if (!/[a-z]/.test(password) || !/[A-Z]/.test(password)) return "Include both capital and small letters";
  if (!/\d/.test(password)) return "Include at least one number";
  if (confirm && confirm !== password) return "The two passwords don't match";
  return null;
}

// "New password" + "Confirm new password", with the rule shown up front and
// errors only once the user has typed something.
export function NewPasswordFields({
  password,
  confirm,
  onPassword,
  onConfirm,
  label = "New password",
}: {
  password: string;
  confirm: string;
  onPassword: (v: string) => void;
  onConfirm: (v: string) => void;
  label?: string;
}) {
  const problem = password ? newPasswordProblem(password, "") : null;
  const mismatch = confirm.length > 0 && confirm !== password;
  return (
    <>
      <TextField
        label={label}
        type="password"
        autoComplete="new-password"
        value={password}
        onChange={(e) => onPassword(e.target.value)}
        error={!!problem}
        helperText={problem ?? PASSWORD_RULE}
        required
        fullWidth
      />
      <TextField
        label={`Confirm ${label.toLowerCase()}`}
        type="password"
        autoComplete="new-password"
        value={confirm}
        onChange={(e) => onConfirm(e.target.value)}
        error={mismatch}
        helperText={mismatch ? "The two passwords don't match" : " "}
        required
        fullWidth
      />
    </>
  );
}
