import ece from 'http_ece';
import nodeCrypto from 'node:crypto';
import { generateVapidKeys, b64u, unb64u, sendPush } from '../src/webpush.js';
import worker, { announceGames, israelToUtc } from '../src/index.js';
const assert=(c,m)=>{if(!c){console.error('FAIL',m);process.exit(1)}console.log('ok',m)};

const vapid = await generateVapidKeys();
const ua = nodeCrypto.createECDH('prime256v1'); ua.generateKeys();
const auth = nodeCrypto.randomBytes(16);
const sub = {endpoint:'https://fcm.googleapis.com/fcm/send/abc', keys:{p256dh:b64u(ua.getPublicKey()), auth:b64u(auth)}};

let captured=[];
const kv=new Map();
const env={SITE_ORIGIN:'https://idanai3.github.io',DATA_URL:'https://x/data.json',VAPID_SUBJECT:'https://idanai3.github.io/tv-guide/',
 SUBS:{async get(k,t){const v=kv.get(k);return v==null?null:(t==='json'?JSON.parse(v):v)},async put(k,v){kv.set(k,v)},async delete(k){kv.delete(k)},
 async list({prefix}){return {keys:[...kv.keys()].filter(k=>k.startsWith(prefix)).map(name=>({name})),list_complete:true}}}};
let data={date:'2026-12-02',sample:false,sport:[{time:'20:30',sport:'football',teams:'מכבי חיפה נגד בית"ר ירושלים',comp:'ליגת העל',channel:'ספורט 5'}]};
globalThis.fetch=async(url,opt)=>{ if(String(url).startsWith('https://x/')) return new Response(JSON.stringify(data));
  captured.push({url,opt}); return new Response('',{status:201}); };

// decrypt helper
function decrypt(body){ return ece.decrypt(Buffer.from(body),{version:'aes128gcm',privateKey:ua,authSecret:auth}).toString(); }
function checkJwt(h){ const m=/vapid t=([^,]+), k=(.+)/.exec(h); const [a,b,c]=m[1].split('.');
  const pub=nodeCrypto.createPublicKey({key:{kty:'EC',crv:'P-256',x:b64u(unb64u(m[2]).slice(1,33)),y:b64u(unb64u(m[2]).slice(33))},format:'jwk'});
  const ok=nodeCrypto.verify('sha256',Buffer.from(a+'.'+b),{key:pub,dsaEncoding:'ieee-p1363'},Buffer.from(unb64u(c)));
  return ok && JSON.parse(Buffer.from(unb64u(b)).toString()); }

assert(israelToUtc('2026-12-02','20:30')===Date.parse('2026-12-02T18:30:00Z'),'winter offset');
assert(israelToUtc('2026-07-02','20:30')===Date.parse('2026-07-02T17:30:00Z'),'summer offset');

// subscribe flow via fetch handler
kv.set('vapid',JSON.stringify(vapid));
const r=await worker.fetch(new Request('https://w/subscribe',{method:'POST',body:JSON.stringify({subscription:sub,welcome:true})}),env);
const rj=await r.json(); assert(rj.ok&&rj.new,'subscribe new');
assert(captured.length===1,'welcome sent'); console.log(' welcome:',decrypt(captured[0].opt.body));
const claims=checkJwt(captured[0].opt.headers.Authorization); assert(claims&&claims.aud==='https://fcm.googleapis.com','jwt valid');
const r2=await (await worker.fetch(new Request('https://w/subscribe',{method:'POST',body:JSON.stringify({subscription:sub,welcome:true})}),env)).json();
assert(!r2.new && captured.length===1,'resubscribe no welcome');
const bad=await worker.fetch(new Request('https://w/subscribe',{method:'POST',body:JSON.stringify({subscription:{...sub,endpoint:'https://evil.com/x'}})}),env);
assert(bad.status===400,'reject bad host');
const v=await (await worker.fetch(new Request('https://w/vapid'),env)).json(); assert(v.publicKey===vapid.publicKey,'vapid get');

// cron
captured=[];
let res=await announceGames(env,Date.parse('2026-12-02T18:00:00Z')); assert(res.sent===0,'30 min before: nothing');
res=await announceGames(env,Date.parse('2026-12-02T18:15:00Z')); assert(res.sent===1,'15 min before: sent');
const msg=JSON.parse(decrypt(captured[0].opt.body)); console.log(' game:',msg);
res=await announceGames(env,Date.parse('2026-12-02T18:20:00Z')); assert(res.sent===0,'no duplicate');
res=await announceGames(env,Date.parse('2026-12-02T18:31:00Z')); assert(res.sent===0,'after start: nothing');
// gone subscription removed
data.sport[0].time='21:00'; globalThis.fetch=async(url)=>String(url).startsWith('https://x/')?new Response(JSON.stringify(data)):new Response('',{status:410});
await announceGames(env,Date.parse('2026-12-02T18:45:00Z')); assert(![...kv.keys()].some(k=>k.startsWith('sub:')),'410 removes sub');
console.log('all tests passed');
