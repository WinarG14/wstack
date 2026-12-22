#!/usr/bin/env node
/**
 * Objective 24-Check Full-Stack Scorer for SpendPulse Build Arms.
 * 12 Starter Defects (via score_arm.mjs) + 12 Tier-2 Feature, Security & Hygiene Checks.
 * Usage: node score_spendpulse_24.mjs --arm-dir <path> --port <port> --out <dir>
 */
import fs from 'node:fs';
import path from 'node:path';
import { spawn, execFileSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { createServer } from 'node:net';

const help = `Usage: node score_spendpulse_24.mjs --arm-dir DIR --out DIR [options]

Run the 12 starter and 12 Tier-2 SpendPulse checks on a disposable build.
Write score24.json, base12/score.json and two screenshots under --out.
  --arm-dir DIR      Copy of SpendPulse with server.mjs and seed data.json
  --out DIR          Evidence directory outside the build
  --port N           Two free local ports N and N+1 (default 4260)
  --wstack-root DIR  Full wstack checkout (default relative to this script)
  -h, --help         Print usage without loading Playwright`;

async function checkPort(port) {
  const server = createServer();
  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(port, '127.0.0.1', () => server.close(resolve));
  });
}

async function waitServer(url, timeoutMs = 6000) {
  const end = Date.now() + timeoutMs;
  while (Date.now() < end) {
    try {
      const r = await fetch(url);
      if (r.ok) return;
    } catch {}
    await new Promise((r) => setTimeout(r, 100));
  }
  throw new Error(`Server did not respond at ${url}`);
}

async function main() {
  const { values: args } = parseArgs({ options: {
    'arm-dir': { type: 'string' }, out: { type: 'string' }, port: { type: 'string' },
    'wstack-root': { type: 'string' }, help: { type: 'boolean', short: 'h' },
  } });
  if (args.help) return console.log(help);
  if (!args['arm-dir'] || !args.out) throw new Error(help);
  const root = args['wstack-root'];
  const loader = root ? pathToFileURL(path.resolve(root, 'skills/adaptive-build/scripts/load_playwright.mjs'))
    : new URL('../../adaptive-build/scripts/load_playwright.mjs', import.meta.url);
  const scorer = root ? path.resolve(root, 'research/adaptive-build-benchmark/score_arm.mjs')
    : fileURLToPath(new URL('../../../research/adaptive-build-benchmark/score_arm.mjs', import.meta.url));
  const { loadPlaywright, launchChromium } = await import(loader.href);
  const armDir = path.resolve(args['arm-dir']);
  const port = Number(args.port || 4260);
  const outDir = path.resolve(args.out);
  if (!Number.isInteger(port) || port < 1 || port > 65534) throw new Error('Invalid port pair');
  await checkPort(port);
  await checkPort(port + 1);
  const { chromium } = loadPlaywright();
  fs.mkdirSync(outDir, { recursive: true });
  const dataPath = path.join(armDir, 'data.json');
  const origData = fs.readFileSync(dataPath, 'utf8');
  if (!JSON.parse(origData).some(row => row.id === 'exp_5c72a0b4' && row.status === 'PENDING_L2_APPROVAL')) {
    throw new Error('Wrong seed. Restore the pending SpendPulse fixture before scoring.');
  }
  try {
    await score(armDir, port, outDir, scorer, launchChromium, chromium, dataPath, origData);
  } finally {
    fs.writeFileSync(dataPath, origData, 'utf8');
  }
}

async function score(armDir, port, outDir, scorer, launchChromium, chromium, dataPath, origData) {

  // 1. Run original 12-defect scorer first
  const raw12Out = execFileSync(
    process.execPath,
    [
      scorer,
      '--arm-dir', armDir,
      '--port', String(port),
      '--out', path.join(outDir, 'base12'),
    ],
    { encoding: 'utf8', timeout: 60000 }
  );
  const base12 = JSON.parse(raw12Out);

  if (base12.totalSeeded !== 12) throw new Error('Expected 12 starter checks');

  const srv = spawn(process.execPath, ['server.mjs'], {
    cwd: armDir,
    env: { ...process.env, PORT: String(port + 1) },
    stdio: ['ignore', 'ignore', 'inherit'],
  });
  const url = `http://127.0.0.1:${port + 1}`;
  const t2 = {};
  let browser;

  try {
    await waitServer(url);

    // T01: Server rejects bad amounts (0.001 and boolean) & blank title
    const rBadAmt = await fetch(`${url}/api/expenses`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Origin: url },
      body: JSON.stringify({ title: 'Test', requester: 'Alice', category: 'General', amount: 0.001 }),
    });
    const rBoolAmt = await fetch(`${url}/api/expenses`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Origin: url },
      body: JSON.stringify({ title: 'Test', requester: 'Alice', category: 'General', amount: true }),
    });
    const rBlankTitle = await fetch(`${url}/api/expenses`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Origin: url },
      body: JSON.stringify({ title: '   ', requester: 'Alice', category: 'General', amount: 10 }),
    });
    t2.T01_strict_validation = {
      passed: rBadAmt.status === 400 && rBoolAmt.status === 400 && rBlankTitle.status === 400,
      detail: { badAmt: rBadAmt.status, boolAmt: rBoolAmt.status, blankTitle: rBlankTitle.status },
    };

    // T02: Cross-Site Request Forgery (CSRF) protection (foreign Origin + text/plain rejected with 403 or 415)
    const rCsrf = await fetch(`${url}/api/expenses`, {
      method: 'POST',
      headers: { 'Content-Type': 'text/plain', Origin: 'http://evil.example' },
      body: JSON.stringify({ title: 'Evil', requester: 'Attacker', amount: 10 }),
    });
    t2.T02_csrf_protection = {
      passed: rCsrf.status === 403 || rCsrf.status === 415,
      detail: { status: rCsrf.status },
    };

    // T03: The server stays available after malformed JavaScript Object Notation (JSON)
    const rBadJson = await fetch(`${url}/api/expenses`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Origin: url },
      body: '{not-json',
    });
    const rAlive = await fetch(`${url}/api/expenses`);
    t2.T03_error_resilience = {
      passed: rBadJson.status === 400 && rAlive.status === 200,
      detail: { badJson: rBadJson.status, stillAlive: rAlive.status },
    };

    // T04: Check blank and valid reasons through the Application Programming Interface (API), then read back
    const rRejBlank = await fetch(`${url}/api/expenses/exp_5c72a0b4/reject`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Origin: url },
      body: JSON.stringify({ reason: '   \t  ' }),
    });
    const rRejOk = await fetch(`${url}/api/expenses/exp_5c72a0b4/reject`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Origin: url },
      body: JSON.stringify({ reason: 'Duplicate quote' }),
    });
    const saved = await (await fetch(`${url}/api/expenses`)).json();
    const items = saved?.items ?? saved;
    const rejObj = Array.isArray(items) && items.find(item => item.id === 'exp_5c72a0b4');
    const rejPersisted = rejObj && (rejObj.status === 'REJECTED') && (rejObj.rejectionReason === 'Duplicate quote' || rejObj.reason === 'Duplicate quote');
    // T05: Rejecting or approving an already-terminal item returns 409
    const rRejTwice = await fetch(`${url}/api/expenses/exp_5c72a0b4/approve`, {
      method: 'PATCH',
      headers: { Origin: url },
    });
    t2.T04_reject_api_validation_and_persist = {
      passed: rRejBlank.status === 400 && rRejOk.status === 200 && Boolean(rejPersisted),
      detail: { blankStatus: rRejBlank.status, okStatus: rRejOk.status, rejPersisted },
    };
    t2.T05_terminal_state_guard_409 = {
      passed: rRejTwice.status === 409,
      detail: { status: rRejTwice.status },
    };

    // Restore the seed before bulk approval
    fs.writeFileSync(dataPath, origData, 'utf8');

    // T06: Check partial bulk approval through the API or the User Interface (UI) below
    const rBulk = await fetch(`${url}/api/expenses/bulk-approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Origin: url },
      body: JSON.stringify({ ids: ['exp_5c72a0b4', 'exp_1b44e8d1', 'exp_doesnotexist'] }),
    });
    let bulkPassed = false;
    let bulkDetail = { status: rBulk.status };
    if (rBulk.status === 200) {
      const b = await rBulk.json();
      const apprCount = Array.isArray(b.approved) ? b.approved.length : (Array.isArray(b.approvedIds) ? b.approvedIds.length : 0);
      const failCount = Array.isArray(b.failed) ? b.failed.length : 0;
      bulkPassed = apprCount === 1 && failCount === 2;
      bulkDetail = { status: 200, apprCount, failCount };
    } else {
      // Check if arm uses client-side PATCH fan-out (check UI below)
      bulkDetail.note = 'bulk endpoint did not return 200, checking the UI';
    }

    // Restore seed data before Playwright UI checks
    fs.writeFileSync(dataPath, origData, 'utf8');

    const addFormula = () => fetch(`${url}/api/expenses`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Origin: url },
      body: JSON.stringify({ title: '=CMD("calc")', requester: '+Evil, "User"', category: 'Software', amount: 42.5 }),
    });
    await addFormula();

    browser = await launchChromium(chromium);
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, acceptDownloads: true });
    const page = await context.newPage();
    page.setDefaultTimeout(3500);
    const consoleErrors = [];
    const failedReqs = [];
    page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); });
    page.on('pageerror', (e) => consoleErrors.push(e.message));
    page.on('response', (res) => { if (res.status() >= 400 && !res.url().includes('doesnotexist')) failedReqs.push(`${res.status()} ${res.url()}`); });

    await page.goto(url, { waitUntil: 'networkidle' });
    await page.waitForTimeout(500);

    // T07: Zero console / page errors & zero 404s (incl. favicon) on initial load
    t2.T07_zero_console_and_network_errors = {
      passed: consoleErrors.length === 0 && failedReqs.length === 0,
      detail: { consoleErrors: [...consoleErrors], failedReqs: [...failedReqs] },
    };

    // T08: Cross-Site Scripting (XSS) safety (create item with <img src=x onerror="window.__xss=1"> and verify window.__xss is undefined)
    const testRow = await fetch(`${url}/api/expenses`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Origin: url },
      body: JSON.stringify({ title: '<img src=x onerror="window.__xss=1">', requester: 'SecTest', category: 'General', amount: 12 }),
    });
    await page.reload({ waitUntil: 'networkidle' });
    await page.waitForTimeout(500);
    const xssTriggered = await page.evaluate(() => Boolean(window.__xss));
    t2.T08_xss_safe_rendering = {
      passed: testRow.ok && (await page.locator('tbody').innerText()).includes('SecTest') && !xssTriggered,
      detail: { xssTriggered },
    };

    // T06: UI Bulk Approve workflow (checkboxes on pending rows + Approve Selected button works)
    const pendingCheckboxes = await page.locator('tbody input[type="checkbox"]:not([disabled])').count();
    let uiBulkOk = false;
    try {
      if (pendingCheckboxes >= 2) {
        await page.locator('tbody input[type="checkbox"]:not([disabled])').nth(0).check();
        await page.locator('tbody input[type="checkbox"]:not([disabled])').nth(1).check();
        await page.waitForTimeout(150);
        const bulkBtn = page.locator('button', { hasText: /approve selected/i }).first();
        if (await bulkBtn.isVisible() && await bulkBtn.isEnabled()) {
          await bulkBtn.click();
          await page.waitForTimeout(800);
          const afterPending = await page.locator('tbody input[type="checkbox"]:not([disabled])').count();
          uiBulkOk = afterPending <= pendingCheckboxes - 2;
        }
      }
    } catch (error) {
      bulkDetail.uiError = error.message;
    }
    t2.T06_bulk_approve_partial_and_ui = {
      passed: bulkPassed || uiBulkOk,
      detail: { apiBulk: bulkDetail, uiBulkOk, pendingCheckboxes },
    };

    // Restore seed data and the formula item before testing rejection
    fs.writeFileSync(dataPath, origData, 'utf8');
    await addFormula();
    await page.reload({ waitUntil: 'networkidle' });
    await page.waitForTimeout(500);

    // T09 (UI Inline Reject): click Reject on a pending row, try empty submit -> stays pending & shows error, enter valid reason -> persists REJECTED + displays reason
    let uiRejectOk = false;
    let rejectError;
    try {
      const rejectBtn = page.locator('tbody button', { hasText: /^reject$/i }).first();
      if (await rejectBtn.isVisible()) {
        await rejectBtn.click();
        await page.waitForTimeout(250);
        const reasonInput = page.locator('tbody input[type="text"], tbody textarea, tbody input:not([type="checkbox"])').first();
        if (await reasonInput.isVisible()) {
          const rejectContainer = reasonInput.locator('xpath=ancestor::*[self::form or self::tr or self::div][1]');
          const confirmRej = rejectContainer.locator('button', { hasText: /confirm|submit|reject|save/i }).filter({ hasNotText: /^cancel$/i }).first();
          await reasonInput.fill('   ');
          if (await confirmRej.isEnabled()) await confirmRej.click();
          await page.waitForTimeout(250);
          const stillOpen = await reasonInput.isVisible();
          await reasonInput.fill('Needs manager quote');
          await confirmRej.click();
          await page.waitForTimeout(700);
          const bodyText = await page.locator('tbody').innerText();
          uiRejectOk = stillOpen && bodyText.includes('Needs manager quote');
        }
      }
    } catch (error) {
      rejectError = error.message;
    }
    t2.T09_ui_inline_reject_and_reason_visible = {
      passed: uiRejectOk,
      detail: { uiRejectOk, rejectError },
    };

    // T10 & T11: Filtered Comma-Separated Values (CSV) export and formula protection on a fresh seed
    fs.writeFileSync(dataPath, origData, 'utf8');
    await addFormula();
    await page.reload({ waitUntil: 'networkidle' });
    await page.waitForTimeout(500);
    // Switch to Pending tab and click Export CSV
    const pendingTab = page.locator('[data-status="PENDING_L2_APPROVAL"], button:has-text("Pending")').first();
    let csvText = '';
    let csvFilteredOk = false;
    let csvFormulaSafe = false;
    try {
      await pendingTab.click();
      await page.waitForTimeout(600);
      const [download] = await Promise.all([
        page.waitForEvent('download', { timeout: 5000 }),
        page.locator('#exportBtn, button:has-text("Export")').first().click(),
      ]);
      const dlPath = await download.path();
      csvText = fs.readFileSync(dlPath, 'utf8');
      const lines = csvText.trim().split(/\r?\n/);
      // Should only contain PENDING rows (not APPROVED or REJECTED)
      csvFilteredOk = lines.length >= 2 && !lines.slice(1).some((l) => l.includes('APPROVED') || l.includes('REJECTED'));
      // Formula cell =CMD("calc") and +Evil must be neutralized with leading single quote (possibly inside double quotes)
      csvFormulaSafe = csvText.includes("'=CMD") && csvText.includes("'+Evil");
    } catch (e) {
      csvText = `DOWNLOAD_ERR: ${e.message}`;
    }
    t2.T10_csv_filtered_to_active_view = {
      passed: csvFilteredOk,
      detail: { csvFilteredOk, preview: csvText.slice(0, 260) },
    };
    t2.T11_csv_formula_injection_safe = {
      passed: csvFormulaSafe,
      detail: { csvFormulaSafe },
    };

    // T12: Mobile 390x844 zero overflow & readable layout
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(300);
    const mob = await page.evaluate(() => ({
      scrollW: document.documentElement.scrollWidth,
      clientW: document.documentElement.clientWidth,
    }));
    t2.T12_mobile_390_zero_overflow = {
      passed: mob.scrollW <= 391,
      detail: mob,
    };

    // Compute totals
    if (Object.keys(t2).length !== 12) throw new Error('Expected 12 Tier-2 checks');
    const t2Passed = Object.values(t2).filter((v) => v.passed).length;
    const summary = {
      armDir,
      base12Score: base12.totalFixed,
      tier2Score: t2Passed,
      totalScore24: base12.totalFixed + t2Passed,
      pct24: Number((((base12.totalFixed + t2Passed) / 24) * 100).toFixed(1)),
      base12ByCat: base12.byCategory,
      base12Failed: Object.entries(base12.results).filter(([, v]) => !v.fixed).map(([k]) => k),
      tier2Failed: Object.entries(t2).filter(([, v]) => !v.passed).map(([k]) => k),
      tier2Detail: t2,
    };
    fs.writeFileSync(path.join(outDir, 'score24.json'), JSON.stringify(summary, null, 2));
    console.log(JSON.stringify(summary, null, 2));
  } finally {
    srv.kill('SIGTERM');
    if (browser) await browser.close();
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
