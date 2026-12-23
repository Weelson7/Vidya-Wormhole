// node jobs.mjs <cdpPort> <app> <outDir> <slow game folder>
// The job chip opens JOBS on the running job with CANCEL JOB; a refresh keeps a hand pick.
import { connect, sleep } from "./cdp.mjs";
const [PORT, APP, OUT, GAME] = process.argv.slice(2);
const c = await connect(PORT);
const log = (...a) => console.log(...a);
await c.size(1440, 900);
await c.send("Page.navigate", { url: `${APP}/#jobs` });
await c.waitFor("!document.querySelector('.landing') && Boolean(document.querySelector('#view-jobs:not([hidden])'))", 90000);
await sleep(2500);
const state = () => c.evaluate(`(() => { const sel = document.querySelector('#view-jobs .job[aria-current="true"]'), head = document.querySelector('#view-jobs .job-h');
  return { url: location.hash, selected: sel ? sel.textContent.replace(/\\s+/g, ' ').trim() : null, detail: head ? head.textContent.replace(/\\s+/g, ' ').trim() : null,
    cancelVisible: !document.querySelector('#view-jobs .btn.danger').hidden, chip: [...document.querySelectorAll('#status-chips .chip')].map((x) => x.textContent.replace(/\\s+/g, ' ').trim()),
    rows: [...document.querySelectorAll('#view-jobs .job')].map((j) => j.textContent.replace(/\\s+/g, ' ').trim()).slice(0, 4) }; })()`);
log("1 JOBS opened before any run:", JSON.stringify(await state()));
await c.shot(`${OUT}/jobs-1-before.png`);

// start the slow extraction from EXTRACT, as a person does
await c.evaluate("location.hash = '#extract'"); await sleep(800);
await c.evaluate(`(() => { const i = document.querySelector('#game-path'); i.value = ${JSON.stringify(GAME)}; i.dispatchEvent(new Event('input', { bubbles: true })); return true; })()`);
await sleep(300);
await c.evaluate("[...document.querySelectorAll('#view-extract button')].find((b) => b.textContent.trim() === 'RUN EXTRACTION').click()");
await sleep(1500); // a workspace that holds files asks first: answer with its first choice
log("question:", await c.evaluate("(() => { const m = document.querySelector('.modal'); if (!m) return null; const b = [...m.querySelectorAll('button')].find((x) => !/CANCEL|CLOSE/.test(x.textContent)); const t = m.textContent.replace(/\\s+/g, ' ').slice(0, 200); if (b) b.click(); return [t, b && b.textContent]; })()"));
const running = await c.waitFor("[...document.querySelectorAll('#status-chips a.chip')].some((x) => /RUNNING/.test(x.textContent))", 20000, 200);
log("2 chip shows RUNNING:", running, JSON.stringify((await state()).chip));
await sleep(500);

// click the chip
await c.evaluate("[...document.querySelectorAll('#status-chips a.chip')].find((x) => /RUNNING/.test(x.textContent)).click()");
await c.waitFor("Boolean(document.querySelector('#view-jobs .job-h'))", 5000);
await sleep(1500);
const s3 = await state();
log("3 after the chip:", JSON.stringify(s3));
await c.shot(`${OUT}/jobs-2-chip.png`);

// pick an older job by hand, wait through two refreshes
await c.evaluate("[...document.querySelectorAll('#view-jobs .job')].find((j) => !/RUNNING/.test(j.textContent)).click()");
await sleep(5000);
const s4 = await state();
log("4 hand pick after 5 s of refreshes:", JSON.stringify(s4));
await c.shot(`${OUT}/jobs-3-handpick.png`);

// REFRESH button keeps it too
await c.evaluate("[...document.querySelectorAll('#view-jobs button')].find((b) => b.textContent.trim() === 'REFRESH').click()");
await sleep(1500);
log("5 after REFRESH:", JSON.stringify(await state()));

// leave and come back through the chip: the running job again
await c.evaluate("location.hash = '#static'"); await sleep(800);
await c.evaluate("[...document.querySelectorAll('#status-chips a.chip')].find((x) => /RUNNING/.test(x.textContent)).click()");
await sleep(1500);
log("6 back through the chip:", JSON.stringify(await state()));

// cancel it
await c.evaluate("document.querySelector('#view-jobs .btn.danger').click()");
const t0 = Date.now();
const ended = await c.waitFor("/CANCELLED/.test(document.querySelector('#view-jobs .job-h')?.textContent || '') && document.querySelector('#view-jobs .btn.danger').hidden", 30000, 200);
log("7 cancelled:", ended, `${((Date.now() - t0) / 1000).toFixed(1)} s`, JSON.stringify(await state()));
await c.shot(`${OUT}/jobs-4-cancelled.png`);
log("errors", JSON.stringify(c.errors));
c.ws.close();
