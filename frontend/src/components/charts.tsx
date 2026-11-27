// Small chart kit for the dashboards: stat tiles, monthly bars (stacked, with an
// optional target tick) and horizontal bar lists. Plain SVG/HTML on theme tokens —
// no chart library. Every chart has a hover tooltip and a screen-reader table.
import { useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { Link as RouterLink } from "react-router-dom";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import Skeleton from "@mui/material/Skeleton";
import Stack from "@mui/material/Stack";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { alpha, useTheme } from "@mui/material/styles";
import { visuallyHidden } from "@mui/utils";
import { formatPeriod } from "../utils/date";
import { formatMoney } from "../utils/format";

const COMPACT = new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 });
export const compact = (n: number) => COMPACT.format(n);
const WHOLE = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });

/** A tile amount: "MWK" small, the whole-kwacha figure large, never wrapping mid-number. */
export function TileMoney({ value }: { value: string | number | null | undefined }) {
  return (
    <Box component="span" sx={{ whiteSpace: "nowrap" }}>
      <Box component="span" sx={{ fontSize: "0.6em", fontWeight: 500, mr: 0.5, color: "text.secondary" }}>MWK</Box>
      {WHOLE.format(Math.round(Number(value ?? 0)))}
    </Box>
  );
}

const num = (v: string | number | null | undefined) => (v === null || v === undefined || v === "" ? 0 : Number(v));

// ---- stat tile ----------------------------------------------------------------------------

export function StatTile({ label, value, hint, loading, to, action, tone }: {
  label: string; value: ReactNode; hint?: ReactNode; loading?: boolean; to?: string; action?: string;
  tone?: "error" | "warning" | "success";
}) {
  return (
    <Paper sx={{ p: 2.5, height: "100%" }}>
      <Stack spacing={0.75} sx={{ height: "100%" }}>
        <Typography variant="body2" color="text.secondary">{label}</Typography>
        {loading ? (
          <Skeleton width={120} height={40} />
        ) : (
          <Typography component="p" sx={{ fontSize: "1.6rem", fontWeight: 600, lineHeight: 1.2, fontVariantNumeric: "tabular-nums",
            color: tone ? `${tone}.main` : "text.primary", overflowWrap: "anywhere" }}>
            {value}
          </Typography>
        )}
        {hint && <Typography variant="body2" color="text.secondary">{hint}</Typography>}
        {to && action && (
          <Button component={RouterLink} to={to} size="small" sx={{ alignSelf: "flex-start", mt: "auto !important", px: 0 }}>
            {action}
          </Button>
        )}
      </Stack>
    </Paper>
  );
}

export function ChartCard({ title, subtitle, children, action }: { title: string; subtitle?: string; children: ReactNode; action?: ReactNode }) {
  return (
    <Paper sx={{ p: 2.5, height: "100%" }}>
      <Stack direction="row" spacing={2} sx={{ justifyContent: "space-between", alignItems: "flex-start", mb: 1.5 }}>
        <Box>
          <Typography variant="h3" component="h2" sx={{ fontSize: "1rem", fontWeight: 600 }}>{title}</Typography>
          {subtitle && <Typography variant="body2" color="text.secondary">{subtitle}</Typography>}
        </Box>
        {action}
      </Stack>
      {children}
    </Paper>
  );
}

// ---- monthly bars ---------------------------------------------------------------------------

export type Series = { key: string; label: string; tone: "primary" | "secondary" | "info" | "success" };
export type MonthDatum = { month: string; [key: string]: string | number | null };

function useWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => setWidth(Math.floor(e.contentRect.width)));
    ro.observe(el);
    setWidth(Math.floor(el.getBoundingClientRect().width));
    return () => ro.disconnect();
  }, []);
  return [ref, width] as const;
}

function niceMax(v: number) {
  if (v <= 0) return 1;
  const p = 10 ** Math.floor(Math.log10(v));
  const n = v / p;
  return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * p;
}

function shortMonth(iso: string, showYear: boolean) {
  const [y, m] = iso.split("-").map(Number);
  const name = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][m - 1];
  return showYear ? `${name} ${String(y).slice(2)}` : name;
}

/** Bars per month, stacked when several series are given; `target` draws a tick per month (e.g. expected). */
export function MonthlyBars({ data, series, target, height = 220, label }: {
  data: MonthDatum[]; series: Series[]; target?: { key: string; label: string }; height?: number; label: string;
}) {
  const theme = useTheme();
  const [ref, width] = useWidth<HTMLDivElement>();
  const left = 48, right = 8, topPad = 8, bottom = 24;
  const plotW = Math.max(width - left - right, 10), plotH = height - topPad - bottom;
  const totals = data.map((d) => series.reduce((s, x) => s + Math.max(num(d[x.key]), 0), 0));
  const max = niceMax(Math.max(...totals, ...(target ? data.map((d) => num(d[target.key])) : [0]), 0));
  const slot = plotW / Math.max(data.length, 1);
  const barW = Math.max(Math.min(slot * 0.6, 36), 4);
  const y = (v: number) => topPad + plotH - (v / max) * plotH;
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((f) => f * max);
  // Label every Nth month so labels never touch (about 40px each), counting back from the latest month.
  const step = Math.max(1, Math.ceil(40 / slot));
  const fill = (t: Series["tone"]) => theme.palette[t].main;

  return (
    <Box>
      <Stack direction="row" spacing={2} sx={{ flexWrap: "wrap", mb: 1 }} aria-hidden>
        {series.map((s) => (
          <Stack key={s.key} direction="row" spacing={0.75} sx={{ alignItems: "center" }}>
            <Box sx={{ width: 12, height: 12, borderRadius: 0.5, bgcolor: fill(s.tone) }} />
            <Typography variant="caption" color="text.secondary">{s.label}</Typography>
          </Stack>
        ))}
        {target && (
          <Stack direction="row" spacing={0.75} sx={{ alignItems: "center" }}>
            <Box sx={{ width: 14, height: 0, borderTop: 2, borderColor: "text.primary" }} />
            <Typography variant="caption" color="text.secondary">{target.label}</Typography>
          </Stack>
        )}
      </Stack>
      <Box ref={ref} sx={{ width: "100%" }}>
        {width > 0 && (
          <svg width={width} height={height} role="img" aria-label={label} style={{ display: "block" }}>
            {ticks.map((t) => (
              <g key={t}>
                <line x1={left} x2={width - right} y1={y(t)} y2={y(t)} stroke={theme.palette.divider} />
                <text x={left - 6} y={y(t) + 4} textAnchor="end" fontSize={11} fill={theme.palette.text.secondary}>{compact(t)}</text>
              </g>
            ))}
            {data.map((d, i) => {
              const cx = left + slot * i + slot / 2;
              let acc = 0;
              const parts = series.map((s) => {
                const v = Math.max(num(d[s.key]), 0);
                const y0 = y(acc), y1 = y(acc + v);
                acc += v;
                return { s, v, y0, y1 };
              });
              const visible = parts.filter((p) => p.v > 0);
              const tgt = target ? num(d[target.key]) : null;
              const tip = (
                <Box>
                  <Typography variant="caption" sx={{ fontWeight: 600, display: "block" }}>{formatPeriod(d.month)}</Typography>
                  {series.map((s) => (
                    <Typography key={s.key} variant="caption" sx={{ display: "block" }}>{s.label}: {formatMoney(d[s.key])}</Typography>
                  ))}
                  {target && <Typography variant="caption" sx={{ display: "block" }}>{target.label}: {formatMoney(d[target.key])}</Typography>}
                </Box>
              );
              return (
                <Tooltip key={d.month} title={tip} placement="top" arrow>
                  <g>
                    <rect x={cx - slot / 2} y={topPad} width={slot} height={plotH} fill="transparent" />
                    {visible.map((p, j) => {
                      const top = j === visible.length - 1;
                      const h = Math.max(p.y0 - p.y1 - (j > 0 ? 2 : 0), 1);
                      return top ? (
                        <path key={p.s.key} fill={fill(p.s.tone)}
                          d={`M${cx - barW / 2} ${p.y1 + h}V${p.y1 + Math.min(4, h)}q0 -4 4 -4h${barW - 8}q4 0 4 4V${p.y1 + h}z`} />
                      ) : (
                        <rect key={p.s.key} x={cx - barW / 2} y={p.y1} width={barW} height={h} fill={fill(p.s.tone)} />
                      );
                    })}
                    {tgt !== null && tgt > 0 && (
                      <line x1={cx - barW / 2 - 4} x2={cx + barW / 2 + 4} y1={y(tgt)} y2={y(tgt)} stroke={theme.palette.text.primary} strokeWidth={2} />
                    )}
                    {(data.length - 1 - i) % step === 0 && (
                      <text x={cx} y={height - 6} textAnchor="middle" fontSize={11} fill={theme.palette.text.secondary}>
                        {shortMonth(d.month, i === 0 || d.month.slice(5, 7) === "01")}
                      </text>
                    )}
                  </g>
                </Tooltip>
              );
            })}
            <line x1={left} x2={width - right} y1={y(0)} y2={y(0)} stroke={theme.palette.text.secondary} />
          </svg>
        )}
      </Box>
      <table style={visuallyHidden}>
        <caption>{label}</caption>
        <thead><tr><th>Month</th>{series.map((s) => <th key={s.key}>{s.label}</th>)}{target && <th>{target.label}</th>}</tr></thead>
        <tbody>
          {data.map((d) => (
            <tr key={d.month}>
              <td>{formatPeriod(d.month)}</td>
              {series.map((s) => <td key={s.key}>{formatMoney(d[s.key])}</td>)}
              {target && <td>{formatMoney(d[target.key])}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </Box>
  );
}

// ---- horizontal bar list --------------------------------------------------------------------

export function BarList({ rows, tone = "primary", format = formatMoney, empty }: {
  rows: { label: ReactNode; value: number | string; hint?: ReactNode; key?: string }[];
  tone?: "primary" | "warning" | "error" | "info"; format?: (v: number | string) => string; empty?: string;
}) {
  const theme = useTheme();
  const max = Math.max(...rows.map((r) => num(r.value)), 0);
  if (!rows.length || max === 0) return <Typography variant="body2" color="text.secondary">{empty ?? "Nothing to show."}</Typography>;
  return (
    <Stack spacing={1.25} component="ul" sx={{ listStyle: "none", m: 0, p: 0 }}>
      {rows.map((r, i) => {
        const pct = (num(r.value) / max) * 100;
        return (
          <Box component="li" key={r.key ?? i}>
            <Stack direction="row" spacing={1} sx={{ justifyContent: "space-between", alignItems: "baseline" }}>
              <Typography variant="body2" sx={{ minWidth: 0, overflowWrap: "anywhere" }}>{r.label}</Typography>
              <Typography variant="body2" sx={{ fontWeight: 600, fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap" }}>{format(r.value)}</Typography>
            </Stack>
            <Box sx={{ mt: 0.5, height: 8, borderRadius: 1, bgcolor: alpha(theme.palette[tone].main, 0.12) }}>
              <Box sx={{ width: `${Math.max(pct, num(r.value) > 0 ? 2 : 0)}%`, height: "100%", borderRadius: 1, bgcolor: `${tone}.main` }} />
            </Box>
            {r.hint && <Typography variant="caption" color="text.secondary">{r.hint}</Typography>}
          </Box>
        );
      })}
    </Stack>
  );
}

/** A big percentage with a bar beneath, e.g. collection rate. */
export function RateMeter({ rate, caption }: { rate: number | null; caption: ReactNode }) {
  const theme = useTheme();
  const v = rate === null ? 0 : Math.min(Math.max(rate, 0), 100);
  const tone = rate === null ? "info" : rate >= 95 ? "success" : rate >= 75 ? "warning" : "error";
  return (
    <Box>
      <Typography component="p" sx={{ fontSize: "2.25rem", fontWeight: 600, lineHeight: 1.1, fontVariantNumeric: "tabular-nums" }}>
        {rate === null ? "—" : `${rate.toFixed(1)}%`}
      </Typography>
      <Box sx={{ mt: 1, height: 10, borderRadius: 1, bgcolor: alpha(theme.palette[tone].main, 0.15) }} role="presentation">
        <Box sx={{ width: `${v}%`, height: "100%", borderRadius: 1, bgcolor: `${tone}.main` }} />
      </Box>
      <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>{caption}</Typography>
    </Box>
  );
}
