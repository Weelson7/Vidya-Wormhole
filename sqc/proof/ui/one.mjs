// node one.mjs <cdpPort> <app> <out.png> <width> <height> <theme> <view> [waitMs] [scrollFrac] [extra js]
import { connect, sleep } from "./cdp.mjs";
const [PORT, APP, OUT, W, H, THEME, VIEW, WAIT = "3000", SCROLL = "0", JS = ""] = process.argv.slice(2);
const c = await connect(PORT);
await c.size(Number(W), Number(H));
await c.send("Page.navigate", { url: `${APP}/#${VIEW}` });
await c.waitFor("!document.querySelector('.landing')", 90000);
await c.evaluate(`import('./js/theme.js').then((m) => m.setTheme('${THEME}'))`);
await sleep(Number(WAIT));
if (JS) console.log(JSON.stringify(await c.evaluate(JS)));
await c.evaluate(`(() => { const m = document.querySelector('main'); m.scrollTop = (m.scrollHeight - m.clientHeight) * ${SCROLL}; })()`);
await sleep(300);
console.log(JSON.stringify(await c.evaluate(`(() => { const m = document.querySelector('main'), r = document.querySelector('.rail'); return { main: m.scrollWidth - m.clientWidth, rail: r.scrollWidth - r.clientWidth, page: document.documentElement.scrollWidth - document.documentElement.clientWidth }; })()`)));
await c.shot(OUT);
console.log("errors", c.errors);
c.ws.close();
