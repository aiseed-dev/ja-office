// Screenshot the editor page of a desktop editor started with
// --remote-debugging-port: node cdpshot.mjs PORT OUT.png
import { writeFileSync } from 'node:fs';
const [port, out] = process.argv.slice(2);
const pages = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
const page = pages.find(p => p.url.includes('editors/web-apps/apps/api/documents')) || pages.find(p => p.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener('open', r));
ws.send(JSON.stringify({ id: 1, method: 'Page.captureScreenshot', params: { format: 'png' } }));
const msg = await new Promise(r => ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (m.id === 1) r(m); }));
writeFileSync(out, Buffer.from(msg.result.data, 'base64'));
console.log('wrote', out);
ws.close();
