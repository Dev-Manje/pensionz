// "14" → "14th of the following month"
export function ordinal(n: number): string {
  const tens = n % 100;
  const suffix = tens >= 11 && tens <= 13 ? "th" : ({ 1: "st", 2: "nd", 3: "rd" } as Record<number, string>)[n % 10] ?? "th";
  return `${n}${suffix}`;
}

/** A due day of 31 means the last day of the month (28/29 Feb, 30 Apr …), as the backend's arrears.due_date does. */
export const LAST_DAY = 31;

export function dueDayLabel(day: number): string {
  return day >= LAST_DAY ? "last day of the following month" : `${ordinal(day)} of the following month`;
}

const pad = (n: number) => String(n).padStart(2, "0");
const daysIn = (year: number, month: number) => new Date(year, month, 0).getDate(); // month is 1–12

/** The month after a contributions month ("2026-11-01" → first and last day of Dec 2026), as ISO dates. */
export function followingMonth(contributionMonth: string): { first: string; last: string; year: number; month: number } {
  const [y, m] = contributionMonth.split("-").map(Number);
  const year = m === 12 ? y + 1 : y;
  const month = m === 12 ? 1 : m + 1;
  return { first: `${year}-${pad(month)}-01`, last: `${year}-${pad(month)}-${pad(daysIn(year, month))}`, year, month };
}

/** The first due date: the due day in the month after the first contributions month. */
export function firstDueDate(contributionMonth: string, day: number): string {
  const { year, month } = followingMonth(contributionMonth);
  return `${year}-${pad(month)}-${pad(Math.min(day, daysIn(year, month)))}`;
}

/** The due day a picked due date stands for: the month's last day becomes LAST_DAY, so it stays the last day every month. */
export function dueDayFromDate(isoDate: string): number {
  const [y, m, d] = isoDate.split("-").map(Number);
  return d === daysIn(y, m) ? LAST_DAY : d;
}
