import { describe, expect, it } from "vitest";
import { dueDayFromDate, dueDayLabel, firstDueDate, followingMonth, LAST_DAY } from "./schemeLabels";

describe("contribution due day", () => {
  it("labels the last day of the month in words", () => {
    expect(dueDayLabel(14)).toBe("14th of the following month");
    expect(dueDayLabel(LAST_DAY)).toBe("last day of the following month");
  });

  it("finds the following month, across the year end", () => {
    expect(followingMonth("2026-11-01")).toMatchObject({ first: "2026-12-01", last: "2026-12-31" });
    expect(followingMonth("2026-12-01")).toMatchObject({ first: "2027-01-01", last: "2027-01-31" });
    expect(followingMonth("2028-01-01").last).toBe("2028-02-29");
  });

  it("turns a due day into the first due date and back", () => {
    expect(firstDueDate("2026-11-01", 14)).toBe("2026-12-14");
    expect(firstDueDate("2027-01-01", LAST_DAY)).toBe("2027-02-28");
    expect(dueDayFromDate("2027-02-28")).toBe(LAST_DAY);
    expect(dueDayFromDate("2026-12-31")).toBe(LAST_DAY);
    expect(dueDayFromDate("2026-12-14")).toBe(14);
  });
});
