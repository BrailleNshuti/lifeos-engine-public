import assert from "node:assert/strict";
import { handle, tick } from "./telegram-worker.js";

const env = { TELEGRAM_SECRET: "s3cret", TELEGRAM_CHAT_ID: "42", GH_REPO: "me/data", GH_TOKEN: "tok" };
const calls = [];
const fakeFetch = async (url, init) => { calls.push({ url, init }); return { ok: true }; };
const post = (body, secret = "s3cret") => new Request("https://w.example/", {
  method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": secret }, body: JSON.stringify(body) });
const msg = (chat, text) => ({ update_id: 7, message: { chat: { id: chat }, text } });

assert.equal((await handle(new Request("https://w.example/"), env, fakeFetch)).status, 405);
assert.equal((await handle(post(msg(42, "hi"), "wrong"), env, fakeFetch)).status, 401);
assert.equal((await handle(post(msg(99, "hi")), env, fakeFetch)).status, 200);
assert.equal((await handle(post({ update_id: 1, message: { chat: { id: 42 } } }), env, fakeFetch)).status, 200);
assert.equal(calls.length, 0, "nothing forwarded for strangers, wrong secret or non-text");
const ok = await handle(post(msg(42, "  having  ")), env, fakeFetch);
assert.equal(ok.status, 200);
assert.equal(calls.length, 1);
assert.equal(calls[0].url, "https://api.github.com/repos/me/data/dispatches");
assert.equal(calls[0].init.headers.Authorization, "Bearer tok");
assert.deepEqual(JSON.parse(calls[0].init.body), { event_type: "telegram-update", client_payload: { text: "having", update_id: 7 } });
const fail = await handle(post(msg(42, "x")), env, async () => ({ ok: false }));
assert.equal(fail.status, 502);
// Hourly timer (Cloudflare cron): one dispatch, no message text, never leaks the token on failure.
calls.length = 0;
assert.equal(await tick(env, fakeFetch), true);
assert.equal(calls.length, 1);
assert.equal(calls[0].url, "https://api.github.com/repos/me/data/dispatches");
assert.equal(calls[0].init.headers.Authorization, "Bearer tok");
assert.deepEqual(JSON.parse(calls[0].init.body), { event_type: "telegram-tick" });
assert.equal(await tick(env, async () => ({ ok: false })), false);
assert.equal(await tick({ ...env, GH_TOKEN: "" }, fakeFetch), false, "no token, no call");
// Voice notes, audio and video notes cannot be read: forward a marker so the bot can say so, never the file.
calls.length = 0;
const voice = await handle(post({ update_id: 9, message: { chat: { id: 42 }, voice: { duration: 3, file_id: "x" } } }), env, fakeFetch);
assert.equal(voice.status, 200);
assert.deepEqual(JSON.parse(calls[0].init.body), { event_type: "telegram-update", client_payload: { text: "/voice", update_id: 9 } });
calls.length = 0;
await handle(post({ update_id: 10, message: { chat: { id: 99 }, voice: { duration: 3 } } }), env, fakeFetch);
assert.equal(calls.length, 0, "a stranger's voice note is ignored");
console.log("worker ok");
