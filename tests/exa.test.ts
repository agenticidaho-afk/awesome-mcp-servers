/**
 * Tests for Exa client and batch research. Run with: npx tsx --test tests/exa.test.ts
 */
import { describe, it } from "node:test";
import assert from "node:assert";
import { batchResearchCompanies } from "../src/exa.js";
import { prepareOutreachDraft } from "../email-drafter/src/prepare-draft.js";

describe("batchResearchCompanies", () => {
  it("returns empty reports and errors when companyNames empty after filter", async () => {
    const result = await batchResearchCompanies("fake-key", ["  ", ""], { delayMs: 1, maxCompanies: 5 });
    assert.deepStrictEqual(result.reports, []);
    assert.strictEqual(result.total, 0);
    assert(Array.isArray(result.errors));
  });
});

describe("prepareOutreachDraft", () => {
  it("returns to, subject, body and forCreateDraft from draftResult and variationIndex", () => {
    const draftResult = JSON.stringify({
      companyName: "Acme",
      variations: [
        { subject: "Subj 1", body: "Body 1", triggerUsed: "Trigger 1" },
        { subject: "Subj 2", body: "Body 2", triggerUsed: "Trigger 2" },
      ],
    });
    const out = prepareOutreachDraft({
      draftResult,
      variationIndex: 1,
      toEmail: "lead@acme.com",
    });
    assert.strictEqual(out.to, "lead@acme.com");
    assert.strictEqual(out.subject, "Subj 2");
    assert.strictEqual(out.body, "Body 2");
    assert.strictEqual(out.forCreateDraft, true);
    assert.strictEqual(out.companyName, "Acme");
  });

  it("throws when toEmail is invalid", () => {
    const draftResult = JSON.stringify({
      companyName: "Acme",
      variations: [{ subject: "S", body: "B", triggerUsed: "T" }],
    });
    assert.throws(
      () => prepareOutreachDraft({ draftResult, variationIndex: 0, toEmail: "" }),
      /toEmail/
    );
    assert.throws(
      () => prepareOutreachDraft({ draftResult, variationIndex: 0, toEmail: "no-at-sign" }),
      /toEmail/
    );
  });
});
