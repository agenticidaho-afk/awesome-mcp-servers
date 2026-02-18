/**
 * Perplexity API client for company research. Returns same PainPointReport shape as Exa.
 */
import type {
  PainPointReport,
  JobPostingItem,
  SecurityNewsItem,
  KeyContactItem,
} from "./exa.js";

const PERPLEXITY_BASE = "https://api.perplexity.ai";
const DEFAULT_MODEL = "sonar";

function isoNow(): string {
  return new Date().toISOString();
}

async function perplexityChat(apiKey: string, system: string, user: string): Promise<string> {
  const res = await fetch(`${PERPLEXITY_BASE}/chat/completions`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${apiKey}`,
    },
    body: JSON.stringify({
      model: process.env.PERPLEXITY_MODEL ?? DEFAULT_MODEL,
      messages: [
        { role: "system", content: system },
        { role: "user", content: user },
      ],
      max_tokens: 4096,
      temperature: 0.2,
    }),
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`Perplexity API error ${res.status}: ${errText || res.statusText}`);
  }
  const data = (await res.json()) as { choices?: Array<{ message?: { content?: string } }> };
  const content = data.choices?.[0]?.message?.content?.trim();
  if (!content) throw new Error("Perplexity returned empty content.");
  return content;
}

function parseReportFromContent(companyName: string, content: string): PainPointReport {
  const cleaned = content.replace(/^```\w*\n?|\n?```$/g, "").trim();
  let parsed: unknown;
  try {
    const match = cleaned.match(/\{[\s\S]*\}/);
    parsed = match ? JSON.parse(match[0]) : JSON.parse(cleaned);
  } catch {
    throw new Error("Could not parse Perplexity response as JSON.");
  }
  const o = parsed as Record<string, unknown>;
  const jobPostings = (Array.isArray(o.jobPostings) ? o.jobPostings : []).map(
    (j: Record<string, unknown>) =>
      ({
        title: String(j.title ?? ""),
        url: String(j.url ?? "#"),
        snippet: String(j.snippet ?? ""),
        relevance: String(j.relevance ?? "General"),
      }) satisfies JobPostingItem
  );
  const securityNews = (Array.isArray(o.securityNews) ? o.securityNews : []).map(
    (n: Record<string, unknown>) =>
      ({
        headline: String(n.headline ?? ""),
        url: String(n.url ?? "#"),
        date: n.date != null ? String(n.date) : null,
        snippet: String(n.snippet ?? ""),
      }) satisfies SecurityNewsItem
  );
  const keyContacts = (Array.isArray(o.keyContacts) ? o.keyContacts : []).map(
    (c: Record<string, unknown>) =>
      ({
        name: String(c.name ?? ""),
        title: String(c.title ?? ""),
        source: String(c.source ?? ""),
      }) satisfies KeyContactItem
  );
  const summaryTriggers =
    typeof o.summaryTriggers === "string"
      ? o.summaryTriggers
      : "Research completed; use job postings and news for personalized outreach.";
  const warmthScore: "high" | "medium" | "low" =
    jobPostings.length >= 3 && keyContacts.length >= 1
      ? "high"
      : jobPostings.length >= 1 || keyContacts.length >= 1 || securityNews.length >= 1
        ? "medium"
        : "low";
  return {
    companyName,
    researchedAt: isoNow(),
    jobPostings,
    securityNews,
    keyContacts,
    summaryTriggers,
    warmthScore,
  };
}

/**
 * Research a company using Perplexity (web search). Returns Pain Point Report.
 */
export async function researchCompanyTriggersPerplexity(
  apiKey: string,
  companyName: string
): Promise<PainPointReport> {
  const company = companyName.trim();
  if (!company) throw new Error("Company name is required.");
  const system = `You are a research assistant. Output valid JSON only, no markdown code fence. Use this exact structure:
{
  "jobPostings": [ { "title": "...", "url": "...", "snippet": "...", "relevance": "Compliance / SOC2 or AI / ML or General" } ],
  "securityNews": [ { "headline": "...", "url": "...", "date": "YYYY-MM-DD or null", "snippet": "..." } ],
  "keyContacts": [ { "name": "...", "title": "...", "source": "url or LinkedIn" } ],
  "summaryTriggers": "One sentence summary of triggers for outreach."
}
Limit: up to 10 job postings, 5 security news, 5 key contacts. Use real URLs when possible.`;
  const user = `Research the company "${company}". Find:
1) Recent job postings related to AI, compliance, SOC2, or security engineering.
2) Recent news about data breaches, security audits, or compliance at this company.
3) Names and titles of CTO, Head of AI, or VP Engineering if findable.
Return the JSON object only.`;
  const content = await perplexityChat(apiKey, system, user);
  return parseReportFromContent(company, content);
}
