/**
 * Tests for pipeline path safety and getCompaniesFromEnv. Run: npm test
 */
import { describe, it } from "node:test";
import assert from "node:assert";
import * as fs from "node:fs";
import * as path from "node:path";
import * as os from "node:os";
import { getCompaniesFromEnv } from "../scripts/pipeline-utils.js";

describe("getCompaniesFromEnv", () => {
  it("returns companies from PIPELINE_COMPANIES", () => {
    const out = getCompaniesFromEnv({
      cwd: process.cwd(),
      PIPELINE_COMPANIES: " Acme , Beta Corp , Gamma ",
    });
    assert.deepStrictEqual(out, ["Acme", "Beta Corp", "Gamma"]);
  });

  it("returns empty when no file and no list", () => {
    const out = getCompaniesFromEnv({ cwd: process.cwd() });
    assert.deepStrictEqual(out, []);
  });

  it("reads file under cwd and returns lines", () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "pipeline-test-"));
    const file = path.join(dir, "companies.txt");
    fs.writeFileSync(file, "CompanyA\nCompanyB\n\nCompanyC\n", "utf-8");
    try {
      const out = getCompaniesFromEnv({
        cwd: dir,
        PIPELINE_INPUT_FILE: "companies.txt",
      });
      assert.deepStrictEqual(out, ["CompanyA", "CompanyB", "CompanyC"]);
    } finally {
      fs.unlinkSync(file);
      fs.rmdirSync(dir);
    }
  });

  it("rejects path traversal (..) when file resolves outside root", () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "pipeline-root-"));
    try {
      assert.throws(
        () =>
          getCompaniesFromEnv({
            cwd: dir,
            PIPELINE_INPUT_FILE: "../../../etc/passwd",
          }),
        /path under the project|path traversal/
      );
    } finally {
      fs.rmdirSync(dir);
    }
  });

  it("rejects when PIPELINE_INPUT_DIR is set and file is outside that dir", () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "pipeline-dir-"));
    const sub = path.join(dir, "allowed");
    fs.mkdirSync(sub, { recursive: true });
    const fileOutside = path.join(dir, "outside.txt");
    fs.writeFileSync(fileOutside, "X", "utf-8");
    try {
      assert.throws(
        () =>
          getCompaniesFromEnv({
            cwd: dir,
            PIPELINE_INPUT_DIR: "allowed",
            PIPELINE_INPUT_FILE: path.relative(dir, fileOutside) || "outside.txt",
          }),
        /path under the project|path traversal/
      );
    } finally {
      fs.unlinkSync(fileOutside);
      fs.rmdirSync(sub);
      fs.rmdirSync(dir);
    }
  });

  it("throws when file not found", () => {
    assert.throws(
      () =>
        getCompaniesFromEnv({
          cwd: process.cwd(),
          PIPELINE_INPUT_FILE: "nonexistent-file-12345.txt",
        }),
      /not found/
    );
  });
});
