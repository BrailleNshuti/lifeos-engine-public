"""Synthetic collision regression: an opaque callback is not user-entered financial data."""
import datetime as dt
import hashlib
import re
import types
import uuid

import pytest

from lifeos import choices, guard, quizbank, telegram
from test_tgresume import Bot, test_keep_carries_exact_third_question_through_one_slot as _keep_round

NOW = dt.datetime(2026, 12, 14, 11, 12)
COLLISION = 520  # deterministic UUIDv4 integer; its legacy digest plus choice 1 matches the card-shape guard
REFUSAL = 'Not saved: that looks too long or private. Send a short answer.'


def generated(n):
    return uuid.UUID(int=n, version=4)


def old_callback(qid, n, option=1):
    digest = hashlib.sha1(generated(n).hex.encode()).hexdigest()[:12]
    return f'pick:{qid}:{digest}:{option}'


def synthetic_ids(monkeypatch, home, leading):
    monkeypatch.setattr(guard, 'PRIVATE_PATTERNS', home / 'fixture-patterns.txt')
    safe = [n for n in range(100) if all(not guard.scan_text(telegram._tap_text(old_callback('b0', n, option)), ())
                                        for option in range(1, 9))]
    ids = iter([*leading, *safe])
    monkeypatch.setattr(telegram, 'uuid', types.SimpleNamespace(uuid4=lambda: generated(next(ids))))


def answers(home):
    return [e for e in telegram.read_events(home) if e['t'] == 'answered']


def test_exact_keep_round_with_second_opaque_callback_privacy_collision(tmp_path, monkeypatch):
    synthetic_ids(monkeypatch, tmp_path, [0, COLLISION])
    command = telegram._tap_text(old_callback('b1', COLLISION))
    assert [f[2] for f in guard.scan_text(command, ())] == ['Card number']
    # The original workbench test must now pass even with the collision fixed in advance.
    _keep_round(tmp_path)


def test_old_issued_callback_only_works_for_matching_current_chat_and_attempt(tmp_path, monkeypatch):
    synthetic_ids(monkeypatch, tmp_path, [COLLISION])

    class PollBot(Bot):
        incoming = []

        def updates(self, offset):
            return self.incoming

    bot = PollBot()
    telegram.reply(tmp_path, bot, '/round', NOW)
    callback = old_callback('b0', COLLISION)
    assert bot.sent[-1][1][0][0][1] == callback  # exact legacy wire compatibility
    assert guard.scan_text(telegram._tap_text(callback), ())
    sent = len(bot.sent)

    def tap(uid, chat):
        bot.incoming = [{'update_id': uid, 'callback_query': {'data': callback,
                        'message': {'chat': {'id': chat, 'type': 'private'}}, 'from': {'id': chat}}}]
        telegram.tick(tmp_path, bot, 42, NOW)

    tap(100, 99)  # unrelated chat cannot submit the owner's callback
    assert not answers(tmp_path) and len(bot.sent) == sent
    tap(101, 42)
    assert len(answers(tmp_path)) == 1 and bot.sent[-1][1]
    assert telegram._pending(telegram.read_events(tmp_path))['qid'] == 'b1'
    tap(101, 42)  # duplicate update cannot score again
    assert len(answers(tmp_path)) == 1
    tap(102, 42)  # distinct update with old stale callback cannot score the next prompt
    assert len(answers(tmp_path)) == 1 and bot.sent[-1] == (REFUSAL, None)
    assert telegram._pending(telegram.read_events(tmp_path))['qid'] == 'b1'
    assert not any(e.get('text') == telegram._tap_text(callback) for e in telegram.read_events(tmp_path))


def test_forged_malformed_and_invalid_callbacks_do_not_get_privacy_exception(tmp_path, monkeypatch):
    synthetic_ids(monkeypatch, tmp_path, [COLLISION])
    bot = Bot()
    telegram.reply(tmp_path, bot, '/round', NOW)
    exact = telegram._tap_text(old_callback('b0', COLLISION))
    pending = telegram._pending(telegram.read_events(tmp_path))
    forged = telegram._tap_text(old_callback('b99', COLLISION))
    for value in (forged, exact + ' extra text'):
        before = telegram.read_events(tmp_path)
        telegram.reply(tmp_path, bot, value, NOW)
        assert bot.sent[-1] == (REFUSAL, None) and telegram.read_events(tmp_path) == before
    monkeypatch.setattr(telegram, 'private_patterns', lambda: [re.compile('/pick')])
    invalid = telegram._tap_text(old_callback('b0', COLLISION, 9))
    telegram.reply(tmp_path, bot, invalid, NOW)
    assert bot.sent[-1] == (REFUSAL, None) and not answers(tmp_path)
    assert telegram._pending(telegram.read_events(tmp_path)) == pending


def test_non_generated_ask_identity_cannot_get_privacy_exception(tmp_path, monkeypatch):
    synthetic_ids(monkeypatch, tmp_path, [])
    # A malformed producer could store an arbitrary hexadecimal value. It is not a generated UUID4.
    def collides(n):
        digest = hashlib.sha1(uuid.UUID(int=n).hex.encode()).hexdigest()[:12]
        return any(f[2] == 'Card number' for f in guard.scan_text(f'/pick b0:{digest} 1', ()))

    malformed = next(uuid.UUID(int=n) for n in range(100000) if collides(n))
    assert malformed.version != 4
    monkeypatch.setattr(telegram, 'uuid', types.SimpleNamespace(uuid4=lambda: malformed))
    bot = Bot()
    telegram.reply(tmp_path, bot, '/round', NOW)
    before = telegram.read_events(tmp_path)
    callback = bot.sent[-1][1][0][0][1]
    assert guard.scan_text(telegram._tap_text(callback), ())
    telegram.reply(tmp_path, bot, telegram._tap_text(callback), NOW)
    assert bot.sent[-1] == (REFUSAL, None) and telegram.read_events(tmp_path) == before


@pytest.mark.parametrize("open_round", [False, True])
def test_same_privacy_shape_in_free_text_is_still_refused_without_note(tmp_path, monkeypatch, open_round):
    synthetic_ids(monkeypatch, tmp_path, [])
    digest = old_callback('b0', COLLISION).split(':')[2]
    note = 'Fictional note ' + digest + ' 1'
    assert [f[2] for f in guard.scan_text(note, ())] == ['Card number']
    bot = Bot()
    if open_round:
        telegram.reply(tmp_path, bot, '/round', NOW)
    before = telegram.read_events(tmp_path)
    telegram.reply(tmp_path, bot, note, NOW)
    assert bot.sent[-1] == (REFUSAL, None) and telegram.read_events(tmp_path) == before


@pytest.mark.parametrize("condition", ["changed", "missing", "newer_drill"])
def test_non_current_question_cannot_get_privacy_exception(tmp_path, monkeypatch, condition):
    synthetic_ids(monkeypatch, tmp_path, [COLLISION])
    bot = Bot()
    telegram.reply(tmp_path, bot, '/round', NOW)
    callback = bot.sent[-1][1][0][0][1]
    if condition == "changed":
        old = quizbank.BANK[0]
        monkeypatch.setattr(quizbank, 'BANK', ((old[0], 'Changed fictional question?', *old[2:]), *quizbank.BANK[1:]))
    elif condition == "missing":
        monkeypatch.setattr(quizbank, 'BANK', ())
    else:
        telegram.reply(tmp_path, bot, '/sql', NOW)
        events = telegram.read_events(tmp_path)
        assert telegram._open_drill(events, telegram._pending(events), NOW)
    before = telegram.read_events(tmp_path)
    telegram.reply(tmp_path, bot, telegram._tap_text(callback), NOW)
    assert bot.sent[-1] == (REFUSAL, None) and telegram.read_events(tmp_path) == before


@pytest.mark.parametrize("raw_flagged", [False, True])
def test_resolved_option_is_scanned_before_persisting_answer(tmp_path, monkeypatch, raw_flagged):
    synthetic_ids(monkeypatch, tmp_path, [0])
    (tmp_path / 'fixture-patterns.txt').write_text('fixture-hidden-phrase\n' + ('/pick\n' if raw_flagged else ''), encoding='utf-8')
    hidden = 'fixture-hidden-phrase'
    monkeypatch.setattr(quizbank, 'BANK', (('sql', 'Fictional question?', (hidden,), 'Example explanation.', ('one', 'two', 'three')),))
    bot = Bot()
    telegram.reply(tmp_path, bot, '/round', NOW)
    pending = telegram._pending(telegram.read_events(tmp_path))
    question = quizbank.find_question(tmp_path, pending['qid'])
    option = choices.options(question, pending['ask_id']).index(hidden)
    callback = bot.sent[-1][1][0][option][1]
    assert guard.scan_text(hidden, guard.private_patterns())
    assert bool(guard.scan_text(telegram._tap_text(callback), guard.private_patterns())) == raw_flagged
    before = telegram.read_events(tmp_path)
    telegram.reply(tmp_path, bot, telegram._tap_text(callback), NOW)
    assert bot.sent[-1] == (REFUSAL, None) and telegram.read_events(tmp_path) == before
    assert not answers(tmp_path)
