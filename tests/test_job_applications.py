import datetime as dt
import json
from pathlib import Path

from lifeos import applications, cockpit, telegram


LEDGER = Path('logs/job-applications.jsonl')


def row(eid, kind, at, aid='job-a', **fields):
    return dict(event_id=eid, application_id=aid, kind=kind, at=at, **fields)


def save(home, rows):
    path = home / LEDGER
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')


def stamps():
    return [row('pending-a', 'pending', '2027-01-03T22:00:00+01:00', company='Example Studio', role='Data assistant'),
            row('confirmed-a', 'submitted', '2027-01-04T06:00:00+01:00', evidence='receipt:example'),
            row('feedback-a', 'feedback', '2027-01-04T11:00:00+01:00', evidence='reply:example', note='Screening requested'),
            row('interview-a', 'interview', '2027-01-04T13:00:00+01:00', evidence='calendar:example',
                when='2027-01-07T10:00:00+01:00'),
            row('followup-a', 'followup', '2027-01-04T14:00:00+01:00', when='2027-01-08T10:00:00+01:00')]


def test_ledger_pending_confirmation_evidence_and_history(tmp_path):
    rows = stamps() + [row('pending-b', 'pending', '2027-01-04T15:00:00+01:00', 'job-b', company='Example Lab', role='Intern'),
                       row('unproved-b', 'submitted', '2027-01-04T16:00:00+01:00', 'job-b')]
    save(tmp_path, rows + [rows[1]])
    result = applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 4, 22))
    assert result['status'] == 'ready' and result['invalid'] == 1
    assert result['confirmed'] == result['pending'] == 1
    a = next(r for r in result['rows'] if r['application_id'] == 'job-a')
    assert a['status'] == 'interview' and a['submission_evidence'] == 'receipt:example'
    assert len(a['events']) == 5
    assert a['interview_at'].startswith('2027-01-07T10:00') and a['followup_at'].startswith('2027-01-08T10:00')


def test_missing_or_unreadable_is_not_an_empty_ledger(tmp_path):
    assert applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 4, 22))['status'] == 'missing'
    save(tmp_path, [])
    assert applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 4, 22))['status'] == 'ready'
    (tmp_path / LEDGER).write_bytes(b'\xff')
    assert applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 4, 22))['status'] == 'unavailable'


def test_window_boundaries_dst_and_pending_excluded_from_confirmed(tmp_path):
    save(tmp_path, stamps())
    night = applications.job_brief(tmp_path, dt.datetime(2027, 1, 4, 6, 55))
    day = applications.job_brief(tmp_path, dt.datetime(2027, 1, 4, 22, 59))
    assert 'pending' in night and 'Submitted' not in night
    assert 'Submitted' in day and 'Screening requested' in day
    save(tmp_path, [row('event-a', 'submitted', '2027-03-28T01:59:00+01:00', company='Example Lab', role='Intern', evidence='receipt:example'),
                    row('event-b', 'feedback', '2027-03-28T03:01:00+02:00', evidence='reply:example')])
    night = applications.job_brief(tmp_path, dt.datetime(2027, 3, 28, 6))
    assert 'Submitted' in night and 'Feedback' in night


def test_terminal_status_clears_interview_and_followup_and_keeps_proof(tmp_path):
    save(tmp_path, stamps() + [row('reject-a', 'rejected', '2027-01-04T17:00:00+01:00', evidence='reply:example')])
    a = applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 4, 22))['rows'][0]
    assert a['status'] == 'rejected' and a['confirmed'] and not a['interview_at'] and not a['followup_at']


def test_atomic_append_is_idempotent_and_rejects_bad_event(tmp_path):
    event = stamps()[0]
    assert applications.append_job_event(tmp_path, event) is True
    assert applications.append_job_event(tmp_path, event) is False
    import pytest
    with pytest.raises(ValueError):
        applications.append_job_event(tmp_path, {**event, 'role': 'Different role'})
    assert len((tmp_path / LEDGER).read_text().splitlines()) == 1


def test_cockpit_renders_job_ledger(tmp_path, monkeypatch):
    monkeypatch.setattr("lifeos.clock.now", lambda: dt.datetime(2027, 1, 4, 22))
    save(tmp_path, stamps())
    data = cockpit.build_cockpit_data(tmp_path)
    assert 'job_applications' in data
    html = cockpit.render_cockpit_html(tmp_path)
    assert 'Job applications' in html and 'submission_evidence' in html and 'receipt:example' in html


def test_telegram_digests_are_once_per_slot_even_when_retried(tmp_path):
    class Api:
        def __init__(self):
            self.sent = []
        def send(self, value, buttons=None):
            self.sent.append(value)
        def updates(self, offset):
            return []
    save(tmp_path, stamps())
    api = Api()
    for h in (6, 6, 22, 22):
        telegram.tick(tmp_path, api, 42, dt.datetime(2027, 1, 4, h, 5))
    assert sum('Job applications' in x for x in api.sent) == 2



def test_fetched_branch_is_read_without_network_and_divergence_fails_closed(tmp_path):
    import subprocess
    from lifeos import eventlog

    def git(*args):
        return subprocess.run(['git', '-C', str(tmp_path), *args], check=True, capture_output=True, text=True).stdout.strip()
    git('init', '-b', 'telegram-logs')
    git('config', 'user.name', 'Synthetic Fixture')
    git('config', 'user.email', 'fixture@example.invalid')
    save(tmp_path, stamps())
    git('add', str(LEDGER))
    tree = git('write-tree')
    rev = git('commit-tree', tree, '-m', 'fixture ledger')
    git('update-ref', 'refs/heads/telegram-logs', rev)
    git('update-ref', 'refs/remotes/origin/telegram-logs', rev)
    (tmp_path / LEDGER).unlink()
    data = applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 4, 22), display=True)
    assert data['source'] == 'fetched' and data['revision'] == rev and data['confirmed'] == 1
    assert eventlog.job_ledger(tmp_path)['status'] == 'missing'
    save(tmp_path, stamps()[:1])
    assert applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 4, 22), display=True)['confirmed'] == 1
    save(tmp_path, [row('other', 'pending', '2027-01-03T22:00:00+01:00', company='Other', role='Intern')])
    snapshot = applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 4, 22), display=True)
    assert snapshot['status'] == 'divergent' and not snapshot['rows']
    git('branch', '-m', 'main')
    import pytest
    with pytest.raises(ValueError, match='telegram-logs'):
        applications.append_job_event(tmp_path, stamps()[0])


def test_unsafe_evidence_and_conflicting_ids_do_not_confirm(tmp_path):
    rows = stamps()[:1] + [dict(stamps()[1], evidence='https://example.invalid/path?secret=1'), stamps()[1],
                           dict(stamps()[1], evidence='receipt:different')]
    save(tmp_path, rows)
    snapshot = applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 4, 22))
    assert snapshot['confirmed'] == 0 and snapshot['invalid'] == 2


def test_empty_ledger_sends_truthful_summary(tmp_path):
    save(tmp_path, [])
    assert '0 verified submissions; 0 unverified' in applications.job_brief(tmp_path, dt.datetime(2027, 1, 4, 22))



def test_cockpit_job_renderer_shows_status_history_and_scrubs_markup(tmp_path):
    import re
    import shutil
    import subprocess
    import pytest
    from lifeos.radarui import RADAR_JS

    if not shutil.which("node"):
        pytest.skip("node not installed")
    save(tmp_path, stamps())
    data = applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 4, 22))
    data["rows"][0]["role"] = "<unsafe-markup>"
    code = "\n".join(re.search(r"function " + name + r"\(.*?\n}\n", RADAR_JS, re.S).group(0)
                     for name in ("jobEvidence", "renderJobApplications"))
    script = "const DATA={job_applications:" + json.dumps(data) + "};"
    script += "const esc=s=>String(s??'').replaceAll('<','&lt;').replaceAll('>','&gt;');\n" + code
    script += "\nconsole.log(JSON.stringify([renderJobApplications(),(DATA.job_applications={status:'missing'},renderJobApplications()),jobEvidence('gmail:synthetic','submitted'),jobEvidence('gmail:synthetic','feedback')]));"
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True, encoding="utf-8")
    ready, missing, email_evidence, feedback_evidence = json.loads(result.stdout)
    assert "Verified submissions: 1" in ready and "receipt:example" in ready
    assert "&lt;unsafe-markup&gt;" in ready and "<unsafe-markup>" not in ready
    assert "No verified totals" in missing and "Verified submissions: 0" not in missing

    assert "Sent email record (not employer acknowledgment)" in email_evidence and "<a " not in email_evidence
    assert feedback_evidence == "gmail:synthetic"


def test_sent_email_evidence_proves_dispatch_not_employer_response(tmp_path):
    save(tmp_path, stamps()[:1] + [dict(stamps()[1], evidence='gmail:synthetic')])
    snapshot = applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 4, 22))
    assert snapshot['confirmed'] == 1 and snapshot['rows'][0]['status'] == 'submitted'
    text = applications.job_brief(tmp_path, dt.datetime(2027, 1, 4, 22))
    assert '1 verified submissions' in text and 'employer acknowledgment not established' in text
