/**
 * Exa API client for company research: jobs, security news, key people.
 * Used by ResearchCompanyTriggers to build Pain Point Reports.
 */

const EXA_BASE = "https://api.exa.ai";

export type ExaSearchOptions = {
  query: string;
  category?: "company" | "research paper" | "news" | "tweet" | "personal site" | "financial report" | "people";
  numResults?: number;
  includeDomains?: string[];
  type?: "neural" | "auto" | "deep" | "fast" | "instant";
  contents?: {
    highlights?: { maxCharacters?: number; query?: string };
  };
};

export type ExaResult = {
  id: string;
  url: string;
  title: string | null;
  publishedDate: string | null;
  author: string | null;
  highlights?: string[];
  text?: string;
};

export type ExaSearchResponse = {
  results: ExaResult[];
  searchType?: string;
};

async function exaFetch<T>(apiKey: string, path: string, body: object): Promise<T> {
  const res = await fetch(`${EXA_BASE}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "x-api-key": apiKey,
    },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`Exa API error ${res.status}: ${errText || res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export async function exaSearch(apiKey: string, options: ExaSearchOptions): Promise<ExaSearchResponse> {
  const body: Record<string, unknown> = {
    query: options.query,
    type: options.type ?? "auto",
    numResults: Math.min(options.numResults ?? 10, 25),
    contents: options.contents ?? {
      highlights: { maxCharacters: 1500, query: options.query },
    },
  };
  if (options.category) body.category = options.category;
  if (options.includeDomains?.length) body.includeDomains = options.includeDomains;

  return exaFetch<ExaSearchResponse>(apiKey, "/search", body);
}

// --- Pain Point Report types (for LLM consumption)

export type JobPostingItem = {
  title: string;
  url: string;
  snippet: string;
  relevance: string;
};

export type SecurityNewsItem = {
  headline: string;
  url: string;
  date: string | null;
  snippet: string;
};

export type KeyContactItem = {
  name: string;
  title: string;
  source: string;
};

export type PainPointReport = {
  companyName: string;
  researchedAt: string;
  jobPostings: JobPostingItem[];
  securityNews: SecurityNewsItem[];
  keyContacts: KeyContactItem[];
  summaryTriggers: string;
  /** high = strong triggers (compliance/AI jobs + contacts); medium = some; low = few */
  warmthScore: "high" | "medium" | "low";
};

function isoNow(): string {
  return new Date().toISOString();
}

function snippetFromResult(r: ExaResult): string {
  if (r.highlights?.length) return r.highlights.join(" ").slice(0, 500);
  if (r.text) return r.text.slice(0, 500);
  return r.title ?? r.url;
}

function inferRelevance(title: string | null, highlights: string[] | undefined): string {
  const text = `${title ?? ""} ${(highlights ?? []).join(" ")}`.toLowerCase();
  if (/soc2|compliance|audit|evidence|security\s+engineer|compliance\s+manager/i.test(text))
    return "Compliance / SOC2";
  if (/ai\s+engineer|ml\s+engineer|head\s+of\s+ai|machine\s+learning|llm|agent/i.test(text))
    return "AI / ML";
  if (/data\s+engineer|data\s+privacy|gdpr/i.test(text)) return "Data / Privacy";
  return "General tech";
}

/**
 * Research a company and return a Pain Point Report for an LLM to analyze.
 * 1. Recent job postings related to AI or Compliance
 * 2. Recent news about data breaches or security audits
 * 3. Names of Head of AI or CTO (when findable)
 */
export async function researchCompanyTriggers(apiKey: string, companyName: string): Promise<PainPointReport> {
  const company = companyName.trim();
  if (!company) throw new Error("Company name is required.");

  const [jobsRes, newsRes, peopleRes] = await Promise.all([
    exaSearch(apiKey, {
      query: `${company} job openings hiring AI compliance SOC2 security engineer`,
      numResults: 15,
      type: "auto",
      contents: { highlights: { maxCharacters: 1200, query: "job role requirements responsibilities" } },
    }),
    exaSearch(apiKey, {
      query: `${company} data breach security audit compliance incident`,
      category: "news",
      numResults: 10,
      type: "auto",
      contents: { highlights: { maxCharacters: 1000, query: "breach audit compliance security" } },
    }),
    exaSearch(apiKey, {
      query: `${company} CTO Head of AI VP Engineering`,
      category: "people",
      numResults: 10,
      type: "auto",
      contents: { highlights: { maxCharacters: 800, query: "title role name" } },
    }),
  ]);

  const jobPostings: JobPostingItem[] = jobsRes.results.slice(0, 10).map((r) => ({
    title: r.title ?? "Job posting",
    url: r.url,
    snippet: snippetFromResult(r),
    relevance: inferRelevance(r.title, r.highlights),
  }));

  const securityNews: SecurityNewsItem[] = newsRes.results.map((r) => ({
    headline: r.title ?? "Security or compliance news",
    url: r.url,
    date: r.publishedDate ?? null,
    snippet: snippetFromResult(r),
  }));

  const keyContacts: KeyContactItem[] = [];
  const seen = new Set<string>();
  for (const r of peopleRes.results) {
    const name = r.author ?? r.title ?? null;
    const snippet = snippetFromResult(r);
    if (name && !seen.has(name)) {
      seen.add(name);
      keyContacts.push({
        name,
        title: snippet.slice(0, 120),
        source: r.url,
      });
    }
  }

  const triggers: string[] = [];
  if (jobPostings.some((j) => j.relevance.includes("Compliance") || j.relevance.includes("SOC2")))
    triggers.push("Hiring for compliance/SOC2 roles — good fit for SOC2 Evidence Collector MCP.");
  if (jobPostings.some((j) => j.relevance.includes("AI"))) triggers.push("Investing in AI/ML — open to agent/MCP tools.");
  if (securityNews.length > 0)
    triggers.push("Recent security/compliance visibility — may care about audit automation.");
  if (keyContacts.length > 0) triggers.push("Key contacts found — use for personalized outreach.");

  const summaryTriggers =
    triggers.length > 0 ? triggers.join(" ") : "No strong triggers from jobs or news; use general value proposition.";

  const warmthScore =
    triggers.length >= 2 && (jobPostings.length >= 3 || keyContacts.length >= 1)
      ? "high"
      : triggers.length >= 1 || jobPostings.length >= 1
        ? "medium"
        : "low";

  return {
    companyName: company,
    researchedAt: isoNow(),
    jobPostings,
    securityNews,
    keyContacts,
    summaryTriggers,
    warmthScore,
  };
}

/** Delay helper for rate limiting */
function delay(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export type BatchResearchOptions = {
  delayMs?: number;
  maxCompanies?: number;
};

/**
 * Research multiple companies with rate limiting. Returns array of Pain Point Reports.
 */
export async function batchResearchCompanies(
  apiKey: string,
  companyNames: string[],
  options: BatchResearchOptions = {}
): Promise<{ reports: PainPointReport[]; total: number; errors: { company: string; error: string }[] }> {
  const delayMs = Math.max(500, options.delayMs ?? 1500);
  const maxCompanies = Math.min(50, Math.max(1, options.maxCompanies ?? 50));
  const names = companyNames
    .map((n) => (n || "").trim())
    .filter(Boolean)
    .slice(0, maxCompanies);
  const reports: PainPointReport[] = [];
  const errors: { company: string; error: string }[] = [];
  for (let i = 0; i < names.length; i++) {
    if (i > 0) await delay(delayMs);
    try {
      const report = await researchCompanyTriggers(apiKey, names[i]);
      reports.push(report);
    } catch (err) {
      errors.push({ company: names[i], error: err instanceof Error ? err.message : String(err) });
    }
  }
  return { reports, total: reports.length, errors };
}
