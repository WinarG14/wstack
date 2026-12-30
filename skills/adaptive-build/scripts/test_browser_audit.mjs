#!/usr/bin/env node
// Replay Playwright events through the full audit command without a browser or network.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const audit = fileURLToPath(new URL('./browser_audit.mjs', import.meta.url));
const project = fs.mkdtempSync(path.join(os.tmpdir(), 'audit-'));
try {
  const dir = path.join(project, 'node_modules', 'playwright');
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, 'index.js'), String.raw`
    const page = new (require('node:events').EventEmitter)();
    Object.assign(page, {
      async goto() {
        const url = () => 'https://example.invalid/favicon.ico';
        const request = { url, failure: () => ({ errorText: 'transport failure' }) };
        this.emit('request', request);
        this.emit('console', { type: () => 'error', location: () => ({url: url()}),
                               text: () => 'favicon.ico failed' });
        this.emit('response', { url, request: () => request, status: () => 404 });
        this.emit('requestfailed', request);
      },
      async evaluate() { return { pass: true }; },
      async screenshot() {}, async waitForLoadState() {}, async waitForTimeout() {}
    });
    exports.chromium = { launch: async () => ({
      newContext: async () => ({newPage: async () => page, close() {}}), close() {}
    })};
  `);
  const result = spawnSync(process.execPath, [audit, '--project-dir', project, '--out', project,
    '--url', 'https://example.invalid', '--viewports', '800x600'], { encoding: 'utf8' });
  assert.equal(result.status, 1, result.stderr || result.stdout);
  const report = JSON.parse(fs.readFileSync(path.join(project, 'audit-report.json'), 'utf8'));
  const [state] = report.states;
  assert.equal(report.overallPass, false);
  assert.deepEqual(state.consoleErrors, ['favicon.ico failed']);
  assert.deepEqual(state.failedRequests.map(r => r.status), [404, 0]);
  assert.equal(state.failedRequests[1].error, 'transport failure');
  console.log('PASS favicon console, HTTP 404 and transport errors');
} finally {
  fs.rmSync(project, { recursive: true, force: true });
}
