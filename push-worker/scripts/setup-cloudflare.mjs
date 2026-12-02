// Prepares the Cloudflare account for the worker: KV namespace, VAPID keys, workers.dev subdomain.
// Writes the KV id into wrangler.toml and prints WORKER_URL=... for the workflow.
import fs from 'node:fs';
import { generateVapidKeys } from '../src/webpush.js';

const { CLOUDFLARE_API_TOKEN: token, CLOUDFLARE_ACCOUNT_ID: account } = process.env;
const API = `https://api.cloudflare.com/client/v4/accounts/${account.trim()}`;

async function cf(method, path, body, type = 'application/json') {
  for (let attempt = 1; ; attempt++) {
    const res = await fetch(API + path, {
      method,
      headers: { Authorization: `Bearer ${token.trim()}`, ...(body !== undefined && { 'Content-Type': type }) },
      body: body === undefined ? undefined : (type === 'application/json' ? JSON.stringify(body) : body),
    });
    const text = await res.text();
    if (res.ok || (method === 'GET' && res.status === 404) || attempt >= 4) {
      if (!res.ok && !(method === 'GET' && res.status === 404))
        throw new Error(`${method} ${path} -> HTTP ${res.status}: ${text.slice(0, 500)}`);
      return { status: res.status, text, json: (() => { try { return JSON.parse(text); } catch { return null; } })() };
    }
    console.log(`${method} ${path} -> HTTP ${res.status}, retrying: ${text.slice(0, 300)}`);
    await new Promise(r => setTimeout(r, 5000 * attempt));
  }
}

const list = await cf('GET', '/storage/kv/namespaces?per_page=100');
if (list.status !== 200) throw new Error('Cannot list KV namespaces: ' + list.text.slice(0, 500));
let ns = list.json.result.find(n => n.title === 'tv-guide-push')?.id;
if (!ns) ns = (await cf('POST', '/storage/kv/namespaces', { title: 'tv-guide-push' })).json.result.id;
console.log('KV namespace:', ns);
fs.writeFileSync('wrangler.toml', fs.readFileSync('wrangler.toml', 'utf8').replace('KV_NAMESPACE_ID', ns));

// The stored keys must be a JSON object with publicKey and privateJwk. Anything else is replaced.
const valid = v => { try { const o = JSON.parse(v); return !!(o.publicKey && o.privateJwk && o.privateJwk.d); } catch { return false; } };
const vapidPath = `/storage/kv/namespaces/${ns}/values/vapid`;
const current = await cf('GET', vapidPath);
if (current.status === 200 && valid(current.text)) {
  console.log('VAPID keys already exist');
} else {
  console.log(current.status === 200 ? 'Stored VAPID keys are invalid, replacing them' : 'No VAPID keys yet');
  const keys = JSON.stringify(await generateVapidKeys());
  await cf('PUT', vapidPath, keys, 'text/plain');
  let ok = false;
  for (let i = 0; i < 6 && !ok; i++) {
    await new Promise(r => setTimeout(r, 5000));
    const back = await cf('GET', vapidPath);
    ok = back.status === 200 && back.text === keys;
    if (!ok) console.log('Read back does not match yet:', back.status, back.text.slice(0, 60));
  }
  if (!ok) throw new Error('VAPID keys were not stored correctly');
  console.log('Created new VAPID keys');
}

let sub = (await cf('GET', '/workers/subdomain')).json?.result?.subdomain;
if (!sub) {
  sub = 'tvguide-' + Math.random().toString(36).slice(2, 8);
  await cf('PUT', '/workers/subdomain', { subdomain: sub });
  console.log('Registered workers.dev subdomain', sub);
}
fs.appendFileSync(process.env.GITHUB_ENV || '/dev/stdout', `WORKER_URL=https://tv-guide-push.${sub}.workers.dev\n`);
