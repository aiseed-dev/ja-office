// Evaluate an expression in the editor page of a desktop editor started with
// --remote-debugging-port: node cdpeval.mjs PORT 'EXPRESSION' (or @FILE with it)
import { readFileSync } from 'node:fs';
const [port, arg] = process.argv.slice(2);
const expr = arg.startsWith('@') ? readFileSync(arg.slice(1), 'utf8') : arg;
const pages = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
const page = pages.find(p => p.url.includes('editors/web-apps/apps/documenteditor')) || pages.find(p => p.url.includes('editors/web-apps/apps/api/documents'));
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener('open', r));
ws.send(JSON.stringify({ id: 1, method: 'Runtime.evaluate', params: { expression: expr, returnByValue: true } }));
const msg = await new Promise(r => ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (m.id === 1) r(m); }));
console.log(JSON.stringify(msg.result.result.value ?? msg.result));
ws.close();
