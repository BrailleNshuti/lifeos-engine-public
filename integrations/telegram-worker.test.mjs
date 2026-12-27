import assert from "node:assert/strict";
import { handle, tick, watch } from "./telegram-worker.js";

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
// Button taps (A to D under a question): forwarded as "/pick N" from your chat only; anything else is ignored.
const tap = (chat, data) => ({ update_id: 11, callback_query: { id: "cb1", data, from: { id: chat }, message: { chat: { id: chat, type: "private" } } } });
calls.length = 0;
assert.equal((await handle(post(tap(42, "pick:3")), env, fakeFetch)).status, 200);
assert.deepEqual(JSON.parse(calls[0].init.body), { event_type: "telegram-update", client_payload: { text: "/pick 3", update_id: 11 } });
calls.length = 0;
await handle(post(tap(42, "pick:habc12345:2")), env, fakeFetch);
assert.equal(JSON.parse(calls[0].init.body).client_payload.text, "/pick habc12345 2");
calls.length = 0;
await handle(post(tap(42, "pick:l:class-001-demo:1:2")), env, fakeFetch);
assert.equal(JSON.parse(calls[0].init.body).client_payload.text, "/pick l:class-001-demo:1 2");
calls.length = 0;
await handle(post(tap(42, "hint")), env, fakeFetch);
await handle(post(tap(42, "skip")), env, fakeFetch);
assert.equal(JSON.parse(calls[0].init.body).client_payload.text, "/hint");
assert.equal(JSON.parse(calls[1].init.body).client_payload.text, "/skip");
calls.length = 0;
await handle(post(tap(99, "pick:3")), env, fakeFetch);
await handle(post(tap(42, "evil:3")), env, fakeFetch);
await handle(post(tap(42, "pick:33")), env, fakeFetch);
assert.equal(calls.length, 0, "a stranger's tap, an unknown button or a long value is never forwarded");
calls.length = 0;
await handle(post(tap(42, "bw:2027-01-04:2:done")), env, fakeFetch);
assert.equal(JSON.parse(calls[0].init.body).client_payload.text, "/bw:2027-01-04:2:done");
calls.length = 0;
await handle(post(tap(99, "bw:2027-01-04:2:done")), env, fakeFetch);
await handle(post(tap(42, "bw:2027-01-04:2:invite")), env, fakeFetch);
assert.equal(calls.length, 0, "Beyond Work requires owner chat and a bounded status action");
const groupTap = { update_id: 11, callback_query: { id: "cb1", data: "bw:2027-01-04:2:done", from: {id:999}, message: {chat:{id:-111,type:"group"}} } };
await handle(post(groupTap), {...env,TELEGRAM_CHAT_ID:"-111"}, fakeFetch);
const wrongSender = { update_id: 12, message: { chat: {id:42,type:"private"}, from:{id:999}, text:"/beyond" } };
await handle(post(wrongSender), env, fakeFetch);
assert.equal(calls.length,0,"Beyond commands and buttons require positive private owner sender");
// Explicit opt-in attested dispatch; existing routes remain unchanged when disabled.
const fakeSecret = 'synthetic-inbound-secret-0123456789';
const signingSecret = 'synthetic-signing-secret-0123456789-abcdefgh';
const wireEnv = {...env, TELEGRAM_SECRET:fakeSecret, BEYOND_ATTESTATION_SECRET:signingSecret, BEYOND_SYNC_ENABLED:'true', BEYOND_SYNC_REPO_ID:'42'};
const wireFetch = async (url, init) => {calls.push({url,init});return init.method==='GET'?{ok:true,json:async()=>({private:true,id:42,full_name:'me/data',owner:{login:'me'}})}:{ok:true};};
const ownBeyond = {update_id:41,message:{chat:{id:42,type:'private'},from:{id:42},text:'/beyond'}};
calls.length=0;
assert.equal((await handle(post(ownBeyond,fakeSecret),wireEnv,wireFetch)).status,200);
const wire = JSON.parse(calls[1].init.body);
assert.equal(wire.event_type,'telegram-beyond');
assert.deepEqual(Object.keys(wire.client_payload),['attestation']);
assert.deepEqual(Object.keys(wire.client_payload.attestation).sort(),['audience','command','issued_at','proof','update_id','version']);
assert.equal(wire.client_payload.attestation.audience,'42');
assert.match(wire.client_payload.attestation.proof,/^[a-f0-9]{64}$/);
const remoteTap = {update_id:42,callback_query:{id:'cb2',data:'bw2:'+ 'a'.repeat(24)+':skipped',from:{id:42},message:{chat:{id:42,type:'private'}}}};
calls.length=0;
assert.equal((await handle(post(remoteTap,fakeSecret),wireEnv,wireFetch)).status,200);
assert.equal(JSON.parse(calls[1].init.body).client_payload.attestation.command,'/bw2:'+ 'a'.repeat(24)+':skipped');
calls.length=0;
await handle(post({...remoteTap,callback_query:{...remoteTap.callback_query,from:{id:999}}},fakeSecret),wireEnv,fakeFetch);
await handle(post(remoteTap,fakeSecret),{...wireEnv,BEYOND_SYNC_ENABLED:'false'},fakeFetch);
assert.equal(calls.length,0,'unverified sender and disabled remote action are never dispatched');
// Config refusal: no network or new attestation when security prerequisites are absent or invalid.
for (const inbound of [undefined, '', '-', 'short', 'x'.repeat(31), 'x'.repeat(257), 'invalid token ' + 'x'.repeat(32)]) {
  calls.length=0;
  const invalidEnv={...wireEnv,TELEGRAM_SECRET:inbound};
  for (const payload of [ownBeyond, remoteTap]) {
    assert.equal((await handle(post(payload,inbound||'-'),invalidEnv,wireFetch)).status,401);
  }
  assert.equal(calls.length,0,'invalid opted-in webhook token does not dispatch');
}
for (const signing of [undefined, '', 'short', fakeSecret]) {
  calls.length=0;
  for (const payload of [ownBeyond, remoteTap]) {
    assert.equal((await handle(post(payload,fakeSecret),{...wireEnv,BEYOND_ATTESTATION_SECRET:signing},wireFetch)).status,502);
  }
  assert.equal(calls.length,0,'absent, short or reused signing token does not dispatch');
}
const publicFetch = async (url,init)=>{calls.push({url,init});return {ok:true,json:async()=>({private:false,id:42,full_name:'me/data',owner:{login:'me'}})};};
assert.equal((await handle(post(ownBeyond,fakeSecret),wireEnv,publicFetch)).status,502);
assert.equal(calls.length,1); assert.equal(calls[0].init.method,'GET');

// With a bot token the Worker also tells Telegram the tap arrived, so the button stops spinning; it never blocks the forward.
calls.length = 0;
await handle(post(tap(42, "pick:2")), { ...env, TELEGRAM_BOT_TOKEN: "bot" }, fakeFetch);
assert.equal(calls.length, 2);
assert.equal(calls[1].url, "https://api.telegram.org/botbot/answerCallbackQuery");
assert.deepEqual(JSON.parse(calls[1].init.body), { callback_query_id: "cb1" });

// Outside alarm: silent GitHub run -> one Telegram message at 3 hours, nothing at quiet hours, nothing while paused.
const wenv = { ...env, TELEGRAM_BOT_TOKEN: "bot" };
const NOON = Date.parse("2026-12-13T11:00:00Z");  // 12:00 in Berlin
const hoursAgo = (h) => new Date(NOON - h * 3600000 - 60000).toISOString();
const gh = (committed, rawText = "") => async (url, init) => {
  calls.push({ url, init });
  if (url.includes("/commits?")) return { ok: true, json: async () => [{ commit: { committer: { date: committed } } }] };
  if (url.includes("/contents/")) return { ok: true, text: async () => rawText };
  return { ok: true };
};
calls.length = 0;
assert.equal(await watch(wenv, gh(hoursAgo(3)), NOON), "alarm sent");
const sent = calls.find((c) => c.url.includes("api.telegram.org"));
assert.ok(sent && JSON.parse(sent.init.body).chat_id === "42" && !JSON.parse(sent.init.body).text.includes("tok"));
calls.length = 0;
assert.equal(await watch(wenv, gh(hoursAgo(1)), NOON), "ok");
assert.equal(await watch(wenv, gh(hoursAgo(4)), NOON), "ok", "one message per threshold, not one per hour");
assert.equal(await watch(wenv, gh(hoursAgo(3)), Date.parse("2026-12-13T03:00:00Z")), "quiet hours");
assert.equal(await watch({ ...env }, gh(hoursAgo(3)), NOON), "skipped", "no bot token, no alarm");
assert.equal(calls.filter((c) => c.url.includes("api.telegram.org")).length, 0);
assert.equal(await watch(wenv, gh(hoursAgo(3), '{"t":"pause","at":"2026-12-13T09:00","until":"2026-12-13T15:00"}\n'), NOON), "paused");
assert.equal(await watch(wenv, gh(hoursAgo(3), '{"t":"pause","at":"2026-12-13T09:00","until":"2026-12-13T15:00"}\n{"t":"pause","at":"2026-12-13T10:00","until":""}\n'), NOON), "alarm sent");
console.log("worker ok");
