#!/usr/bin/env npx tsx
/**
 * Headless pipeline: research → draft → prepare for N companies.
 * Writes out/drafts.json and out/drafts.csv. Run in the cloud (cron, Lambda, GitHub Actions).
 * Env: EXA_API_KEY or PERPLEXITY_API_KEY, OPENAI_API_KEY or OPENROUTER_API_KEY,
 *      PIPELINE_COMPANIES (comma-separated) or PIPELINE_INPUT_FILE (path to file, one company per line),
 *      optional PIPELINE_PRODUCT_PITCH, PIPELINE_PROVIDER=exa|perplexity, PIPELINE_DELAY_MS.
 *      To email drafts to yourself (e.g. to hit Send from your phone): set PIPELINE_EMAIL_TO and RESEND_API_KEY (get one at resend.com). Optional: PIPELINE_EMAIL_FROM.
 */
import * as fs from "node:fs";
import * as path from "node:path";
import { researchCompanyTriggers } from "../src/exa.js";
import { researchCompanyTriggersPerplexity } from "../src/perplexity.js";
import { draftOutreachEmails } from "../email-drafter/src/copywriter.js";
import { prepareOutreachDraft } from "../email-drafter/src/prepare-draft.js";
import { getCompaniesFromEnv } from "./pipeline-utils.js";

const OUT_DIR = path.join(process.cwd(), "out");
const PRODUCT_FILE = path.join(process.cwd(), "content", "PRODUCT.md");
const DEFAULT_PITCH = "MCP that automates SOC2 evidence collection from GitHub and AWS";
const PLACEHOLDER_EMAIL = "FILL_IN_EMAIL@company.com"; // replace when you have the contact

function getDefaultPitch(): string {
  if (process.env.PIPELINE_PRODUCT_PITCH?.trim()) return process.env.PIPELINE_PRODUCT_PITCH.trim();
  try {
    if (fs.existsSync(PRODUCT_FILE)) {
      const content = fs.readFileSync(PRODUCT_FILE, "utf-8");
      const match = content.match(/One-line pitch[^\n]*\n[>\s]*([^\n#]+)/i) || content.match(/^>\s*([^\n]+)/m);
      if (match?.[1]) return match[1].trim();
    }
  } catch {
    /* ignore */
  }
  return DEFAULT_PITCH;
}

type ProductLinks = { calendar?: string; pricing?: string; roi?: string };

function getProductLinks(): ProductLinks {
  const out: ProductLinks = {};
  if (process.env.PIPELINE_CALENDLY_LINK?.trim()) out.calendar = process.env.PIPELINE_CALENDLY_LINK.trim();
  if (process.env.PIPELINE_PRICING_LINK?.trim()) out.pricing = process.env.PIPELINE_PRICING_LINK.trim();
  try {
    if (fs.existsSync(PRODUCT_FILE)) {
      const content = fs.readFileSync(PRODUCT_FILE, "utf-8");
      const demoMatch = content.match(/\*\*Demo\s*\/\s*calendar:\s*\*\*\s*(\S+)/i);
      if (demoMatch?.[1]) out.calendar = out.calendar || demoMatch[1].trim();
      const pricingMatch = content.match(/\*\*Landing\s*\/\s*pricing:\s*\*\*\s*(\S+)/i);
      if (pricingMatch?.[1]) out.pricing = out.pricing || pricingMatch[1].trim();
      const roiMatch = content.match(/\*\*ROI\s*or\s*case\s*study:\s*\*\*\s*(\S+)/i);
      if (roiMatch?.[1]) out.roi = roiMatch[1].trim();
    }
  } catch {
    /* ignore */
  }
  return out;
}

function appendProductLinksToBody(body: string, links: ProductLinks): string {
  const lines: string[] = [];
  if (body.trim()) lines.push(body.trim());
  if (links.calendar) lines.push(`\nBook a 15-min call: ${links.calendar}`);
  if (links.pricing) lines.push(`One-pager / pricing: ${links.pricing}`);
  if (links.roi) lines.push(`ROI / case study: ${links.roi}`);
  return lines.join("\n");
}

function delay(ms: number): Promise<void> {
  return new Promise((r) => setTimeout(r, ms));
}

function getCompanies(): string[] {
  try {
    return getCompaniesFromEnv({
      PIPELINE_INPUT_FILE: process.env.PIPELINE_INPUT_FILE,
      PIPELINE_INPUT_DIR: process.env.PIPELINE_INPUT_DIR,
      PIPELINE_COMPANIES: process.env.PIPELINE_COMPANIES,
      cwd: process.cwd(),
    });
  } catch (err) {
    console.error(err instanceof Error ? err.message : String(err));
    process.exit(1);
  }
}

async function main(): Promise<void> {
  const companies = getCompanies();
  if (companies.length === 0) {
    console.error("Set PIPELINE_COMPANIES (comma-separated) or PIPELINE_INPUT_FILE (path to file, one company per line).");
    process.exit(1);
  }

  const productPitch = getDefaultPitch();
  const provider = (process.env.PIPELINE_PROVIDER || "exa").trim().toLowerCase() === "perplexity" ? "perplexity" : "exa";
  const delayMs = Math.max(1000, parseInt(process.env.PIPELINE_DELAY_MS || "2000", 10));

  const exaKey = (process.env.EXA_API_KEY || "").trim();
  const perplexityKey = (process.env.PERPLEXITY_API_KEY || "").trim();
  if (provider === "perplexity" ? !perplexityKey : !exaKey) {
    console.error(provider === "perplexity" ? "PERPLEXITY_API_KEY required." : "EXA_API_KEY required.");
    process.exit(1);
  }
  if (!(process.env.OPENAI_API_KEY || process.env.OPENROUTER_API_KEY)?.trim()) {
    console.error("OPENAI_API_KEY or OPENROUTER_API_KEY required.");
    process.exit(1);
  }

  const productLinks = getProductLinks();
  const drafts: Array<{
    companyName: string;
    to: string;
    subject: string;
    subjectB?: string;
    body: string;
    triggerUsed?: string;
  }> = [];

  for (let i = 0; i < companies.length; i++) {
    const company = companies[i];
    if (i > 0) await delay(delayMs);
    try {
      const report = provider === "perplexity"
        ? await researchCompanyTriggersPerplexity(perplexityKey, company)
        : await researchCompanyTriggers(exaKey, company);
      const draftResult = await draftOutreachEmails(report, productPitch);
      const chosen = prepareOutreachDraft({
        draftResult: JSON.stringify(draftResult),
        variationIndex: 0,
        toEmail: PLACEHOLDER_EMAIL,
      });
      const bodyWithLinks = appendProductLinksToBody(chosen.body, productLinks);
      const subjectB = draftResult.variations[1]?.subject;
      drafts.push({
        companyName: company,
        to: chosen.to,
        subject: chosen.subject,
        subjectB,
        body: bodyWithLinks,
        triggerUsed: draftResult.variations[0]?.triggerUsed,
      });
      console.log(`OK: ${company}`);
    } catch (err) {
      console.error(`${company}: ${err instanceof Error ? err.message : err}`);
    }
  }

  fs.mkdirSync(OUT_DIR, { recursive: true });
  const jsonPath = path.join(OUT_DIR, "drafts.json");
  fs.writeFileSync(jsonPath, JSON.stringify(drafts, null, 2), "utf-8");
  console.log(`Wrote ${jsonPath}`);

  const csvRows = [
    "companyName,to,subject,subjectB,body,triggerUsed",
    ...drafts.map((d) =>
      [
        `"${(d.companyName || "").replace(/"/g, '""')}"`,
        `"${(d.to || "").replace(/"/g, '""')}"`,
        `"${(d.subject || "").replace(/"/g, '""')}"`,
        `"${(d.subjectB || "").replace(/"/g, '""')}"`,
        `"${(d.body || "").replace(/"/g, '""').replace(/\n/g, " ")}"`,
        `"${(d.triggerUsed || "").replace(/"/g, '""')}"`,
      ].join(",")
    ),
  ];
  const csvPath = path.join(OUT_DIR, "drafts.csv");
  fs.writeFileSync(csvPath, csvRows.join("\n"), "utf-8");
  console.log(`Wrote ${csvPath}`);

  // Optional: email drafts to PIPELINE_EMAIL_TO (e.g. so you can hit Send from your phone)
  const emailTo = process.env.PIPELINE_EMAIL_TO?.trim();
  const resendKey = process.env.RESEND_API_KEY?.trim();
  if (emailTo && resendKey && drafts.length > 0) {
    const from = process.env.PIPELINE_EMAIL_FROM?.trim() || "Outreach <onboarding@resend.dev>";
    const html = buildDraftsEmailHtml(drafts);
    const res = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${resendKey}`,
      },
      body: JSON.stringify({
        from,
        to: [emailTo],
        subject: `Outreach drafts: ${drafts.length} company draft(s) – review and send from your phone`,
        html,
      }),
    });
    if (!res.ok) {
      const err = await res.text();
      console.error("Failed to email drafts:", res.status, err);
    } else {
      console.log(`Emailed drafts to ${emailTo}`);
    }
  }
}

function buildDraftsEmailHtml(
  drafts: Array<{
    companyName: string;
    to: string;
    subject: string;
    subjectB?: string;
    body: string;
    triggerUsed?: string;
  }>
): string {
  const blocks = drafts.map((d) => {
    const mailto = `mailto:${encodeURIComponent(d.to)}?subject=${encodeURIComponent(d.subject)}&body=${encodeURIComponent(d.body)}`;
    return `
    <div style="margin:1.5em 0; padding:1em; border:1px solid #eee; border-radius:8px;">
      <p style="margin:0 0 0.5em; font-weight:bold;">${escapeHtml(d.companyName)}</p>
      <p style="margin:0 0 0.25em;"><strong>To:</strong> ${escapeHtml(d.to)}</p>
      <p style="margin:0 0 0.25em;"><strong>Subject A:</strong> ${escapeHtml(d.subject)}</p>
      ${d.subjectB ? `<p style="margin:0 0 0.25em;"><strong>Subject B (A/B test):</strong> ${escapeHtml(d.subjectB)}</p>` : ""}
      <p style="margin:0.5em 0 0; white-space:pre-wrap;">${escapeHtml(d.body)}</p>
      <p style="margin:0.5em 0 0;"><a href="${mailto}" style="display:inline-block; background:#222; color:#fff; padding:0.5em 1em; text-decoration:none; border-radius:6px;">Send this draft (opens Gmail)</a></p>
      <p style="margin:0.5em 0 0; font-size:0.9em; color:#666;">Or replace the To address and hit Reply/Forward. On your phone, tap the button to open your mail app with this draft.</p>
    </div>`;
  });
  return `
    <p>You have <strong>${drafts.length}</strong> outreach draft(s). Tap <strong>Send this draft</strong> to open Gmail (or your mail app) with To/Subject/Body filled—then fix the To and hit Send.</p>
    ${blocks.join("")}
    <p style="margin-top:1.5em; font-size:0.85em; color:#888;">Generated by Inception pipeline. Files in out/drafts.json and out/drafts.csv.</p>`;
}

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
