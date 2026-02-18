/**
 * Tests for email-drafter copywriter: parseJsonVariations.
 * Run: npm test
 */
import { describe, it } from "node:test";
import assert from "node:assert";
import { parseJsonVariations } from "../email-drafter/src/copywriter.js";

describe("parseJsonVariations", () => {
  it("parses valid JSON with variations array", () => {
    const raw = JSON.stringify({
      variations: [
        { subject: "Sub A", body: "Body A", triggerUsed: "Trigger A" },
        { subject: "Sub B", body: "Body B", triggerUsed: "Trigger B" },
      ],
    });
    const out = parseJsonVariations(raw);
    assert.strictEqual(out.length, 2);
    assert.strictEqual(out[0].subject, "Sub A");
    assert.strictEqual(out[0].body, "Body A");
    assert.strictEqual(out[1].subject, "Sub B");
  });

  it("strips markdown code fence", () => {
    const raw = "```json\n" + JSON.stringify({
      variations: [{ subject: "S", body: "B", triggerUsed: "T" }],
    }) + "\n```";
    const out = parseJsonVariations(raw);
    assert.strictEqual(out.length, 1);
    assert.strictEqual(out[0].subject, "S");
  });

  it("returns at most 3 variations", () => {
    const raw = JSON.stringify({
      variations: [
        { subject: "1", body: "1", triggerUsed: "1" },
        { subject: "2", body: "2", triggerUsed: "2" },
        { subject: "3", body: "3", triggerUsed: "3" },
        { subject: "4", body: "4", triggerUsed: "4" },
      ],
    });
    const out = parseJsonVariations(raw);
    assert.strictEqual(out.length, 3);
  });

  it("throws when variations missing", () => {
    assert.throws(
      () => parseJsonVariations(JSON.stringify({})),
      /missing or empty|variations/
    );
  });

  it("throws when variations empty array", () => {
    assert.throws(
      () => parseJsonVariations(JSON.stringify({ variations: [] })),
      /missing or empty|variations/
    );
  });

  it("defaults subject to Follow-up when empty", () => {
    const raw = JSON.stringify({
      variations: [{ subject: "", body: "B", triggerUsed: "T" }],
    });
    const out = parseJsonVariations(raw);
    assert.strictEqual(out[0].subject, "Follow-up");
  });
});
