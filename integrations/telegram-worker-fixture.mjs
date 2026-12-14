/** Offline bridge: accept a synthetic Telegram request and capture fake transports. */
import { readFileSync } from "node:fs";
const source = readFileSync(new URL("./telegram-worker.js", import.meta.url), "utf8");
const { handle } = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));

const { update, github } = JSON.parse(readFileSync(0, "utf8"));
const env = { TELEGRAM_SECRET: "fixture", TELEGRAM_CHAT_ID: "42", GH_REPO: "example/data",
  GH_TOKEN: "synthetic", TELEGRAM_BOT_TOKEN: "synthetic" };
const request = new Request("https://worker.example/", {
  method: "POST",
  headers: { "X-Telegram-Bot-Api-Secret-Token": env.TELEGRAM_SECRET },
  body: JSON.stringify(update),
});
const dispatches = [], spinnerAcks = [];
const response = await handle(request, env, async (url, init) => {
  if (new URL(url).hostname === "api.github.com") {
    if (github === "network") throw new Error("synthetic transport failure");
    if (github === "rejected") return { ok: false };
    dispatches.push(JSON.parse(init.body));
  } else if (new URL(url).pathname.endsWith("/answerCallbackQuery")) {
    spinnerAcks.push(JSON.parse(init.body));
  } else {
    throw new Error("unexpected synthetic route");
  }
  return { ok: true };
});
console.log(JSON.stringify({ status: response.status, dispatches, spinnerAcks }));
