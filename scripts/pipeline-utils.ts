/**
 * Pipeline helpers for testability. getCompaniesFromEnv(env, cwd) used by run-pipeline and tests.
 */
import * as fs from "node:fs";
import * as path from "node:path";

export type GetCompaniesOptions = {
  PIPELINE_INPUT_FILE?: string;
  PIPELINE_INPUT_DIR?: string;
  PIPELINE_COMPANIES?: string;
  cwd: string;
};

/**
 * Returns list of company names from env (file or comma-separated).
 * Throws (or in run-pipeline, process.exit(1)) if path traversal or file not found.
 */
export function getCompaniesFromEnv(options: GetCompaniesOptions): string[] {
  const file = options.PIPELINE_INPUT_FILE?.trim();
  const cwd = options.cwd;
  const inputRoot = options.PIPELINE_INPUT_DIR?.trim()
    ? path.resolve(cwd, options.PIPELINE_INPUT_DIR)
    : cwd;

  if (file) {
    const resolved = path.resolve(cwd, file);
    const root = path.resolve(inputRoot);
    const relative = path.relative(root, resolved);
    if (relative.startsWith("..") || path.isAbsolute(relative)) {
      throw new Error("PIPELINE_INPUT_FILE must be a path under the project (no path traversal).");
    }
    if (!fs.existsSync(resolved)) {
      throw new Error("PIPELINE_INPUT_FILE not found: " + resolved);
    }
    const content = fs.readFileSync(resolved, "utf-8");
    return content
      .split(/\n/)
      .map((s) => s.trim())
      .filter(Boolean);
  }

  const list = options.PIPELINE_COMPANIES?.trim();
  if (list) return list.split(",").map((s) => s.trim()).filter(Boolean);
  return [];
}
