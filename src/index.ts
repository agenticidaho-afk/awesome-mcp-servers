#!/usr/bin/env node
/**
 * Company Deep-Dive MCP Server (stdio).
 * Tool: ResearchCompanyTriggers — takes a company name, returns a Pain Point Report
 * (job postings AI/Compliance, security/breach news, Head of AI/CTO contacts) for LLM analysis.
 */

import * as readline from "node:readline";
import { researchCompanyTriggers, batchResearchCompanies } from "./exa.js";
import { researchCompanyTriggersPerplexity } from "./perplexity.js";

const SERVER_NAME = "company-deep-dive-mcp";
const SERVER_VERSION = "0.1.0";
const TOOL_ERROR_MESSAGE = "Tool execution failed.";
const MAX_JSON_LINE_BYTES = 512 * 1024;
const MAX_COMPANY_NAME_LEN = 200;
const MAX_BATCH_COMPANIES = 50;

const TOOLS = [
  {
    name: "ResearchCompanyTriggers",
    description:
      "Research a company and return a Pain Point Report for an LLM to analyze. Takes a company name and returns: " +
      "1) Recent job postings related to AI or Compliance. 2) Recent news about data breaches or security audits. " +
      "3) Names/titles of Head of AI or CTO when findable. Use provider 'exa' (default) or 'perplexity'.",
    inputSchema: {
      type: "object" as const,
      properties: {
        companyName: { type: "string", description: "Name of the company to research (e.g. 'Stripe', 'Notion')." },
        provider: {
          type: "string",
          enum: ["exa", "perplexity"],
          description: "Research provider: exa (default) or perplexity. Set EXA_API_KEY or PERPLEXITY_API_KEY.",
        },
      },
      required: ["companyName"] as string[],
    },
  },
  {
    name: "BatchResearchCompanies",
    description:
      "Research multiple companies with rate limiting. Input: companyNames (array of strings), optional delayMs (default 1500), maxCompanies (default 50, max 50). " +
      "Returns reports array (Pain Point Report per company) and any errors. Use for 20–50 high-value targets in one go.",
    inputSchema: {
      type: "object" as const,
      properties: {
        companyNames: {
          type: "array",
          items: { type: "string" },
          description: "List of company names to research.",
        },
        delayMs: { type: "number", description: "Delay between each company in ms (default 1500, min 500)." },
        maxCompanies: { type: "number", description: "Max companies to process (default 50, max 50)." },
      },
      required: ["companyNames"] as string[],
    },
  },
];

type JsonRpcRequest = {
  jsonrpc: "2.0";
  id?: number | string | null;
  method: string;
  params?: unknown;
};

type JsonRpcResponse = {
  jsonrpc: "2.0";
  id: number | string | null;
  result?: unknown;
  error?: { code: number; message: string };
};

const ALLOWED_TOOL_NAMES = new Set(TOOLS.map((t) => t.name));

function sanitizeToolArgs(raw: unknown): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  if (raw === null || typeof raw !== "object" || Array.isArray(raw)) return out;
  const obj = raw as Record<string, unknown>;
  for (const key of Object.keys(obj)) {
    if (key === "__proto__" || key === "constructor" || key === "prototype") continue;
    if (Object.prototype.hasOwnProperty.call(obj, key)) out[key] = obj[key];
  }
  return out;
}

function send(res: JsonRpcResponse): void {
  process.stdout.write(JSON.stringify(res) + "\n");
}

async function handleRequest(req: JsonRpcRequest): Promise<JsonRpcResponse> {
  const id = req.id ?? null;

  if (req.method === "initialize") {
    return {
      jsonrpc: "2.0",
      id,
      result: {
        protocolVersion: "2024-11-05",
        serverInfo: { name: SERVER_NAME, version: SERVER_VERSION },
        capabilities: { tools: {} },
      },
    };
  }

  if (req.method === "tools/list") {
    return {
      jsonrpc: "2.0",
      id,
      result: { tools: TOOLS },
    };
  }

  if (req.method === "tools/call") {
    const params = (req.params ?? {}) as { name?: string; arguments?: unknown };
    const toolName = typeof params.name === "string" ? params.name.trim() : undefined;
    const toolArgs = sanitizeToolArgs(params.arguments);
    if (!toolName) {
      return { jsonrpc: "2.0", id, error: { code: -32602, message: "Missing tool name." } };
    }
    if (!ALLOWED_TOOL_NAMES.has(toolName)) {
      return { jsonrpc: "2.0", id, error: { code: -32602, message: "Unknown tool." } };
    }
    try {
      const text = await handleCallTool(toolName, toolArgs);
      return {
        jsonrpc: "2.0",
        id,
        result: { content: [{ type: "text", text }] },
      };
    } catch (err) {
      const safeMessage =
        err instanceof Error && err.message.length <= 200 && !err.message.includes("API key")
          ? err.message
          : TOOL_ERROR_MESSAGE;
      if (safeMessage === TOOL_ERROR_MESSAGE && err instanceof Error) {
        process.stderr.write(`[${SERVER_NAME}] ${err.message}\n`);
      }
      return { jsonrpc: "2.0", id, error: { code: -32603, message: safeMessage } };
    }
  }

  return {
    jsonrpc: "2.0",
    id,
    error: { code: -32601, message: `Method not found: ${req.method ?? ""}` },
  };
}

function getExaApiKey(): string {
  const key = (process.env.EXA_API_KEY ?? "").trim();
  if (!key || key.length < 10) {
    throw new Error("EXA_API_KEY environment variable is not set or invalid. Get a key at https://exa.ai/");
  }
  return key;
}

function getPerplexityApiKey(): string {
  const key = (process.env.PERPLEXITY_API_KEY ?? "").trim();
  if (!key || key.length < 10) {
    throw new Error("PERPLEXITY_API_KEY is required for provider=perplexity. Get a key at https://www.perplexity.ai/settings/api");
  }
  return key;
}

async function handleCallTool(name: string, args: Record<string, unknown>): Promise<string> {
  if (name === "ResearchCompanyTriggers") {
    const companyName = String(args.companyName ?? "").trim();
    if (!companyName) throw new Error("ResearchCompanyTriggers requires 'companyName'.");
    if (companyName.length > MAX_COMPANY_NAME_LEN) {
      throw new Error(`companyName must be at most ${MAX_COMPANY_NAME_LEN} characters.`);
    }
    const provider = (String(args.provider ?? "exa").trim().toLowerCase() === "perplexity") ? "perplexity" : "exa";
    if (provider === "perplexity") {
      const apiKey = getPerplexityApiKey();
      const report = await researchCompanyTriggersPerplexity(apiKey, companyName);
      return JSON.stringify(
        {
          ...report,
          _agent: {
            suggested_next_step:
              "Pass this object as painPointReport (JSON string) to DraftOutreachEmails, with optional productPitch.",
            possible_tools: ["DraftOutreachEmails"],
          },
        },
        null,
        2
      );
    }
    const apiKey = getExaApiKey();
    const report = await researchCompanyTriggers(apiKey, companyName);
    return JSON.stringify(
      {
        ...report,
        _agent: {
          suggested_next_step:
            "Pass this object as painPointReport (JSON string) to DraftOutreachEmails, with optional productPitch.",
          possible_tools: ["DraftOutreachEmails"],
        },
      },
      null,
      2
    );
  }
  if (name === "BatchResearchCompanies") {
    const raw = args.companyNames;
    let companyNames = Array.isArray(raw) ? raw.map((n) => String(n).trim()).filter(Boolean) : [];
    if (companyNames.length === 0) throw new Error("BatchResearchCompanies requires 'companyNames' (non-empty array).");
    companyNames = companyNames.slice(0, MAX_BATCH_COMPANIES).map((n) =>
      n.length > MAX_COMPANY_NAME_LEN ? n.slice(0, MAX_COMPANY_NAME_LEN) : n
    );
    const delayMs = typeof args.delayMs === "number" ? Math.max(500, args.delayMs) : 1500;
    const maxCompanies = typeof args.maxCompanies === "number" ? Math.min(MAX_BATCH_COMPANIES, Math.max(1, args.maxCompanies)) : MAX_BATCH_COMPANIES;
    const apiKey = getExaApiKey();
    const result = await batchResearchCompanies(apiKey, companyNames, { delayMs, maxCompanies });
    return JSON.stringify(
      {
        ...result,
        _agent: {
          suggested_next_step:
            "For each item in reports[], call DraftOutreachEmails with that report (stringify it as painPointReport), then PrepareOutreachDraft with the result.",
          possible_tools: ["DraftOutreachEmails", "PrepareOutreachDraft"],
        },
      },
      null,
      2
    );
  }
  throw new Error("Unknown tool.");
}

async function main(): Promise<void> {
  const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
  for await (const line of rl) {
    const trimmed = line.trim();
    if (!trimmed) continue;
    if (Buffer.byteLength(trimmed, "utf-8") > MAX_JSON_LINE_BYTES) {
      send({
        jsonrpc: "2.0",
        id: null,
        error: { code: -32700, message: "Request too large." },
      });
      continue;
    }
    try {
      const req = JSON.parse(trimmed) as JsonRpcRequest;
      if (req.jsonrpc === "2.0" && req.method) {
        const res = await handleRequest(req);
        send(res);
      }
    } catch {
      send({
        jsonrpc: "2.0",
        id: null,
        error: { code: -32700, message: "Parse error" },
      });
    }
  }
}

main().catch((err) => {
  process.stderr.write(String(err) + "\n");
  process.exit(1);
});
