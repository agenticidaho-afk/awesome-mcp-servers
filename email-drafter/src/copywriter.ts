/**
 * Copywriter Consultant: turns a Pain Point Report into 3 hyper-personalized email variations.
 * Uses an OpenAI-compatible API (OpenAI or OpenRouter).
 */

import type { PainPointReport, EmailVariation, DraftOutreachResult } from "./types.js";

const DEFAULT_MODEL = "gpt-4o-mini";
const OPENAI_BASE = "https://api.openai.com/v1";

function getApiConfig(): { apiKey: string; baseUrl: string; model: string } {
  const openRouterKey = (process.env.OPENROUTER_API_KEY ?? "").trim();
  const openAiKey = (process.env.OPENAI_API_KEY ?? "").trim();
  const useOpenRouter = openRouterKey.length >= 10;
  const apiKey = useOpenRouter ? openRouterKey : openAiKey;
  if (!apiKey || apiKey.length < 10) {
    throw new Error(
      "OPENAI_API_KEY or OPENROUTER_API_KEY must be set. Get a key from platform.openai.com or openrouter.ai"
    );
  }
  const baseUrl = useOpenRouter
    ? "https://openrouter.ai/api/v1"
    : (process.env.OPENAI_BASE_URL ?? OPENAI_BASE);
  const model = process.env.EMAIL_DRAFTER_MODEL ?? DEFAULT_MODEL;
  return { apiKey, baseUrl, model };
}

function buildPrompt(report: PainPointReport, productPitch: string): string {
  const jobsSummary =
    report.jobPostings.length > 0
      ? report.jobPostings
          .slice(0, 5)
          .map((j) => `- ${j.title} (${j.relevance}): ${j.snippet.slice(0, 200)}...`)
          .join("\n")
      : "No job postings found.";
  const newsSummary =
    report.securityNews.length > 0
      ? report.securityNews
          .slice(0, 3)
          .map((n) => `- ${n.headline} (${n.date ?? "recent"}): ${n.snippet.slice(0, 150)}...`)
          .join("\n")
      : "No security/compliance news found.";
  const contactsSummary =
    report.keyContacts.length > 0
      ? report.keyContacts.map((c) => `- ${c.name}: ${c.title}`).join("\n")
      : "No specific contacts found.";
  const firstName =
    report.keyContacts[0]?.name?.split(/\s+/)[0] ?? "there";

  return `You are a B2B outreach copywriter. Draft exactly 3 short email variations for a cold outreach.

**Company:** ${report.companyName}
**Product pitch to weave in:** ${productPitch}
**Summary triggers from research:** ${report.summaryTriggers}

**Job postings (use specific role/title in at least one variation):**
${jobsSummary}

**Security/compliance news (mention only if relevant):**
${newsSummary}

**Possible contacts (use first name when available):**
${contactsSummary}

**Rules for each email:**
1. Exactly 3 sentences in the body. No "I hope this finds you well."
2. Sentence 1: Reference something specific — a job role they're hiring for, or a recent headline — to show you did your homework.
3. Sentence 2: Propose the specific MCP/tool: e.g. "I built an MCP that automates [X] from your GitHub and AWS" (adapt to the product pitch).
4. Sentence 3: One low-friction question, e.g. "Would this save your team time?" or "Worth a 15-min call to see if it fits?"
5. Subject line: [Company Name] + [Specific hook], e.g. "[Company] + SOC2 evidence automation" or "[Company] + your Compliance hire".

Write your response as a single JSON object with this exact structure (no markdown, no code fence):
{"variations":[{"subject":"...","body":"...","triggerUsed":"one line describing which trigger you used"}, ...]}

You must return exactly 3 variations. Use "Hi [First name]" or "Hi [Name]" when a contact is available, otherwise "Hi there."`;
}

async function chatCompletion(
  apiKey: string,
  baseUrl: string,
  model: string,
  systemPrompt: string,
  userPrompt: string
): Promise<string> {
  const url = `${baseUrl.replace(/\/$/, "")}/chat/completions`;
  const res = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${apiKey}`,
      ...(url.includes("openrouter") ? { "HTTP-Referer": "https://github.com" } : {}),
    },
    body: JSON.stringify({
      model,
      messages: [
        { role: "system", content: systemPrompt },
        { role: "user", content: userPrompt },
      ],
      temperature: 0.7,
      max_tokens: 1500,
    }),
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`LLM API error ${res.status}: ${errText || res.statusText}`);
  }
  const data = (await res.json()) as { choices?: Array<{ message?: { content?: string } }> };
  const content = data.choices?.[0]?.message?.content?.trim();
  if (!content) throw new Error("LLM returned empty content.");
  return content;
}

export function parseJsonVariations(raw: string): EmailVariation[] {
  const cleaned = raw.replace(/^```\w*\n?|\n?```$/g, "").trim();
  let parsed: { variations?: EmailVariation[] };
  try {
    parsed = JSON.parse(cleaned) as { variations?: EmailVariation[] };
  } catch {
    const match = cleaned.match(/\{[\s\S]*\}/);
    if (match) parsed = JSON.parse(match[0]) as { variations?: EmailVariation[] };
    else throw new Error("Could not parse LLM response as JSON.");
  }
  const variations = parsed?.variations;
  if (!Array.isArray(variations) || variations.length === 0) {
    throw new Error("LLM response missing or empty 'variations' array.");
  }
  return variations.slice(0, 3).map((v) => ({
    subject: String(v?.subject ?? "").trim() || "Follow-up",
    body: String(v?.body ?? "").trim() || "",
    triggerUsed: String(v?.triggerUsed ?? "").trim() || "Research-based hook",
  }));
}

const SYSTEM_PROMPT = `You are a concise B2B cold-email copywriter. You output only valid JSON with no markdown code blocks. Each email must be exactly 3 sentences. Be specific to the company research; never generic.`;

/**
 * Draft 3 outreach email variations from a Pain Point Report.
 * Each variation: subject, body (3 sentences), triggerUsed.
 */
export async function draftOutreachEmails(
  report: PainPointReport,
  productPitch: string
): Promise<DraftOutreachResult> {
  const { apiKey, baseUrl, model } = getApiConfig();
  const userPrompt = buildPrompt(report, productPitch);
  const raw = await chatCompletion(apiKey, baseUrl, model, SYSTEM_PROMPT, userPrompt);
  const variations = parseJsonVariations(raw);
  return {
    companyName: report.companyName,
    variations,
    productPitch: productPitch || undefined,
  };
}
