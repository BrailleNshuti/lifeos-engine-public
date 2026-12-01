# Telegram check-in: setup

One bot, only you. About ten minutes. The bot token is a password: enter it only in the secret store of your scheduler, never in a file or a chat.

1. **Create the bot.** In Telegram open `@BotFather`, send `/newbot`, pick a name and a username ending in `bot`. BotFather replies with a token. Keep it private.
2. **Find your chat id.** Open your new bot, press Start, send "hi". Then open `https://api.telegram.org/bot<TOKEN>/getUpdates` in a browser; the number in `"chat":{"id":...}` is your chat id. Only that id is ever answered.
3. **Store two secrets** in the place that runs the hourly job (for example GitHub: repository, Settings, Secrets and variables, Actions): `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
4. **Run it hourly.** The job runs `lifeos telegram tick` once an hour (any scheduler works; a GitHub Actions workflow is free for a private repo within the student quota). Hours are in your time zone (`--tz`, default Europe/Berlin). Scheduled jobs can start a few minutes late, so replies are graded when the next tick runs.
5. **Answer in a few words.** A right answer gets one line. A wrong answer gets the correct answer and a short why, and that question returns later. Anything private-looking is refused, not saved.

Hours: 06:00 plan, 09:00 top three, 07:00-21:00 one question, 22:00 graded summary with a quote.
Your own questions: `life/hourly.md`, one per line: `topic | question | answer; other answer | explanation`.
Records: `logs/hourly.jsonl` (append-only). Data goes through Telegram's servers; keep questions and plans free of personal data.

## Live replies (about a minute instead of up to an hour)

A small Cloudflare Worker (`integrations/telegram-worker.js`) forwards each message you send to GitHub, which runs `lifeos telegram reply` and answers. The hourly job keeps sending the questions, plans and summary. Extra commands you can send: `next` (a question now, any hour), `/plan`, `/summary`.

1. **GitHub token for the Worker.** GitHub, Settings, Developer settings, Fine-grained tokens, Generate new token. Resource owner: you; Repository access: only your data repo; Permissions: Contents, Read and write. Copy it once.
2. **Create the Worker.** In Cloudflare (free account), Workers & Pages, Create, Hello World, name it `lifeos-telegram`, Deploy, then Edit code. Replace everything with the contents of `integrations/telegram-worker.js` and Deploy.
3. **Add four settings** (Worker, Settings, Variables and Secrets, add each as a Secret): `TELEGRAM_SECRET` (any long random text, letters and digits only; keep a copy), `TELEGRAM_CHAT_ID`, `GH_REPO` (`owner/name`), `GH_TOKEN`.
4. **Point Telegram at the Worker.** Open this address once in your browser (fill in the three parts, no spaces): `https://api.telegram.org/bot<TOKEN>/setWebhook?url=<WORKER_URL>&secret_token=<TELEGRAM_SECRET>`. You should see `"ok":true`. To go back to hourly-only, open `.../deleteWebhook`.
5. **Test.** Send `/start` to your bot. Within a minute it answers.

Limits: GitHub keeps one waiting run per workflow, so a burst of three or more messages inside the same 30 seconds can lose one. Every message uses about a minute of free Actions time. The Worker rejects anything without the secret header and anything not from your chat id.
