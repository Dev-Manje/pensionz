import { describe, expect, it } from "vitest";
import { newPasswordProblem } from "./NewPasswordFields";

describe("newPasswordProblem", () => {
  it("asks for 12 characters with capitals, small letters and a number", () => {
    expect(newPasswordProblem("Short1aA", "")).toMatch(/12 characters/);
    expect(newPasswordProblem("alllowercase123", "")).toMatch(/capital/);
    expect(newPasswordProblem("ALLUPPERCASE123", "")).toMatch(/capital/);
    expect(newPasswordProblem("NoNumbersInThisOne", "")).toMatch(/number/);
  });

  it("accepts a strong password and checks the confirmation", () => {
    expect(newPasswordProblem("Blue-Kettle-Runs-42", "")).toBeNull();
    expect(newPasswordProblem("Blue-Kettle-Runs-42", "Blue-Kettle-Runs-42")).toBeNull();
    expect(newPasswordProblem("Blue-Kettle-Runs-42", "Other")).toMatch(/match/);
  });
});
