import { expect, test } from "vitest";
import {
  output,
  initial,
  normalizeRole,
  redact,
  titleFor,
  type Analysis,
  type Item,
} from "./data";
const d = {
  ...initial,
  text: "A website, please.",
  checked: ["site"],
  notes: "Awaiting sign-off",
};
const a = {
  groups: [{ name: "Scope" }],
  items: [
    {
      key: "site",
      field: "scope",
      label: "Deliverable",
      category: "Scope",
      status: "Confirmed",
      value: "website",
      evidence: [{ source: "request" }],
    },
    {
      key: "pages",
      field: "details",
      label: "Pages",
      category: "Scope",
      status: "Missing",
      value: "",
      ask: "How many pages?",
      evidence: [],
      origin: "Template",
    },
  ] as unknown as Item[],
  questions: ["pages"],
  checklist: ["site"],
  approved: false,
} as Analysis;
test("redact common identifiers", () =>
  expect(
    redact("Call +91 99999 11111 or a@test.com. See https://example.com"),
  ).toBe("Call [number] or [email]. See [link]"));
test("redact secrets", () =>
  expect(redact("password=supersecret")).toBe("[secret]"));
test("title comes from the stated scope", () =>
  expect(titleFor(d, a)).toBe("Website brief"));
test("legacy role values normalize to the current selector option", () =>
  expect(normalizeRole("Client / business owner")).toBe(
    "Client / small business owner",
  ));
test("copy confirmed checklist only", () =>
  expect(output(d, a, "Checklist")).toBe("[x] website"));
test("copy ranked questions alone", () =>
  expect(output(d, a, "Questions")).toBe("1. How many pages?"));
test("brief contains original, gaps, and separate notes", () => {
  const text = output(d, a, "Project brief");
  expect(text).toContain("“A website, please.”");
  expect(text).toContain("To be confirmed");
  expect(text).toContain("REVIEWER NOTES (unverified)");
});
