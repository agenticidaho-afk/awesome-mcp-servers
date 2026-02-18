#!/usr/bin/env node
/**
 * Run all test suites (TS + Python) with optional factor matrix and write a report.
 * Usage: node scripts/run-tests-with-report.js [--factors]
 * --factors: run Python tests under different env (solo vs team-style: sqlite).
 * Output: out/test-report.json and out/TEST_REPORT.md
 */
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");

const outDir = path.join(rootDir, "out");
const withFactors = process.argv.includes("--factors");

if (!fs.existsSync(outDir)) fs.mkdirSync(outDir, { recursive: true });

const report = {
  timestamp: new Date().toISOString(),
  suites: [],
  factors: withFactors ? [] : undefined,
  summary: { passed: 0, failed: 0, total: 0 },
};

function run(name, cmd, args, env = {}, opts = {}) {
  const fullEnv = { ...process.env, ...env };
  const isWindows = process.platform === "win32";
  const useShell = opts.shell ?? (isWindows && cmd === "npm");
  const result = spawnSync(cmd, args, {
    encoding: "utf-8",
    env: fullEnv,
    timeout: 120000,
    cwd: rootDir,
    shell: useShell,
  });
  const entry = {
    name,
    cmd: `${cmd} ${args.join(" ")}`,
    ok: result.status === 0,
    status: result.status,
    stdout: result.stdout?.slice(-2000) ?? "",
    stderr: result.stderr?.slice(-2000) ?? "",
    durationMs: result.signal ? null : 0,
  };
  report.suites.push(entry);
  if (entry.ok) report.summary.passed++;
  else report.summary.failed++;
  report.summary.total++;
  return result.status === 0;
}

// 1) TypeScript / Node tests (solo and team: same tests, run once)
run("Node/TS (exa + prepareOutreachDraft + pipeline-utils)", "npm", ["test"]);

// 2) Python CRM tests (default: SQLite, no require-auth)
const pySrc = path.join(rootDir, "crm-bridge", "src");
run(
  "Python CRM (validation, db, http)",
  "python",
  ["-m", "pytest", "crm-bridge/tests", "-v", "--tb=short"],
  { PYTHONPATH: pySrc }
);

if (withFactors) {
  // 3) Python with explicit CRM_BACKEND=sqlite (team factor: explicit backend)
  run(
    "Python CRM [factor: CRM_BACKEND=sqlite]",
    "python",
    ["-m", "pytest", "crm-bridge/tests", "-v", "--tb=short"],
    { PYTHONPATH: pySrc, CRM_BACKEND: "sqlite" }
  );
  report.factors = ["CRM_BACKEND=sqlite"];
}

// Write JSON report
const jsonPath = path.join(outDir, "test-report.json");
fs.writeFileSync(jsonPath, JSON.stringify(report, null, 2), "utf-8");

// Write Markdown report
const md = [
  "# Test report",
  "",
  `**Generated:** ${report.timestamp}`,
  "",
  "## Summary",
  "",
  `| Passed | Failed | Total |`,
  `|--------|--------|-------|`,
  `| ${report.summary.passed} | ${report.summary.failed} | ${report.summary.total} |`,
  "",
  "## Suites",
  "",
];

for (const s of report.suites) {
  md.push(`- **${s.name}**: ${s.ok ? "✅ PASS" : "❌ FAIL"} (exit ${s.status})`);
  if (!s.ok && s.stderr) md.push("  ```\n  " + s.stderr.slice(-800).trim() + "\n  ```");
}
md.push("");
if (report.factors?.length) {
  md.push("## Factors exercised");
  md.push("");
  report.factors.forEach((f) => md.push(`- ${f}`));
  md.push("");
}
md.push("---");
md.push("");
md.push("Full output: `out/test-report.json`");

const mdPath = path.join(outDir, "TEST_REPORT.md");
fs.writeFileSync(mdPath, md.join("\n"), "utf-8");

console.log("\n" + md.join("\n"));
process.exit(report.summary.failed > 0 ? 1 : 0);
