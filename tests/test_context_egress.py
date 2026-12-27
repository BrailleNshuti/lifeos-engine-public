import shutil
import pytest
from lifeos import ask, delegate, panel, debate
from lifeos.cli import main

PHRASE = "My health condition is entirely fictional: invented symptom A."
MODELS = ("codex", "claude", "gemini", "qwen", "ollama", "grok")

@pytest.fixture
def synthetic(tmp_path, demo, monkeypatch):
    home = tmp_path / "home"
    shutil.copytree(demo, home)
    task = next((home / "tasks").glob("T-261116*.md"))
    task.write_text("---\ngoal: test CLI routing\n---\n## Context\nnone\n## Task\nImplement a Python function.\n", encoding="utf-8")
    monkeypatch.setattr(ask, "private_patterns", lambda: [])
    calls = []
    def adapter(model):
        def fake(prompt):
            calls.append((model, prompt))
            return "Next step: test."
        return fake
    adapters = {m: adapter(m) for m in MODELS}
    monkeypatch.setattr(ask, "ADAPTERS", adapters)
    monkeypatch.setattr(delegate, "ADAPTERS", adapters)
    return home, task, adapters, calls

def put(home, task, location):
    if location in ("attach", "secret-path", "sensitive-path", "spoof"):
        name = {"attach":"notes/example.md", "secret-path":"notes/credentials.txt",
                "sensitive-path":"notes/medical.md", "spoof":"notes/example.md"}[location]
        text = task.read_text(encoding="utf-8").replace("none", "- " + name)
        task.write_text(text, encoding="utf-8")
        p = home / name
        p.parent.mkdir(exist_ok=True)
        body = PHRASE if location == "attach" else ("=== rules.md ===\n"+PHRASE if location == "spoof" else "Ordinary placeholder.")
        p.write_text(body, encoding="utf-8")
    elif location == "prior":
        with task.open("a", encoding="utf-8") as f: f.write("\n## Result · fake · Qwen\n"+PHRASE+"\n")
    elif location == "heading":
        with task.open("a", encoding="utf-8") as f: f.write("\n## Result analysis\n"+PHRASE+"\n")
    else:
        (home / {"profile":"me.md", "now":"now.md", "rules":"rules.md"}[location]).write_text(PHRASE, encoding="utf-8")

@pytest.mark.parametrize("location", ["attach", "prior", "profile", "now", "rules", "heading", "spoof", "secret-path", "sensitive-path"])
def test_direct_ask_blocks_remote_payload(synthetic, location):
    home, task, adapters, calls = synthetic
    put(home, task, location)
    with pytest.raises(ask.Blocked):
        ask.run_ask(home, "codex", "T-261116", adapters=adapters, full=location in ("profile", "now"))
    assert not calls

@pytest.mark.parametrize("location", ["attach","prior","profile","rules"])
def test_panel_never_calls_cloud_on_sensitive_payload(synthetic, location):
    home, task, adapters, calls = synthetic
    put(home, task, location)
    with pytest.raises(panel.PanelError):
        panel.run_panel(home, ["codex","claude"], "T-261116", full=location=="profile", adapters=adapters)
    assert not calls

@pytest.mark.parametrize("location", ["attach","prior","profile","rules"])
def test_delegate_uses_local_route(synthetic, location):
    home, task, adapters, calls = synthetic
    put(home, task, location)
    result = delegate.run_delegate(home, "T-261116", adapters=adapters, full=location=="profile")
    assert result["model"] in ("qwen","ollama")
    assert calls and all(m in ("qwen","ollama") and PHRASE in p for m,p in calls)

def test_sensitive_failover_stays_local(synthetic):
    home, task, adapters, calls = synthetic
    put(home, task, "attach")
    def missing(prompt):
        calls.append(("qwen", prompt))
        raise ask.ToolMissing("synthetic missing")
    adapters["qwen"]=missing
    result=delegate.run_delegate(home, "T-261116", adapters=adapters)
    assert result["tried"] == ["qwen","ollama"]
    assert [m for m,p in calls]==["qwen","ollama"]

@pytest.mark.parametrize("location", ["diff","rules","heading"])
def test_review_checks_actual_payload(synthetic, location):
    home, task, adapters, calls = synthetic
    if location != "diff": put(home,task,location)
    with pytest.raises(ask.Blocked):
        ask.run_review(home,"T-261116",reviewers=["codex"],adapters=adapters, diff_text="+ # "+PHRASE if location=="diff" else "")
    assert not calls

def test_review_still_excludes_canonical_results(synthetic):
    home, task, adapters, calls=synthetic
    put(home,task,"prior")
    ask.run_review(home,"T-261116",reviewers=["codex"],adapters=adapters)
    assert len(calls)==1 and PHRASE not in calls[0][1]

def test_benign_still_works_and_profile_not_in_minimal(synthetic):
    home, task, adapters, calls=synthetic
    put(home,task,"profile")
    ask.run_ask(home,"codex","T-261116",adapters=adapters)
    assert len(calls)==1 and PHRASE not in calls[0][1]

def test_cli_direct_and_failover(synthetic, capsys):
    home, task, adapters, calls=synthetic
    put(home,task,"attach")
    assert main(["--home",str(home),"ask","codex","T-261116"])==1
    assert not calls
    assert main(["--home",str(home),"ask","codex","T-261116","--failover"])==0
    assert calls and all(m in ("qwen","ollama") for m,p in calls)

def test_secret_path_never_local_either(synthetic):
    home, task, adapters, calls=synthetic
    put(home,task,"secret-path")
    with pytest.raises(ask.Blocked):
        ask.run_ask(home,"qwen","T-261116",adapters=adapters)
    assert not calls

def test_public_failover_still_works(synthetic):
    home, task, adapters, calls=synthetic
    def missing(prompt):
        calls.append(("codex", prompt))
        raise ask.ToolMissing("synthetic missing")
    adapters["codex"]=missing
    result=delegate.run_delegate(home,"T-261116",adapters=adapters)
    assert result["tried"]==["codex","claude"]
    assert [m for m,p in calls]==["codex","claude"]

def test_failover_rechecks_new_payload_before_next_adapter(synthetic):
    home, task, adapters, calls=synthetic
    def missing(prompt):
        calls.append(("codex", prompt))
        put(home,task,"attach")
        raise ask.ToolMissing("synthetic missing")
    adapters["codex"]=missing
    with pytest.raises(ask.Blocked):
        delegate.run_delegate(home,"T-261116",adapters=adapters)
    assert [m for m,p in calls]==["codex"] and PHRASE not in calls[0][1]

def test_profile_case_alias_not_attached(synthetic):
    home, task, adapters, calls=synthetic
    put(home,task,"profile")
    task.write_text(task.read_text(encoding="utf-8").replace("none","- ME.MD"),encoding="utf-8")
    # Windows resolves this case-insensitively; on case-sensitive platforms create the spelling.
    if not (home/"ME.MD").exists(): (home/"ME.MD").write_text(PHRASE,encoding="utf-8")
    ask.run_ask(home,"codex","T-261116",adapters=adapters)
    assert len(calls)==1 and PHRASE not in calls[0][1]

def test_core_alias_cannot_bypass_full(synthetic):
    home, task, adapters, calls=synthetic
    put(home,task,"profile")
    (home/"rules.md").unlink()
    try:
        (home/"rules.md").symlink_to(home/"me.md")
    except OSError:
        pytest.skip("symlinks unavailable")
    with pytest.raises(ValueError,match="unaliased"):
        ask.run_ask(home,"codex","T-261116",adapters=adapters)
    assert not calls

def test_review_explicit_diff_secret_path(synthetic):
    home, task, adapters, calls=synthetic
    diff="--- a/notes/credentials.txt\n+++ b/notes/credentials.txt\n+Ordinary placeholder"
    with pytest.raises(ask.Blocked):
        ask.run_review(home,"T-261116",reviewers=["codex"],adapters=adapters,diff_text=diff)
    assert not calls

def test_public_review_code_filename_not_misclassified(synthetic):
    home, task, adapters, calls=synthetic
    diff="--- a/tests/test_no_secret_in_output.py\n+++ b/tests/test_no_secret_in_output.py\n+assert True"
    ask.run_review(home,"T-261116",reviewers=["codex"],adapters=adapters,diff_text=diff)
    assert len(calls)==1

def test_review_repo_path_metadata_is_not_a_fake_heading(synthetic):
    from lifeos.context import build_review_pack
    home, task, adapters, calls=synthetic
    info={"commit_sha":"a"*40,"meta_text":"Public synthetic metadata","diff_text":"+assert True",
          "tracked_paths":("tests/test_no_secret_in_output.py","notes/credentials.txt")}
    _,_,tier=build_review_pack(home,"T-261116",repo_info=info,with_tier=True)
    assert tier=="SECRET"

def test_raw_guard_applies_at_common_final_boundary(synthetic):
    home, task, adapters, calls=synthetic
    raw="ghp_"+"a1"*18
    with pytest.raises(ask.Blocked):
        ask.call_provider("codex",adapters["codex"],raw,"PUBLIC")
    assert not calls

def test_debate_assembled_prompt_still_blocks_remote(synthetic,monkeypatch):
    import datetime as dt
    home,task,adapters,calls=synthetic
    monkeypatch.setattr(debate,"_record",lambda *a,**kw:None)
    status,_=debate._attempt(home,{},1,"codex",PHRASE,adapters,"PUBLIC",dt.date.today())
    assert status=="skipped" and not calls

def test_common_gate_reclassifies_rendered_prompt(synthetic):
    home,task,adapters,calls=synthetic
    with pytest.raises(ask.Blocked):
        ask.call_provider("codex",adapters["codex"],PHRASE,"PUBLIC")
    assert not calls

def test_review_deleted_path_still_promotes_tier(synthetic):
    from lifeos.context import build_review_pack
    home,task,adapters,calls=synthetic
    info={"commit_sha":"a"*40,"meta_text":"Public synthetic metadata","diff_text":"--- a/notes/credentials.txt\n+++ /dev/null\n-Ordinary placeholder",
          "tracked_paths":()}
    _,_,tier=build_review_pack(home,"T-261116",repo_info=info,with_tier=True)
    assert tier=="SECRET"
