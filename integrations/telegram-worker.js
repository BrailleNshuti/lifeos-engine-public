// Cloudflare Worker: forwards your Telegram messages to GitHub so the engine answers within about a minute.
// It checks a secret header from Telegram and your own chat id, then starts the `telegram-update` workflow.
// Settings (Cloudflare dashboard, Settings, Variables and Secrets):
//   TELEGRAM_SECRET  random text you also give Telegram when you set the webhook
//   TELEGRAM_CHAT_ID your chat id (numbers only)
//   GH_REPO          owner/name of your data repo
//   GH_TOKEN         fine-grained GitHub token for that repo only, with Contents: read and write
//   TELEGRAM_BOT_TOKEN  lets the Worker stop a tapped button from spinning and send you the "bot looks down" alarm (never needed for grading)
// Cron Trigger (Settings, Triggers): `7 * * * *` makes the hourly check-in run on time.
const MAX_TEXT = 400;

function same(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

async function dispatch(env, body, doFetch) {
  if (!env.GH_TOKEN || !env.GH_REPO) return false;
  try {
    const res = await doFetch(`https://api.github.com/repos/${env.GH_REPO}/dispatches`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.GH_TOKEN}`, Accept: "application/vnd.github+json",
        "User-Agent": "lifeos-telegram-worker", "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    });
    return Boolean(res.ok);
  } catch {
    return false; // A transport failure is retryable, not an accepted dispatch.
  }
}

// Hourly timer: Cloudflare cron calls this. GitHub's own schedule is unreliable, this one is not.
export function tick(env, doFetch = fetch) {
  return dispatch(env, { event_type: "telegram-tick" }, doFetch);
}

// A tap under a question: only `pick:1` to `pick:9`, `hint` or `skip` from your own chat, forwarded as "/pick N", "/hint" or "/skip".
function beyondOwner(chat, sender, env) {
  const id = String(env.TELEGRAM_CHAT_ID);
  return /^[1-9]\d*$/.test(id) && chat?.type === 'private' && String(chat?.id) === id && String(sender?.id) === id;
}
const REMOTE_BEYOND_TAP = /^bw2:[a-f0-9]{24}:(?:done|skipped)$/;
const REMOTE_BEYOND_COMMAND = /^(?:\/beyond|\/bw2:[a-f0-9]{24}:(?:done|skipped))$/;

// Attest only generic, strictly allowlisted commands after verified private sender.
// No raw sender/chat IDs, content, or secret values are included in dispatch.
export async function beyondAttestation(command, updateId, issuedAt, audience, secret) {
  if (!REMOTE_BEYOND_COMMAND.test(command) || !Number.isSafeInteger(updateId) || updateId < 0 || !Number.isSafeInteger(issuedAt) || issuedAt < 1
      || typeof audience !== 'string' || !/^[1-9]\d{0,18}$/.test(audience) || typeof secret !== 'string' || new TextEncoder().encode(secret).length < 32) return null;
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey('raw', enc.encode(secret), {name:'HMAC', hash:'SHA-256'}, false, ['sign']);
  const signed = await crypto.subtle.sign('HMAC', key, enc.encode(`bw-attest-v1\n${audience}\n${updateId}\n${issuedAt}\n${command}`));
  const proof = Array.from(new Uint8Array(signed), b => b.toString(16).padStart(2,'0')).join('');
  return {version:1, audience, command, update_id:updateId, issued_at:issuedAt, proof};
}
// Telegram's configured webhook token accepts only ASCII letters/digits/_/-, max 256.
// Beyond requires an explicitly configured non-placeholder token of at least 32 characters.
function validBeyondInbound(secret) {
  return typeof secret === 'string' && /^[A-Za-z0-9_-]{32,256}$/.test(secret);
}
async function forwardBeyond(command, update, env, doFetch) {
  if (!validBeyondInbound(env.TELEGRAM_SECRET) || same(env.TELEGRAM_SECRET, env.BEYOND_ATTESTATION_SECRET)) return false;
  try {
    const attestation = await beyondAttestation(command, update.update_id, Math.floor(Date.now()/1000), String(env.BEYOND_SYNC_REPO_ID||''), env.BEYOND_ATTESTATION_SECRET);
    if (!attestation || !/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(String(env.GH_REPO)) || !env.GH_TOKEN) return false;
    const response = await doFetch(`https://api.github.com/repos/${env.GH_REPO}`, {
      method:'GET', headers:{Authorization:`Bearer ${env.GH_TOKEN}`,Accept:'application/vnd.github+json','User-Agent':'lifeos-telegram-worker','X-GitHub-Api-Version':'2022-11-28'}
    });
    if (!response.ok) return false;
    const meta = await response.json();
    if (meta.private !== true || String(meta.id) !== attestation.audience || String(meta.full_name).toLowerCase() !== String(env.GH_REPO).toLowerCase()
        || String(meta.owner?.login).toLowerCase() !== String(env.GH_REPO).split('/')[0].toLowerCase()) return false;
    return dispatch(env, {event_type:'telegram-beyond', client_payload:{attestation}}, doFetch);
  } catch { return false; }
}
async function handleTap(update, tap, env, doFetch) {
  const chat = String(((tap.message || {}).chat || {}).id);
  const m = /^(?:pick:(?:([A-Za-z0-9_.:-]{1,60}):)?([1-9])|(hint|skip))$/.exec(String(tap.data));
  const beyond = /^bw:\d{4}-\d{2}-\d{2}:\d{1,12}:(?:done|skipped)$/.test(String(tap.data));
  if (REMOTE_BEYOND_TAP.test(String(tap.data))) {
    if (env.BEYOND_SYNC_ENABLED !== 'true' || !beyondOwner(tap.message?.chat, tap.from, env)) return new Response('ok');
    const ok = await forwardBeyond('/'+tap.data, update, env, doFetch);
    return new Response(ok?'ok':'forward failed',{status:ok?200:502});
  }
  if (chat !== String(env.TELEGRAM_CHAT_ID) || (!m && !beyond)) return new Response("ok");
  if (beyond && !beyondOwner(tap.message?.chat, tap.from, env)) return new Response("ok");
  const text = beyond ? `/${tap.data}` : m[2] ? (m[1] ? `/pick ${m[1]} ${m[2]}` : `/pick ${m[2]}`) : `/${m[3]}`;
  const ok = await dispatch(env, { event_type: "telegram-update", client_payload: { text, update_id: update.update_id } }, doFetch);
  if (ok && env.TELEGRAM_BOT_TOKEN && tap.id) {
    try {
      await doFetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/answerCallbackQuery`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ callback_query_id: tap.id }) });
    } catch { /* cosmetic only */ }
  }
  return new Response(ok ? "ok" : "forward failed", { status: ok ? 200 : 502 });
}

export async function handle(request, env, doFetch = fetch) {
  if (request.method !== "POST") return new Response("method not allowed", { status: 405 });
  if (env.BEYOND_SYNC_ENABLED === 'true' && !validBeyondInbound(env.TELEGRAM_SECRET)) {
    return new Response("unauthorized", { status: 401 });
  }
  if (!same(request.headers.get("X-Telegram-Bot-Api-Secret-Token") || "", env.TELEGRAM_SECRET || "-")) {
    return new Response("unauthorized", { status: 401 });
  }
  let update;
  try { update = await request.json(); } catch { return new Response("ok"); }
  const tap = update && update.callback_query;
  if (tap) return handleTap(update, tap, env, doFetch);
  const message = update && update.message;
  if (!message || String((message.chat || {}).id) !== String(env.TELEGRAM_CHAT_ID)) return new Response("ok");
  const media = message.voice || message.audio || message.video_note;  // never forward the file, only a marker
  if (typeof message.text !== "string" && !media) return new Response("ok");
  const text = media ? "/voice" : message.text.trim().slice(0, MAX_TEXT);
  if (!text) return new Response("ok");
  const word = text.trim().toLowerCase();
  if (REMOTE_BEYOND_COMMAND.test(word) && env.BEYOND_SYNC_ENABLED === 'true') {
    if (!beyondOwner(message.chat, message.from, env)) return new Response('ok');
    const ok = await forwardBeyond(word, update, env, doFetch);
    return new Response(ok?'ok':'forward failed',{status:ok?200:502});
  }
  if (word.startsWith('/bw2:')) return new Response('ok');
  if ((word === '/beyond' || word.startsWith('/bw:')) && !beyondOwner(message.chat, message.from, env)) return new Response("ok");
  const ok = await dispatch(env, { event_type: "telegram-update", client_payload: { text, update_id: update.update_id } }, doFetch);
  return new Response(ok ? "ok" : "forward failed", { status: ok ? 200 : 502 });
}

// Outside alarm: GitHub (where the bot runs) can fail silently, so this Worker checks from the outside. If no question was logged for
// 3 hours (messages at 3, 9 and 21 hours) between 10:00 and 21:59 Berlin time and you have not paused, it sends you one Telegram message.
// It reads only the time of the newest commit to the log file and the pause lines; it never sends log text anywhere but your own chat.
const GH_HEADERS = (env) => ({ Authorization: `Bearer ${env.GH_TOKEN}`, "User-Agent": "lifeos-telegram-worker", "X-GitHub-Api-Version": "2022-11-28" });

function berlin(nowMs) {
  const s = new Date(nowMs).toLocaleString("sv-SE", { timeZone: "Europe/Berlin" });  // 2026-12-13 10:23:45
  return { hour: Number(s.slice(11, 13)), iso: s.slice(0, 16).replace(" ", "T") };
}

export async function watch(env, doFetch = fetch, nowMs = Date.now()) {
  if (!env.GH_TOKEN || !env.GH_REPO || !env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID) return "skipped";
  const local = berlin(nowMs);
  if (local.hour < 10 || local.hour > 21) return "quiet hours";
  const api = `https://api.github.com/repos/${env.GH_REPO}`;
  const list = await doFetch(`${api}/commits?sha=telegram-logs&path=logs/hourly.jsonl&per_page=1`, { headers: GH_HEADERS(env) });
  if (!list.ok) return "no log";
  const commits = await list.json();
  const when = commits && commits[0] && commits[0].commit && commits[0].commit.committer && commits[0].commit.committer.date;
  if (!when) return "no log";
  const hours = Math.floor((nowMs - Date.parse(when)) / 3600000);
  if (![3, 9, 21].includes(hours)) return "ok";
  const raw = await doFetch(`${api}/contents/logs/hourly.jsonl?ref=telegram-logs`, { headers: { ...GH_HEADERS(env), Accept: "application/vnd.github.raw" } });
  if (raw.ok) {
    let until = null;
    for (const line of (await raw.text()).split("\n")) {
      if (!line.includes('"pause"')) continue;
      try { const e = JSON.parse(line); if (e.t === "pause") until = e.until || ""; } catch { /* skip a broken line */ }
    }
    if (until && until > local.iso) return "paused";
  }
  const text = `Bot check: no question was logged for ${hours} hours. Open your data repo on GitHub, Actions, telegram-hourly, and look at the last run.`;
  const sent = await doFetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ chat_id: env.TELEGRAM_CHAT_ID, text }) });
  return sent.ok ? "alarm sent" : "alarm failed";
}

export default {
  fetch: (request, env) => handle(request, env),
  scheduled: (_event, env, ctx) => ctx.waitUntil(Promise.all([tick(env), watch(env).catch(() => "error")])),
};
