// Cloudflare Worker: forwards your Telegram messages to GitHub so the engine answers within about a minute.
// It checks a secret header from Telegram and your own chat id, then starts the `telegram-update` workflow.
// Settings (Cloudflare dashboard, Settings, Variables and Secrets):
//   TELEGRAM_SECRET  random text you also give Telegram when you set the webhook
//   TELEGRAM_CHAT_ID your chat id (numbers only)
//   GH_REPO          owner/name of your data repo
//   GH_TOKEN         fine-grained GitHub token for that repo only, with Contents: read and write
//   TELEGRAM_BOT_TOKEN  optional: lets the Worker stop a tapped button from spinning (never needed for grading)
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
  const res = await doFetch(`https://api.github.com/repos/${env.GH_REPO}/dispatches`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GH_TOKEN}`, Accept: "application/vnd.github+json",
      "User-Agent": "lifeos-telegram-worker", "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  });
  return Boolean(res.ok);
}

// Hourly timer: Cloudflare cron calls this. GitHub's own schedule is unreliable, this one is not.
export function tick(env, doFetch = fetch) {
  return dispatch(env, { event_type: "telegram-tick" }, doFetch);
}

// A tap under a question: only `pick:1` to `pick:9`, `hint` or `skip` from your own chat, forwarded as "/pick N", "/hint" or "/skip".
async function handleTap(update, tap, env, doFetch) {
  const chat = String(((tap.message || {}).chat || {}).id);
  const m = /^(?:pick:(?:([A-Za-z0-9_.:-]{1,60}):)?([1-9])|(hint|skip))$/.exec(String(tap.data));
  if (chat !== String(env.TELEGRAM_CHAT_ID) || !m) return new Response("ok");
  const text = m[2] ? (m[1] ? `/pick ${m[1]} ${m[2]}` : `/pick ${m[2]}`) : `/${m[3]}`;
  const ok = await dispatch(env, { event_type: "telegram-update", client_payload: { text, update_id: update.update_id } }, doFetch);
  if (env.TELEGRAM_BOT_TOKEN && tap.id) {
    try {
      await doFetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/answerCallbackQuery`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ callback_query_id: tap.id }) });
    } catch { /* cosmetic only */ }
  }
  return new Response(ok ? "ok" : "forward failed", { status: ok ? 200 : 502 });
}

export async function handle(request, env, doFetch = fetch) {
  if (request.method !== "POST") return new Response("method not allowed", { status: 405 });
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
  const ok = await dispatch(env, { event_type: "telegram-update", client_payload: { text, update_id: update.update_id } }, doFetch);
  return new Response(ok ? "ok" : "forward failed", { status: ok ? 200 : 502 });
}

export default {
  fetch: (request, env) => handle(request, env),
  scheduled: (_event, env, ctx) => ctx.waitUntil(tick(env)),
};
