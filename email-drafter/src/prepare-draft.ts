/**
 * One-step create draft: from DraftOutreachEmails result + chosen variation + to email
 * → returns { to, subject, body } ready for Inbox MCP create_draft.
 */
import type { DraftOutreachResult, EmailVariation } from "./types.js";

export type PrepareDraftInput = {
  draftResult: string; // JSON from DraftOutreachEmails
  variationIndex: number; // 0, 1, or 2
  toEmail: string;
  subjectOverride?: string;
  bodyOverride?: string;
};

export type PrepareDraftOutput = {
  to: string;
  subject: string;
  body: string;
  companyName: string;
  variationIndex: number;
  forCreateDraft: true;
};

function parseDraftResult(raw: string): DraftOutreachResult {
  const parsed = JSON.parse(raw) as unknown;
  const o = parsed as Record<string, unknown>;
  if (!o?.variations || !Array.isArray(o.variations) || o.variations.length === 0) {
    throw new Error("draftResult must be the JSON from DraftOutreachEmails (with variations array).");
  }
  return {
    companyName: String(o.companyName ?? ""),
    variations: o.variations as EmailVariation[],
    productPitch: o.productPitch as string | undefined,
  };
}

export function prepareOutreachDraft(input: PrepareDraftInput): PrepareDraftOutput {
  const { draftResult, variationIndex, toEmail, subjectOverride, bodyOverride } = input;
  const result = parseDraftResult(draftResult);
  const idx = Math.max(0, Math.min(2, Math.floor(Number(variationIndex))));
  const variation = result.variations[idx];
  if (!variation) throw new Error("Variation not found.");
  const to = (toEmail || "").trim();
  if (!to || !to.includes("@")) throw new Error("toEmail is required and must be a valid email.");
  return {
    to,
    subject: (subjectOverride || variation.subject || "").trim() || "Follow-up",
    body: (bodyOverride || variation.body || "").trim() || "",
    companyName: result.companyName,
    variationIndex: idx,
    forCreateDraft: true,
  };
}
