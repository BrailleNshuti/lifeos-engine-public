"""Explicit private workflow bridge for signed owner-only generic Beyond commands.

No existing workflow invokes this module. Enable only after approved private
branch, exact repo configuration and dedicated signing secret setup.
"""
import argparse
import datetime as dt
import hashlib
import hmac
import json
import os
import re

from . import beyond, beyondtransport, tgbeyond

TTL_SECONDS = 900
COMMAND = r"(?:/beyond|/bw2:[a-f0-9]{24}:(?:done|skipped))"


def verify(raw, secret, repo_id, now=None):
    """Strictly verify Worker attestation; do not expose payload or secret in errors."""
    error = "Owner command attestation was not verified."
    if not isinstance(raw, str) or len(raw) > 1024 or not isinstance(secret, str) or len(secret.encode()) < 32 or type(repo_id) is not int or repo_id <= 0:
        raise ValueError(error)
    try:
        row = json.loads(raw, object_pairs_hook=beyond._unique_pairs)
        if (not isinstance(row, dict) or set(row) != {"version", "audience", "command", "update_id", "issued_at", "proof"}
                or type(row["version"]) is not int or row["version"] != 1 or row["audience"] != str(repo_id)
                or not isinstance(row["command"], str) or not re.fullmatch(COMMAND, row["command"])
                or type(row["update_id"]) is not int or not 0 <= row["update_id"] <= 2**53-1
                or type(row["issued_at"]) is not int or not isinstance(row["proof"], str) or not re.fullmatch(r"[a-f0-9]{64}", row["proof"])):
            raise ValueError(error)
        now = now or dt.datetime.now(dt.timezone.utc)
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError(error)
        if not -30 <= int(now.timestamp()) - row["issued_at"] <= TTL_SECONDS:
            raise ValueError(error)
        message = f"bw-attest-v1\n{row['audience']}\n{row['update_id']}\n{row['issued_at']}\n{row['command']}".encode()
        proof = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(proof, row["proof"]):
            raise ValueError(error)
        return row["command"]
    except (ValueError, KeyError, TypeError, UnicodeError, RecursionError):
        raise ValueError(error) from None


def dispatch_verified(raw, secret, repo_id, api, transport, now=None):
    command = verify(raw, secret, repo_id, now)
    return tgbeyond.handle_remote(api, command, transport, owner_verified=True, now=now)


def main():  # only an explicitly approved repository_dispatch workflow may invoke
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--repo-id", required=True, type=int)
    args = parser.parse_args()
    error = "Private Beyond command was not verified; no details reported.\n"
    if (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_EVENT_NAME") != "repository_dispatch"
            or os.environ.get("GITHUB_REPOSITORY", "").casefold() != args.repo.casefold()
            or os.environ.get("GITHUB_REPOSITORY_ID") != str(args.repo_id)):
        parser.exit(1, error)
    chat = os.environ.get("TELEGRAM_CHAT_ID", "")
    telegram_bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    attestation_signing_key = os.environ.get("BEYOND_ATTESTATION_SECRET", "")
    raw = os.environ.get("LIFEOS_BEYOND_ATTESTATION", "")
    if not re.fullmatch(r"[1-9]\d*", chat) or not telegram_bot_token:
        parser.exit(1, error)
    try:
        # Verify before constructing the real Telegram client or private transport.
        command = verify(raw, attestation_signing_key, args.repo_id)
        from .telegram import TelegramApi
        api = TelegramApi(telegram_bot_token, chat)
        transport = beyondtransport.PrivateGitTransport(args.repo, args.repo_id)
        tgbeyond.handle_remote(api, command, transport, owner_verified=True)
    except (ValueError, OSError, KeyError, TypeError):
        parser.exit(1, error)
    print("Generic owner command handled; queue confirmation is distinct from Cockpit confirmation.")


if __name__ == "__main__":
    main()
