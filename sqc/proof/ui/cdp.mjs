// Tiny CDP helper for throwaway UI checks.
import { writeFileSync, mkdirSync } from "node:fs";
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export async function connect(port, url = "about:blank") {
  const target = await (await fetch(`http://127.0.0.1:${port}/json/new?${url}`, { method: "PUT" })).json();
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r) => (ws.onopen = r));
  let seq = 0;
  const pending = new Map();
  const errors = [];
  ws.onmessage = (m) => {
    const msg = JSON.parse(m.data);
    if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); return; }
    if (msg.method === "Runtime.exceptionThrown") errors.push(msg.params.exceptionDetails.exception?.description || msg.params.exceptionDetails.text);
    if (msg.method === "Runtime.consoleAPICalled" && msg.params.type === "error") errors.push(msg.params.args.map((a) => a.value ?? a.description).join(" "));
  };
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const n = ++seq;
    pending.set(n, (msg) => (msg.error ? reject(new Error(`${method}: ${msg.error.message}`)) : resolve(msg.result)));
    ws.send(JSON.stringify({ id: n, method, params }));
  });
  const evaluate = async (expr) => {
    const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(`evaluate failed: ${r.exceptionDetails.exception?.description || r.exceptionDetails.text}`);
    return r.result.value;
  };
  const shot = async (path) => { mkdirSync(path.replace(/[\\/][^\\/]+$/, ""), { recursive: true }); writeFileSync(path, Buffer.from((await send("Page.captureScreenshot", { format: "png" })).data, "base64")); };
  const size = (width, height) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
  const waitFor = async (expr, timeout = 30000, every = 250) => {
    const t0 = Date.now();
    while (Date.now() - t0 < timeout) { if (await evaluate(expr)) return true; await sleep(every); }
    return false;
  };
  await send("Runtime.enable"); await send("Page.enable");
  return { ws, send, evaluate, shot, size, waitFor, errors };
}
