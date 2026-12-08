// Record the script errors and console messages of the editor page of a
// desktop editor started with --remote-debugging-port, from as early as it
// can be found: node cdpwatch.mjs PORT SECONDS
const [port, seconds] = process.argv.slice(2);
const until = Date.now() + Number(seconds) * 1000;
let page;
while (!page && Date.now() < until) {
  try {
    const pages = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
    page = pages.find(p => p.url.includes('editors/web-apps/apps/documenteditor')) || pages.find(p => p.url.includes('editors/web-apps/apps/api/documents'));
  } catch (e) { /* not up yet */ }
  if (!page) await new Promise(r => setTimeout(r, 200));
}
if (!page) { console.log('no editor page'); process.exit(1); }
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener('open', r));
ws.addEventListener('message', e => {
  const m = JSON.parse(e.data);
  if (m.method === 'Runtime.exceptionThrown') {
    const d = m.params.exceptionDetails;
    console.log('EXCEPTION', d.exception?.description || d.text);
  } else if (m.method === 'Runtime.consoleAPICalled') {
    console.log('CONSOLE', m.params.type, m.params.args.map(a => a.value ?? a.description).join(' ').slice(0, 3000));
  }
});
ws.send(JSON.stringify({ id: 1, method: 'Runtime.enable' }));
await new Promise(r => setTimeout(r, Math.max(0, until - Date.now())));
ws.close();
