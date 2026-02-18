#!/usr/bin/env node
/**
 * Email Drafter MCP Server (stdio).
 * Tool: DraftOutreachEmails — takes a Pain Point Report (from ResearchCompanyTriggers) and
 * drafts 3 hyper-personalized 3-sentence email variations (specific trigger + MCP pitch + low-friction question).
 */

import * as readline from "node:readline";
import { draftOutreachEmails } from "./copywriter.js";
import { prepareOutreachDraft } from "./prepare-draft.js";
import type { PainPointReport } from "./types.js";

const SERVER_NAME = "email-drafter-mcp";
const SERVER_VERSION = "0.1.0";
const TOOL_ERROR_MESSAGE = "Tool execution failed.";
const MAX_JSON_LINE_BYTES = 512 * 1024;
const MAX_PAIN_POINT_REPORT_BYTES = 500 * 1024;   // 500 KB
const MAX_PRODUCT_PITCH_LEN = 1000;
const MAX_TO_EMAIL_LEN = 200;
const MAX_DRAFT_RESULT_BYTES = 1024 * 1024;       // 1 MB

const TOOLS = [
  {
    name: "DraftOutreachEmails",
    description:
      "Copywriter Consultant: takes the Pain Point Report from ResearchCompanyTriggers and drafts three variations of a 3-sentence outreach email. " +
      "Each email: 1) Mentions a specific recent event or job post from the research. 2) Proposes a specific MCP integration (e.g. SOC2 evidence collection). " +
      "3) Ends with a low-friction question like 'Would this save your team time?'. " +
      "Input: painPointReport (JSON string from ResearchCompanyTriggers), and optionally productPitch. " +
      "Output: 3 subject/body/triggerUsed variations for human review or saving to drafts.",
    inputSchema: {
      type: "object" as const,
      properties: {
        painPointReport: { type: "string", description: "JSON string of the Pain Point Report from ResearchCompanyTriggers." },
        productPitch: { type: "string", description: "Optional one-line product/MCP pitch to weave in." },
      },
      required: ["painPointReport"] as string[],
    },
  },
  {
    name: "PrepareOutreachDraft",
    description:
      "One-step create draft: takes the output of DraftOutreachEmails (draftResult), the chosen variation index (0, 1, or 2), and the recipient email (toEmail). " +
      "Returns { to, subject, body, forCreateDraft: true } ready to pass to Inbox MCP create_draft. Optional subjectOverride and bodyOverride. " +
      "Use after the user picks one of the 3 email variations so the agent can create a Gmail draft in one step.",
    inputSchema: {
      type: "object" as const,
      properties: {
        draftResult: { type: "string", description: "JSON string returned by DraftOutreachEmails (must include variations array)." },
        variationIndex: { type: "number", description: "Which variation: 0, 1, or 2." },
        toEmail: { type: "string", description: "Recipient email address." },
        subjectOverride: { type: "string", description: "Optional subject override." },
        bodyOverride: { type: "string", description: "Optional body override." },
      },
      required: ["draftResult", "variationIndex", "toEmail"] as string[],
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

function parsePainPointReport(raw: unknown): PainPointReport {
  const str = typeof raw === "string" ? raw : "";
  if (!str.trim()) throw new Error("painPointReport is required (JSON string from ResearchCompanyTriggers).");
  if (new TextEncoder().encode(str).length > MAX_PAIN_POINT_REPORT_BYTES) {
    throw new Error(`painPointReport must be at most ${MAX_PAIN_POINT_REPORT_BYTES} bytes.`);
  }
  let parsed: unknown;
  try {
    parsed = JSON.parse(str) as unknown;
  } catch {
    throw new Error("painPointReport must be valid JSON.");
  }
  const o = parsed as Record<string, unknown>;
  if (!o || typeof o !== "object" || !String(o.companyName ?? "").trim()) {
    throw new Error("painPointReport must include companyName and the usual report fields.");
  }
  return {
    companyName: String(o.companyName ?? "").trim(),
    researchedAt: String(o.researchedAt ?? ""),
    jobPostings: Array.isArray(o.jobPostings) ? (o.jobPostings as PainPointReport["jobPostings"]) : [],
    securityNews: Array.isArray(o.securityNews) ? (o.securityNews as PainPointReport["securityNews"]) : [],
    keyContacts: Array.isArray(o.keyContacts) ? (o.keyContacts as PainPointReport["keyContacts"]) : [],
    summaryTriggers: String(o.summaryTriggers ?? ""),
  };
}

const DEFAULT_PRODUCT_PITCH =
  "an MCP-based tool that automates evidence collection and compliance workflows (e.g. SOC2) directly from your GitHub and cloud providers.";

async function handleCallTool(name: string, args: Record<string, unknown>): Promise<string> {
  if (name === "DraftOutreachEmails") {
    const report = parsePainPointReport(args.painPointReport);
    let productPitch =
      typeof args.productPitch === "string" && args.productPitch.trim()
        ? args.productPitch.trim()
        : DEFAULT_PRODUCT_PITCH;
    if (productPitch.length > MAX_PRODUCT_PITCH_LEN) {
      productPitch = productPitch.slice(0, MAX_PRODUCT_PITCH_LEN);
    }
    const result = await draftOutreachEmails(report, productPitch);
    return JSON.stringify(
      {
        ...result,
        _agent: {
          suggested_next_step:
            "Call PrepareOutreachDraft with this object as draftResult (stringify it), variationIndex 0–2, and toEmail; then use create_draft (Inbox MCP) or return to user.",
          possible_tools: ["PrepareOutreachDraft"],
        },
      },
      null,
      2
    );
  }
  if (name === "PrepareOutreachDraft") {
    const draftResult = String(args.draftResult ?? "");
    const variationIndex = Number(args.variationIndex ?? 0);
    const toEmail = String(args.toEmail ?? "").trim();
    const subjectOverride = typeof args.subjectOverride === "string" ? args.subjectOverride : undefined;
    const bodyOverride = typeof args.bodyOverride === "string" ? args.bodyOverride : undefined;
    if (!draftResult || !toEmail) throw new Error("PrepareOutreachDraft requires draftResult and toEmail.");
    if (new TextEncoder().encode(draftResult).length > MAX_DRAFT_RESULT_BYTES) {
      throw new Error(`draftResult must be at most ${MAX_DRAFT_RESULT_BYTES} bytes.`);
    }
    if (toEmail.length > MAX_TO_EMAIL_LEN) {
      throw new Error(`toEmail must be at most ${MAX_TO_EMAIL_LEN} characters.`);
    }
    const result = prepareOutreachDraft({
      draftResult,
      variationIndex,
      toEmail,
      subjectOverride,
      bodyOverride,
    });
    return JSON.stringify(
      {
        ...result,
        _agent: {
          suggested_next_step: "Pass to, subject, body to Inbox MCP create_draft or return to user for sending.",
          possible_tools: [],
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
