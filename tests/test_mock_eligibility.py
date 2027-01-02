"""Mock setup reports current evidence, without generating papers or changing a sitting."""
import datetime as dt
import json
import shutil
import subprocess

import pytest
from lifeos import clock, telegram, mockui, fullexam, coveredrecall
from test_cockpit_mock import _server, _post
from test_partial_mocks import _home
from test_tgresume import Bot

DAY = dt.date(2030, 1, 6)


def _configured(home, pilot=False, units=True):
    _home(home, served=14)
    (home / 'life').mkdir()
    (home / 'logs' / 'hourly.jsonl').write_text('', encoding='utf-8')
    mapped = {str(i): [f'db-{i*2-1:02d}', f'db-{i*2:02d}'] for i in range(1, 8)} if units else {}
    config = {'starts': '2030-01-05', 'units': {'db': mapped}, 'checkpoint_db_unit1': pilot}
    (home / 'life' / 'covered-recall.json').write_text(json.dumps(config), encoding='utf-8')


def test_topic_eligibility_projects_explicit_coverage_without_writes(tmp_path, monkeypatch):
    _configured(tmp_path, pilot=True)
    monkeypatch.setattr(clock, 'today', lambda: DAY)
    server, handler = _server(tmp_path)
    try:
        def snapshot():
            return _post(server, handler, '/api/exam/topics', {})['eligibility']['database']
        def files():
            return {p.relative_to(tmp_path).as_posix(): p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}
        before = files()
        zero = snapshot()
        assert zero['state'] == 'blocked' and zero['eligible_questions'] == 0
        assert zero['units'] == {'done': 0, 'total': 7, 'scope': 'mapped textbook units'}
        assert zero['lessons'] == {'eligible': 0, 'total': 14} and zero['pool_questions'] == 42
        assert files() == before
        bot = Bot()
        now = dt.datetime.combine(DAY, dt.time(9))
        for i in range(1, 8):
            telegram.reply(tmp_path, bot, f'db {i}', now)
        partial = snapshot()
        assert partial['state'] == 'partial' and partial['eligible_questions'] == 36
        assert partial['paper_questions'] == 12 and partial['checkpoint_locked']
        assert partial['units']['done'] == 7 and partial['lessons']['eligible'] == 12
        assert not (tmp_path / 'reviews').exists() and not (tmp_path / 'logs' / 'mocks.jsonl').exists()
        assert all(e['t'] == 'covered_unit' for e in telegram.read_events(tmp_path))
    finally:
        server.shutdown()
        server.server_close()


def test_topic_eligibility_whole_scope_and_unknown_mapping(tmp_path, monkeypatch):
    monkeypatch.setattr(clock, 'today', lambda: DAY)
    for mapped, expected in [(True, 'whole'), (False, 'unknown')]:
        home = tmp_path / str(mapped)
        _configured(home, units=mapped)
        if mapped:
            bot = Bot()
            for i in range(1, 8):
                telegram.reply(home, bot, f'db {i}', dt.datetime.combine(DAY, dt.time(9)))
        server, handler = _server(home)
        try:
            row = _post(server, handler, '/api/exam/topics', {})['eligibility']['database']
            assert row['state'] == expected
            assert row['eligible_questions'] == (42 if mapped else None)
            if mapped:
                assert row['lessons'] == {'eligible': 14, 'total': 14}
        finally:
            server.shutdown()
            server.server_close()


def test_registration_only_and_missing_lesson_mapping_remain_unknown(tmp_path, monkeypatch):
    monkeypatch.setattr(clock, 'today', lambda: DAY)
    _configured(tmp_path)
    config = tmp_path / 'life' / 'covered-recall.json'
    data = json.loads(config.read_text(encoding='utf-8'))
    data['catalog'] = {'db': {'textbook_units': 7}}
    config.write_text(json.dumps(data), encoding='utf-8')
    server, handler = _server(tmp_path)
    try:
        row = _post(server, handler, '/api/exam/topics', {})['eligibility']['database']
        assert row['state'] == 'unknown' and row['eligible_questions'] is None
        assert row['units']['scope'] == 'verified textbook units' and row['pool_questions'] == 42
    finally:
        server.shutdown()
        server.server_close()


def _projection(home):
    return fullexam.topic_eligibility(home, 'database', DAY, coveredrecall.mock_scope(home, DAY))


def _git(home, *args):
    return subprocess.run(['git', '-C', str(home), *args], check=True, text=True, capture_output=True).stdout.strip()


def _record(unit):
    return json.dumps({'t': 'covered_unit', 'at': DAY.isoformat(), 'course': 'db', 'unit': str(unit)}) + '\n'


def test_coverage_authority_distinguishes_empty_missing_unreadable_and_bad_records(tmp_path):
    _configured(tmp_path)
    path = tmp_path / 'logs' / 'hourly.jsonl'
    assert _projection(tmp_path)['state'] == 'blocked'  # explicit readable empty fixture
    path.unlink()
    row = _projection(tmp_path)
    assert row['state'] == 'unknown' and row['units'] is None and row['eligible_questions'] is None
    path.mkdir()  # path exists but isn't a readable file
    assert _projection(tmp_path)['state'] == 'unknown'
    path.rmdir()
    path.write_bytes(b'\xffbad')
    assert _projection(tmp_path)['state'] == 'unknown'
    path.write_text(_record(1) + 'truncated-json', encoding='utf-8')
    assert _projection(tmp_path)['state'] == 'unknown'
    path.write_text('{"t":"covered_unit","course":"db","unit":"1"}', encoding='utf-8')
    assert _projection(tmp_path)['state'] == 'unknown'
    path.write_text(_record(1), encoding='utf-8')
    row = _projection(tmp_path)
    assert row['state'] == 'partial' and row['units']['done'] == 1 and row['lessons']['eligible'] == 2


def test_git_coverage_requires_readable_pinned_ref_and_consistent_history(tmp_path, monkeypatch):
    _configured(tmp_path)
    path = tmp_path / 'logs' / 'hourly.jsonl'
    path.unlink()
    _git(tmp_path, 'init', '-q')
    ref = 'refs/remotes/origin/telegram-logs'
    row = _projection(tmp_path)
    assert row['state'] == 'unknown' and row['units'] is None and row['eligible_questions'] is None
    path.write_text(_record(1), encoding='utf-8')
    assert _projection(tmp_path)['state'] == 'unknown'  # unconfirmed ref, nonempty local data
    path.unlink()
    _git(tmp_path, 'add', 'life/covered-recall.json')
    commit = ('-c', 'user.name=Local test', '-c', 'user.email=test@example.invalid', 'commit', '-qm')
    _git(tmp_path, *commit, 'fixture without log')
    _git(tmp_path, 'update-ref', ref, 'HEAD')
    assert _projection(tmp_path)['state'] == 'unknown'  # ref resolves, log blob absent
    path.write_text('', encoding='utf-8')
    _git(tmp_path, 'add', 'logs/hourly.jsonl')
    _git(tmp_path, *commit, 'verified empty log')
    _git(tmp_path, 'update-ref', ref, 'HEAD')
    assert _projection(tmp_path)['state'] == 'blocked'
    path.write_text(_record(1), encoding='utf-8')
    _git(tmp_path, 'add', 'logs/hourly.jsonl')
    _git(tmp_path, *commit, 'verified one unit')
    _git(tmp_path, 'update-ref', ref, 'HEAD')
    path.write_text(_record(2), encoding='utf-8')
    row = _projection(tmp_path)
    assert row['state'] == 'unknown' and row['units'] is None  # divergent, never merge streams
    path.write_text(_record(1) + _record(2), encoding='utf-8')
    assert _projection(tmp_path)['units']['done'] == 2  # local exact continuation
    path.unlink()
    assert _projection(tmp_path)['units']['done'] == 1  # readable pinned fetched only
    original = subprocess.run
    def failed_show(cmd, *args, **kwargs):
        if 'show' in cmd:
            raise subprocess.TimeoutExpired(cmd, 5)
        return original(cmd, *args, **kwargs)
    monkeypatch.setattr(subprocess, 'run', failed_show)
    assert _projection(tmp_path)['state'] == 'unknown'  # failing pinned blob read cannot be treated as clean empty


def test_actual_mock_setup_gates_only_fresh_authoritative_zero_and_preserves_run():
    node = shutil.which('node')
    if not node:
        pytest.skip('node not installed')
    script = r"""
const assert=require('node:assert/strict');let now=1000000;Date.now=()=>now;
const esc=x=>String(x??'');const state={tab:'mock'};const DATA={live_version:{data:'a'}};
let requests=[],writes=0,focus=0;const apiPost=async(path,payload)=>{requests.push([path,payload]);return null;};
const render=()=>{};const document={getElementById:()=>({focus:()=>focus++})};
const sessionStorage={setItem:()=>writes++,removeItem:()=>writes++};
""" + mockui.MOCK_JS + r"""
(async()=>{
const m=state.mock;m.topics=['database','database:mini'];m.topic='database';m.eligibilityAt=Date.now();m.eligibilityRevision='a';
m.eligibility={database:{state:'blocked',eligible_questions:0,pool_questions:42,units:{done:0,total:7,scope:'mapped textbook units'},lessons:{eligible:0,total:14}},'database:mini':{state:'unknown'}};
let setup=mockSetup(m,true);assert.match(setup,/0 of 7/);assert.match(setup,/Coverage codes/);assert.match(setup,/Exam Blueprint/);assert.match(setup,/Practice lab/);assert.match(setup,/id="mock-build"[^>]*disabled/);
await mockBuild();assert.equal(requests.length,0);assert.equal(writes,0);
mockPick('database:mini');setup=mockSetup(m,true);assert.doesNotMatch(setup,/id="mock-build"[^>]*disabled/);assert.match(setup,/could not confirm|not confirmed/i);
m.eligibility['database:mini']={state:'partial',eligible_questions:36,paper_questions:5,checkpoint_locked:true};
setup=mockSetup(m,true);assert.match(setup,/Partial paper available/);assert.match(setup,/Up to 5/);assert.match(setup,/36 eligible questions/);
assert.match(setup,/Unit 1 checkpoint reaches 90\/100/);assert.doesNotMatch(setup,/id="mock-build"[^>]*disabled/);
m.eligibility['database:mini']={state:'whole',mini:true,eligible_questions:42};setup=mockSetup(m,true);
assert.match(setup,/Whole-course scope eligible/);assert.match(setup,/Mini quiz only/);assert.doesNotMatch(setup,/id="mock-build"[^>]*disabled/);
mockPick('database');now+=300001;setup=mockSetup(m,true);assert.doesNotMatch(setup,/id="mock-build"[^>]*disabled/);assert.match(setup,/refresh/i);
await mockBuild();assert.equal(requests.length,1);assert.equal(writes,0);
m.sheet={id:'fixed-seed',topic:'database',items:[],total:90,minutes:90};m.picks={1:'A'};m.endAt=9999;m.startedAt=8888;
m.eligibilityAt=Date.now();let before=JSON.stringify([m.sheet,m.picks,m.endAt,m.startedAt]);
// A direct Build call cannot replace a sitting even if availability is now unknown.
mockPick('database:mini');await mockBuild();assert.equal(requests.length,1);assert.equal(JSON.stringify([m.sheet,m.picks,m.endAt,m.startedAt]),before);
assert.equal(writes,0);console.log('PASS');})().catch(e=>{console.error(e);process.exit(1)});
"""
    run = subprocess.run([node], input=script, text=True, encoding="utf-8", capture_output=True)
    assert run.returncode == 0, run.stderr


def test_mock_load_discards_eligibility_across_applied_live_snapshots():
    node = shutil.which('node')
    if not node:
        pytest.skip('node not installed')
    script = r"""
const assert=require('node:assert/strict');let now=1000000;Date.now=()=>now;
const esc=x=>String(x??'');const state={tab:'mock'},DATA={live_version:{data:'a'}};
let requests=0,saver=null,writes=0;const apiPost=()=>{requests++;return new Promise(resolve=>saver=resolve);};
const render=()=>{};const document={getElementById:()=>({focus:()=>{}})};
const sessionStorage={setItem:()=>writes++,removeItem:()=>writes++};
""" + mockui.MOCK_JS + r"""
const payload={topics:['database'],eligibility:{database:{state:'blocked',eligible_questions:0}},history:{}};
const disabled=()=>/id="mock-build"[^>]*disabled/.test(mockSetup(state.mock,true));
(async()=>{
const m=state.mock;let loading=mockLoad();saver(payload);await loading;assert.equal(disabled(),true);
DATA.live_version.data='b';assert.equal(disabled(),false);assert.match(mockSetup(m,true),/Eligibility not confirmed/);
loading=mockLoad(true);DATA.live_version.data='c';saver(payload);await loading;assert.equal(disabled(),false);
loading=mockLoad(true);saver(payload);await loading;assert.equal(disabled(),true);
assert.equal(requests,3);assert.equal(writes,0);assert.equal(m.sheet,null);console.log('PASS');
})().catch(e=>{console.error(e);process.exit(1)});
"""
    run = subprocess.run([node], input=script, text=True, encoding="utf-8", capture_output=True)
    assert run.returncode == 0, run.stderr
