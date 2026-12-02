// Push-alert service for the TV guide.
// - The site calls /vapid, /subscribe and /unsubscribe when the alerts switch is turned on or off.
// - A cron trigger runs every 5 minutes, reads the site's data.json, and about 15 minutes before
//   each game sends a push notification to every subscribed phone.
// Storage (Workers KV, binding SUBS): "vapid" = key pair (created by the deploy workflow),
// "sub:<hash>" = one browser subscription, "sent:<hash>" = a game already announced.

import { sendPush } from './webpush.js';

const LEAD_MIN = 16; // announce when the game starts within this many minutes (cron runs every 5)
const PUSH_HOSTS = /(^|\.)(fcm\.googleapis\.com|push\.apple\.com|push\.services\.mozilla\.com|notify\.windows\.com)$/;

export default {
  async fetch(req, env, ctx) {
    const cors = {
      'Access-Control-Allow-Origin': env.SITE_ORIGIN,
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
      'Access-Control-Max-Age': '86400',
    };
    const json = (obj, status = 200) =>
      new Response(JSON.stringify(obj), { status, headers: { ...cors, 'Content-Type': 'application/json' } });
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });

    const path = new URL(req.url).pathname;
    try {
      if (req.method === 'GET' && path === '/vapid') {
        const vapid = await env.SUBS.get('vapid', 'json');
        return vapid ? json({ publicKey: vapid.publicKey }) : json({ error: 'not ready' }, 503);
      }
      if (req.method === 'POST' && (path === '/subscribe' || path === '/unsubscribe')) {
        const text = await req.text();
        if (text.length > 4096) return json({ error: 'too large' }, 413);
        const body = JSON.parse(text);
        if (path === '/unsubscribe') {
          if (typeof body.endpoint === 'string') await env.SUBS.delete('sub:' + (await hash(body.endpoint)));
          return json({ ok: true });
        }
        const sub = cleanSubscription(body.subscription);
        if (!sub) return json({ error: 'bad subscription' }, 400);
        const key = 'sub:' + (await hash(sub.endpoint));
        const isNew = !(await env.SUBS.get(key));
        await env.SUBS.put(key, JSON.stringify(sub));
        if (isNew && body.welcome) {
          const vapid = await env.SUBS.get('vapid', 'json');
          if (vapid) await log(env, { kind: 'welcome', host: new URL(sub.endpoint).hostname, status: await sendPush(sub, {
            title: 'ההתראות פועלות',
            body: 'נודיע לכם רבע שעה לפני כל משחק, גם כשהאתר סגור.',
            tag: 'welcome',
            url: './?tab=sport',
          }, vapid, env.VAPID_SUBJECT) });
        }
        return json({ ok: true, new: isNew });
      }
      if (req.method === 'POST' && path === '/test') {
        // Sends a test alert to one phone 20 seconds from now, so it can be locked first.
        const body = JSON.parse((await req.text()).slice(0, 4096));
        const key = 'sub:' + (await hash(String(body.endpoint || '')));
        const sub = await env.SUBS.get(key, 'json');
        if (!sub) return json({ error: 'not subscribed' }, 404);
        const vapid = await env.SUBS.get('vapid', 'json');
        ctx.waitUntil((async () => {
          await new Promise(r => setTimeout(r, 20000));
          const status = await sendPush(sub, {
            title: 'התראת ניסיון',
            body: 'אם רואים את זה כשהטלפון נעול, ההתראות עובדות.',
            tag: 'test',
            url: './?tab=sport',
          }, vapid, env.VAPID_SUBJECT, 600);
          await log(env, { kind: 'test', host: new URL(sub.endpoint).hostname, status });
        })());
        return json({ ok: true });
      }
      if (req.method === 'GET' && path === '/stats') {
        // No personal data: only how many phones are subscribed and recent send results.
        const subs = await listSubscriptions(env);
        const hosts = {};
        for (const { sub } of subs) { const h = new URL(sub.endpoint).hostname; hosts[h] = (hosts[h] || 0) + 1; }
        return json({ subscribed: subs.length, hosts, log: (await env.SUBS.get('log', 'json')) || [] });
      }
      if (req.method === 'GET' && path === '/') return json({ ok: true });
      return json({ error: 'not found' }, 404);
    } catch (e) {
      return json({ error: String(e && e.message || e) }, 500);
    }
  },

  async scheduled(event, env, ctx) {
    ctx.waitUntil(announceGames(env, Date.now()));
  },
};

export async function announceGames(env, now) {
  const res = await fetch(env.DATA_URL + '?t=' + now, { cf: { cacheTtl: 0 } });
  if (!res.ok) return { sent: 0, reason: 'data ' + res.status };
  const D = await res.json();
  if (!D || D.sample || !/^\d{4}-\d{2}-\d{2}$/.test(D.date) || !Array.isArray(D.sport)) return { sent: 0, reason: 'no data' };

  const due = D.sport.filter(g => {
    if (!g || !/^\d{1,2}:\d{2}$/.test(g.time)) return false;
    const mins = (israelToUtc(D.date, g.time) - now) / 60e3;
    return mins > 0 && mins <= LEAD_MIN;
  });
  if (!due.length) return { sent: 0, reason: 'nothing due' };

  const vapid = await env.SUBS.get('vapid', 'json');
  if (!vapid) return { sent: 0, reason: 'no vapid' };
  const subs = await listSubscriptions(env);
  let sent = 0;
  for (const g of due) {
    const mark = 'sent:' + (await hash([D.date, g.time, g.teams].join('|')));
    if (await env.SUBS.get(mark)) continue;
    await env.SUBS.put(mark, '1', { expirationTtl: 3 * 86400 });
    const payload = {
      title: 'בעוד רבע שעה משחק',
      body: `${g.time}: ${g.teams}\nערוץ: ${g.channel}`,
      tag: 'game-' + D.date + '-' + g.time,
      url: './?tab=sport',
    };
    const statuses = [];
    for (const { key, sub } of subs) {
      try {
        const status = await sendPush(sub, payload, vapid, env.VAPID_SUBJECT, 30 * 60);
        statuses.push(new URL(sub.endpoint).hostname + ' ' + status);
        if (status === 404 || status === 410) await env.SUBS.delete(key);
        else if (status < 300) sent++;
      } catch (e) { statuses.push('error ' + String(e && e.message || e).slice(0, 80)); }
    }
    await log(env, { kind: 'game', game: D.date + ' ' + g.time, statuses });
  }
  return { sent };
}

// Keeps the last 30 send results (time, push service, HTTP status) for troubleshooting.
async function log(env, entry) {
  const list = (await env.SUBS.get('log', 'json')) || [];
  list.unshift({ at: new Date().toISOString(), ...entry });
  await env.SUBS.put('log', JSON.stringify(list.slice(0, 30)));
}

async function listSubscriptions(env) {
  const out = [];
  let cursor;
  do {
    const page = await env.SUBS.list({ prefix: 'sub:', cursor });
    for (const k of page.keys) {
      const sub = await env.SUBS.get(k.name, 'json');
      if (sub) out.push({ key: k.name, sub });
    }
    cursor = page.list_complete ? undefined : page.cursor;
  } while (cursor);
  return out;
}

function cleanSubscription(s) {
  try {
    const u = new URL(s.endpoint);
    if (u.protocol !== 'https:' || !PUSH_HOSTS.test(u.hostname)) return null;
    const { p256dh, auth } = s.keys || {};
    if (!/^[\w-]{80,100}$/.test(p256dh) || !/^[\w-]{16,30}$/.test(auth)) return null;
    return { endpoint: s.endpoint, keys: { p256dh, auth } };
  } catch (e) {
    return null;
  }
}

async function hash(text) {
  const d = new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text)));
  return [...d.slice(0, 16)].map(b => b.toString(16).padStart(2, '0')).join('');
}

// "2026-12-02" + "20:30" in Israel time -> UTC milliseconds (handles summer/winter time).
export function israelToUtc(date, time) {
  const [y, m, d] = date.split('-').map(Number);
  const [h, mi] = time.split(':').map(Number);
  const naive = Date.UTC(y, m - 1, d, h, mi);
  let t = naive - 2 * 3600e3;
  for (let i = 0; i < 2; i++) t = naive - offsetAt(t);
  return t;
}

const fmt = new Intl.DateTimeFormat('en-US', {
  timeZone: 'Asia/Jerusalem', hourCycle: 'h23',
  year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric',
});
function offsetAt(t) {
  const p = Object.fromEntries(fmt.formatToParts(new Date(t)).map(x => [x.type, x.value]));
  return Date.UTC(+p.year, p.month - 1, +p.day, +p.hour, +p.minute, +p.second) - Math.floor(t / 1000) * 1000;
}
