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
    assert 'pending' in night and 'New verified submissions: 0' in night
    assert 'New verified submissions: 1' in day and 'Screening requested' in day
    save(tmp_path, [row('event-a', 'submitted', '2027-03-28T01:59:00+01:00', company='Example Lab', role='Intern', evidence='receipt:example'),
                    row('event-b', 'feedback', '2027-03-28T03:01:00+02:00', evidence='reply:example')])
    night = applications.job_brief(tmp_path, dt.datetime(2027, 3, 28, 6))
    assert 'New verified submissions: 1' in night and 'Feedback' in night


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
    monkeypatch.setattr("lifeos.clock.berlin_now", lambda: dt.datetime(2027, 1, 4, 22))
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
                     for name in ("jobEvidence", "jobTone", "jobGoals", "renderJobApplications"))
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



def test_digest_lists_every_new_application_before_other_events_without_double_counting(tmp_path):
    submissions = [row(f'sent-{i}', 'submitted', '2027-01-04T08:00:00+01:00', f'job-{i}',
                       company=f'Synthetic Studio {i:02}', role='Data intern', evidence=f'receipt:fixture-{i}')
                   for i in range(8)]
    old = row('old', 'submitted', '2027-01-04T05:59:59+01:00', 'old-job',
              company='Previous Studio', role='Data intern', evidence='receipt:prior')
    duplicate = dict(submissions[0], event_id='new-evidence', at='2027-01-04T15:00:00+01:00')
    old_update = dict(old, event_id='old-update', at='2027-01-04T12:00:00+01:00')
    feedback = row('reply', 'feedback', '2027-01-04T18:00:00+01:00', 'job-7', evidence='reply:example', note='Screening requested')
    pending = row('pending', 'pending', '2027-01-04T19:00:00+01:00', 'pending-job', company='Pending Studio', role='Intern')
    action = row('follow', 'followup', '2027-01-04T20:00:00+01:00', 'job-0', when='2027-01-06T09:00:00+01:00')
    save(tmp_path, [old, *submissions, submissions[0], duplicate, old_update, feedback, pending, action])
    digest = applications.job_brief(tmp_path, dt.datetime(2027, 1, 4, 22))
    assert 'New verified submissions: 8' in digest
    assert 'All time: 9 verified submissions; 1 unverified.' in digest
    new, other = digest.split('📬 OTHER RECORDED EVENTS', 1)
    assert 'Previous Studio' not in new and new.count('• Synthetic Studio 00 - Data intern') == 1
    assert all(f'Synthetic Studio {i:02} - Data intern' in new for i in range(8))
    assert 'Screening requested' in new and 'Pending Studio' in other
    assert 'Follow-up: Synthetic Studio 00' in new
    assert 'Submission evidence updated' in other


def test_digest_overflow_names_omitted_submission_event_and_action_counts(tmp_path):
    import re

    records = [row(f'sent-{i}', 'submitted', '2027-01-04T08:00:00+01:00', f'job-{i}',
                   company=f'Synthetic Studio {i:02} ' + '🎯' * 40, role='Data intern ' + '🎯' * 80,
                   evidence=f'receipt:fixture-{i}') for i in range(30)]
    records.append(row('follow', 'followup', '2027-01-04T09:00:00+01:00', 'job-0', when='2027-01-06T09:00:00+01:00'))
    save(tmp_path, records)
    digest = applications.job_brief(tmp_path, dt.datetime(2027, 1, 4, 22))
    assert 'New verified submissions: 30' in digest
    assert len(digest.encode('utf-16-le')) // 2 <= 3200
    match = re.search(r'Omitted: (\d+) new submission\(s\), (\d+) other event\(s\), (\d+) next action\(s\)', digest)
    assert match and 'Cockpit' in digest
    omitted_submissions, omitted_events, omitted_actions = map(int, match.groups())
    assert digest.count('• Synthetic Studio') + omitted_submissions == 30
    assert int('Followup:' in digest) + omitted_events == 1
    assert int('Follow-up:' in digest) + omitted_actions == 1


def test_job_feedback_accepts_explicit_screening_but_rejects_misclassified_events(tmp_path):
    import pytest

    base = stamps()[2]
    assert applications._job_event(dict(base, stage='screening'))['stage'] == 'screening'
    with pytest.raises(ValueError):
        applications._job_event(dict(base, stage='unknown'))
    with pytest.raises(ValueError):
        applications._job_event(dict(stamps()[1], stage='screening'))


def test_cockpit_job_colours_distinguish_progress_from_acknowledgment(tmp_path):
    import re
    import shutil
    import subprocess
    import pytest
    from lifeos.radarui import RADAR_JS

    if not shutil.which('node'):
        pytest.skip('node not installed')
    defs = {
        'Waiting': [], 'Receipt': [('feedback', 'Receipt acknowledged', {})],
        'Unknown': [('feedback', 'A message arrived', {})],
        'Screening': [('feedback', 'Details requested', {'stage': 'screening'})],
        'Legacy': [('feedback', 'Employer requests availability this month.', {})],
        'Interview': [('interview', '', {'when': '2027-01-07T10:00:00+01:00'})],
        'Cancelled': [('interview', '', {'when': '2027-01-07T10:00:00+01:00'}), ('interview_cancelled', '', {})],
        'Offered': [('offer', '', {})],
        'Rejected': [('feedback', 'Details requested', {'stage': 'screening'}), ('rejected', '', {})],
        'Withdrawn': [('feedback', 'Details requested', {'stage': 'screening'}), ('withdrawn', '', {})],
        'Followed': [('followup_sent', '', {})],
        'Bounced': [('pending', 'Delivery failed', {})],
    }
    rows = []
    for i, (company, events) in enumerate(defs.items()):
        aid = f'job-{i}'
        rows.append(row(f'sent-{i}', 'submitted', '2027-01-04T06:00:00+01:00', aid,
                        company=company, role='Intern', evidence='receipt:example'))
        for k, (kind, note, extra) in enumerate(events):
            fields = dict(extra, note=note) if note else extra
            event_id = f'bounce-{i}-{k}' if company == 'Bounced' else f'event-{i}-{k}'
            rows.append(row(event_id, kind, f'2027-01-04T{10+k}:00:00+01:00', aid,
                            evidence='reply:example', **fields))
    save(tmp_path, rows)
    data = applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 4, 22))
    script = 'const DATA={job_applications:' + json.dumps(data) + '}; const esc=s=>String(s??\'\');\n' + RADAR_JS
    script += '\nconsole.log(renderJobApplications());'
    result = subprocess.run(['node', '-e', script], capture_output=True, text=True, check=True, encoding='utf-8')
    classes = dict((company, css) for css, company in re.findall(r'<details class="([^"]+)"><summary><span class="t">(\w+)', result.stdout))
    for name in ('Waiting', 'Receipt', 'Unknown', 'Cancelled', 'Withdrawn', 'Followed', 'Bounced'):
        assert classes[name] == 'rd-row'
    for name in ('Screening', 'Legacy', 'Interview'):
        assert classes[name] == 'rd-row job-proceeding'
    assert classes['Rejected'] == 'rd-row job-rejected'
    assert classes['Offered'] == 'rd-row job-accepted'
    assert 'Offer / accepted: 1' in result.stdout
    assert 'Rejected: 1' in result.stdout and 'Progressing: 3' in result.stdout
    assert 'Today (Berlin)' in result.stdout and 'This week (Mon–Sun)' in result.stdout
    assert '150' in result.stdout and '1000' in result.stdout
    assert 'Proceeding' in result.stdout
    assert 'Delivery failed · unverified' in result.stdout


def test_job_goal_counts_use_first_successful_submission_in_berlin_calendar(tmp_path):
    def sent(aid, eid, at):
        return row(eid, 'submitted', at, aid, company='Synthetic Studio', role='Intern', evidence='receipt:example')

    records = [sent('old', 'old-sent', '2027-01-03T23:59:59+01:00'),
               sent('weekly', 'weekly-sent', '2027-01-04T00:00:00+01:00'),
               sent('weekly', 'weekly-evidence', '2027-01-05T07:00:00+01:00'),
               sent('today', 'today-sent', '2027-01-05T08:00:00+01:00'),
               sent('undeliv', 'undeliv-sent', '2027-01-05T08:30:00+01:00'),
               row('bounce-undeliv', 'pending', '2027-01-05T08:45:00+01:00', 'undeliv', note='Delivery failed'),
               sent('retry', 'retry-first', '2027-01-04T08:00:00+01:00'),
               row('bounce-retry', 'pending', '2027-01-04T09:00:00+01:00', 'retry', note='Delivery failed'),
               sent('retry', 'retry-sent', '2027-01-05T09:00:00+01:00'),
               row('draft', 'pending', '2027-01-05T10:00:00+01:00', 'draft', company='Draft', role='Intern'),
               sent('future', 'future-sent', '2027-01-06T08:00:00+01:00')]
    save(tmp_path, records + [records[3]])
    data = applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 5, 12))
    assert data['goals'] == {'today': 2, 'week': 3, 'verified': 4, 'date': '2027-01-05', 'week_start': '2027-01-04'}
    assert data['confirmed'] == 5  # existing receipt/digest projection deliberately unchanged
    by_id = {r['application_id']: r for r in data['rows']}
    assert by_id['undeliv']['confirmed'] and not by_id['undeliv']['goal_verified']
    assert by_id['retry']['goal_verified'] and not by_id['draft']['goal_verified']
    midnight = applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 11, 0))
    assert midnight['goals']['today'] == midnight['goals']['week'] == 0


def test_berlin_clock_rolls_to_next_week_before_utc_midnight(monkeypatch):
    from lifeos import clock
    monkeypatch.setattr(clock, '_utc_now', lambda: dt.datetime(2027, 1, 10, 23, 30, tzinfo=dt.timezone.utc))
    monkeypatch.setattr(clock, 'now', lambda: dt.datetime(2027, 1, 11, 0, 30))  # explicit Berlin fallback
    assert clock.berlin_now() == dt.datetime(2027, 1, 11, 0, 30)

def test_digest_mobile_summary_compacts_busy_days_and_preserves_every_company(tmp_path):
    records = [row(f'sent-{i}', 'submitted', '2027-01-04T08:00:00+01:00', f'job-{i}',
                   company=f'Synthetic Studio {i:02}', role='Data engineering and automation assistant',
                   evidence=f'receipt:fixture-{i}') for i in range(67)]
    records += [
        row('generic', 'feedback', '2027-01-04T09:00:00+01:00', 'job-1', evidence='reply:one', note='Receipt acknowledged'),
        row('screening', 'feedback', '2027-01-04T09:30:00+01:00', 'job-2', evidence='reply:two', stage='screening'),
        row('reject', 'rejected', '2027-01-04T10:00:00+01:00', 'job-3', evidence='reply:three'),
        row('offer', 'offer', '2027-01-04T11:00:00+01:00', 'job-4', evidence='reply:four'),
        row('due', 'interview', '2027-01-04T12:00:00+01:00', 'job-5', evidence='calendar:five',
            when='2027-01-06T09:00:00+01:00'),
    ]
    save(tmp_path, records)
    digest = applications.job_brief(tmp_path, dt.datetime(2027, 1, 4, 22))
    assert 'Evening report' in digest and 'New verified submissions: 67' in digest
    assert 'Today  67/150' in digest and 'Week  67/1000' in digest
    assert 'Proceeding 2' in digest and 'Rejected 1' in digest and 'Offers 1' in digest and 'Other 63' in digest
    assert 'Interview: Synthetic Studio 05' in digest
    assert digest.index('NEXT ACTIONS') < digest.index('NEW SUBMISSIONS')
    assert digest.index('KEY UPDATES') < digest.index('NEW SUBMISSIONS')
    assert '🟢 Screening: Synthetic Studio 02' in digest and '🔴 Rejected: Synthetic Studio 03' in digest
    assert '🟡 Offer: Synthetic Studio 04' in digest
    assert all(f'• Synthetic Studio {i:02}' in digest for i in range(67))
    assert 'companies (full roles in Cockpit)' in digest
    assert len(digest.encode('utf-16-le')) // 2 <= 3200


def test_digest_empty_and_missing_avoid_false_counts(tmp_path):
    missing = applications.job_brief(tmp_path, dt.datetime(2027, 1, 4, 6))
    assert 'Morning report' in missing and 'Ledger not available' in missing and '0 verified submissions' not in missing
    save(tmp_path, [])
    digest = applications.job_brief(tmp_path, dt.datetime(2027, 1, 4, 6))
    assert 'No new recorded events' in digest and 'Today  0/150' in digest
    assert 'No recorded interview or follow-up' in digest


def test_occurrence_goals_and_recorded_digest_are_distinct(tmp_path):
    records = [
        row(f"record-{i}", "submitted", "2027-01-05T12:00:00+01:00", f"fixture-{i}",
            company="Synthetic Studio", role="Intern", evidence=f"receipt:sample-{i}",
            occurred_at=("2027-01-04T11:00:00+01:00" if i < 5 else "2027-01-05T11:00:00+01:00"),
            occurred_at_source="receipt")
        for i in range(7)
    ]
    save(tmp_path, records + records)
    snap = applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 5, 22), display=True)
    assert snap["invalid"] == 0
    assert snap["goals"]["verified"] == snap["confirmed"] == 7
    assert snap["goals"]["today"] == 2 and snap["goals"]["week"] == 7
    assert snap["recorded_goals"]["today"] == snap["recorded_goals"]["week"] == 7
    assert "New verified submissions: 0" in applications.job_brief(tmp_path, dt.datetime(2027, 1, 4, 22))
    assert "New verified submissions: 7" in applications.job_brief(tmp_path, dt.datetime(2027, 1, 5, 22))
    assert all(e["occurred_at_source"] == "receipt" for a in snap["rows"] for e in a["events"])


def test_occurrence_validation_is_paired_and_submission_only():
    import pytest
    base = row("one", "submitted", "2027-01-05T12:00:00+01:00", company="Example", role="Intern", evidence="receipt:sample")
    pair = {"occurred_at":"2027-01-04T11:00:00+01:00", "occurred_at_source":"dispatch"}
    assert applications._job_event(base) == base
    assert applications._job_event(dict(base, **pair))["occurred_at_source"] == "dispatch"
    for fields in [
        {"occurred_at": pair["occurred_at"]}, {"occurred_at_source": "receipt"},
        dict(pair, occurred_at_source="unknown"), dict(pair, occurred_at_source=[]),
        dict(pair, occurred_at="2027-01-05T13:00:00+01:00"),
        dict(pair, occurred_at="2027-01-04T11:00:00"),
        dict(pair, occurred_at="2027-01-04T11:00:00+00:00"),
        dict(pair, kind="feedback"),
    ]:
        with pytest.raises(ValueError):
            applications._job_event(dict(base, **fields))


def test_occurrence_preserves_bounce_and_legacy_proxy(tmp_path):
    base = dict(company="Example Studio", role="Intern", evidence="receipt:example")
    records = [
        row("old", "submitted", "2027-01-04T09:00:00+01:00", "old", **base),
        row("first", "submitted", "2027-01-05T10:00:00+01:00", "retry", **base,
            occurred_at="2027-01-04T10:00:00+01:00", occurred_at_source="receipt"),
        row("bounce-retry", "pending", "2027-01-05T11:00:00+01:00", "retry"),
        row("retry", "submitted", "2027-01-05T12:00:00+01:00", "retry", **base,
            occurred_at="2027-01-05T11:30:00+01:00", occurred_at_source="dispatch"),
    ]
    save(tmp_path, records)
    snap = applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 5, 22), display=True)
    assert snap["goals"]["verified"] == snap["goals"]["week"] == 2
    assert snap["goals"]["today"] == 1
    assert snap["invalid"] == 0


def test_occurrence_cockpit_renders_evidence_recorded_and_proxy_times(tmp_path):
    import shutil
    import subprocess
    import pytest
    from lifeos.radarui import RADAR_JS
    if not shutil.which("node"):
        pytest.skip("Node required for actual renderer")
    base = dict(company="Example Studio", role="Intern", evidence="receipt:example")
    records = [
        row("old", "submitted", "2027-01-04T09:00:00+01:00", "old", **base),
        row("new", "submitted", "2027-01-05T12:00:00+01:00", "new", **base,
            occurred_at="2027-01-04T11:00:00+01:00", occurred_at_source="receipt"),
    ]
    save(tmp_path, records)
    snap = applications.job_snapshot(tmp_path, dt.datetime(2027, 1, 5, 22), display=True)
    script = "const DATA={job_applications:" + json.dumps(snap) + "}; const esc=s=>String(s??'');" + RADAR_JS
    script += "\\nconsole.log(renderJobApplications());"
    result = subprocess.run(["node","-e",script.replace("\\nconsole", "\nconsole")], capture_output=True, text=True, check=True, encoding="utf-8")
    assert "Evidence time (receipt): 2027-01-04T11:00:00+01:00" in result.stdout
    assert "Recorded: 2027-01-05T12:00:00+01:00" in result.stdout
    assert "Occurrence unknown; recorded time is the goal proxy." in result.stdout
    assert "0 / 150" in result.stdout and "2 / 1000" in result.stdout


def test_private_campaign_goals_use_active_days_and_keep_event_windows(tmp_path):
    cfg = tmp_path / "life" / "job-application-goals.json"
    cfg.parent.mkdir()
    cfg.write_text(json.dumps({"start": "2027-02-03", "end": "2027-02-14", "daily_target": 50}), encoding="utf-8")
    records = [
        row(f"ev-{i}", "submitted", "2027-02-05T12:00:00+01:00", f"job-{i}",
            company="Example Studio", role="Intern", evidence=f"receipt:sample-{i}",
            occurred_at=f"2027-02-0{day}T10:00:00+01:00", occurred_at_source="receipt")
        for i, day in enumerate((1, 2, 3, 5))
    ]
    save(tmp_path, records)
    snap = applications.job_snapshot(tmp_path, dt.datetime(2027, 2, 5, 22), display=True)
    goals = snap["goals"]
    assert (goals["today"], goals["week"], goals["campaign_week"]) == (1, 4, 2)
    assert (goals["daily_target"], goals["weekly_target"], goals["campaign_status"]) == (50, 250, "active")
    assert snap["recorded_goals"]["today"] == 4
    digest = applications.job_brief(tmp_path, dt.datetime(2027, 2, 5, 22))
    assert "New verified submissions: 4" in digest and "Today  1/50" in digest and "Week  2/250" in digest
    nextweek = applications.job_snapshot(tmp_path, dt.datetime(2027, 2, 8, 22))["goals"]
    assert (nextweek["weekly_target"], nextweek["campaign_week"]) == (350, 0)
    final = applications.job_snapshot(tmp_path, dt.datetime(2027, 2, 14, 22))["goals"]
    assert final["campaign_status"] == "active" and final["weekly_target"] == 350
    expired = applications.job_snapshot(tmp_path, dt.datetime(2027, 2, 15, 22))["goals"]
    assert expired["daily_target"] == expired["weekly_target"] == 0
    assert "no active quota" in applications.job_brief(tmp_path, dt.datetime(2027, 2, 15, 22))
    before = applications.job_snapshot(tmp_path, dt.datetime(2027, 2, 2, 22))["goals"]
    assert before["campaign_status"] == "inactive"


def test_invalid_campaign_does_not_invent_goal(tmp_path):
    cfg = tmp_path / "life" / "job-application-goals.json"
    cfg.parent.mkdir()
    save(tmp_path, [])
    for value in ('{}', '{"start":"2027-02-03","end":"2027-02-14","daily_target":true}',
                  '{"start":"2027-02-03","end":"2027-02-14","daily_target":50,"daily_target":60}',
                  '{"start":"2027-02-30","end":"2027-02-14","daily_target":50}'):
        cfg.write_text(value, encoding="utf-8")
        goals = applications.job_snapshot(tmp_path, dt.datetime(2027, 2, 5, 22))["goals"]
        assert goals["campaign_status"] == "unavailable" and goals["daily_target"] == 0

def test_campaign_renderer_active_and_expired(tmp_path):
    import shutil
    import subprocess
    import pytest
    from lifeos.radarui import RADAR_JS
    if not shutil.which("node"):
        pytest.skip("Node required for actual renderer")
    cfg = tmp_path / "life" / "job-application-goals.json"
    cfg.parent.mkdir()
    cfg.write_text(json.dumps({"start": "2027-02-03", "end": "2027-02-14", "daily_target": 50}), encoding="utf-8")
    save(tmp_path, [])
    def render(date):
        snap = applications.job_snapshot(tmp_path, date, display=True)
        script = "const DATA={job_applications:" + json.dumps(snap) + "}; const esc=s=>String(s??'');" + RADAR_JS
        result = subprocess.run(["node", "-e", script + "\nconsole.log(renderJobApplications());"],
                                capture_output=True, text=True, check=True, encoding="utf-8")
        return result.stdout
    active = render(dt.datetime(2027, 2, 5, 22))
    assert "0 / 50" in active and "0 / 250" in active and "Campaign week" in active
    expired = render(dt.datetime(2027, 2, 15, 22))
    assert "No active quota" in expired and "0 / 150" not in expired
    cfg.write_text("{}", encoding="utf-8")
    assert "Goal settings unavailable" in render(dt.datetime(2027, 2, 5, 22))
