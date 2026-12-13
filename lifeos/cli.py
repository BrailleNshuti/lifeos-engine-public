"""lifeos: command line for the LifeOS Engine."""
import argparse
import datetime as dt
import json
import re
from pathlib import Path
import subprocess
import sys

from . import __version__
from . import skillproof
from . import commandsdoc, dashdata, egress, nextup, ratewalk, selfcheck, sunday, taskclose, waiting
from . import backup, bakeoff, calibrate, arch, canary, completion, console, debate, decision, demo, digest, earn, experiment, prove, savings, selftest, cockpit, drill, syllabus, exam, focus, forge, brain, telegram, export, governor, history, hooks, learn, lint, mistakes, pulse, numbers, panel, pipeline, redact, release, today, vocab, kaizen, lab, log, mcp, replay, router, runs, seats, schema, showcase, sortcsv, stale, timeline, study, verify
from .delegate import run_delegate
from .notes import post_notes, pre_notes
from .ask import ADAPTERS, MINIMAL, PROVIDERS, AskError, Blocked, ToolMissing, provider_status, run_ask, run_review
from .context import build_pack, explain_pack, render_explanation
from .guard import blocking, scan_paths, scan_staged, staged_files
from .home import CORE_FILES, HomeError, estimate_tokens, find_home
from .labcard import LabRefused
from .store import append_run_record, new_run_id, read_run_records, utc_now_iso
from .tasks import list_tasks, new_task
from .week import build_redteam_pack, draft_weekly_review, render_markdown, week_numbers
from .cmds_misc import cmd_help_me, cmd_verify_quotes, cmd_study, cmd_lab, cmd_doctor, cmd_vocab, cmd_guard, cmd_sort_csv, cmd_radar, cmd_daily, cmd_scorecard  # noqa: F401  (handlers kept out of cli.py to stay under its size budget)



def cmd_task(args):
    home = find_home(args.home)
    if args.action == "new":
        sentence = " ".join(args.sentence)
        if blocking(sentence):
            raise ValueError("The task sentence looks like private data (rule 9). No task file was created.")
        path = new_task(home, sentence, route=args.route, level=args.level, due=args.due or "")
        print(path.relative_to(home))
        print("Next: write the done_when line yourself.")
    elif args.action == "block":
        try:
            path = taskclose.block(home, args.task, args.reason)
        except taskclose.CloseError as err:
            print(f"lifeos: {err}", file=sys.stderr)
            return 2
        print(f"blocked: {path.relative_to(home)}")
    elif args.action == "close":
        try:
            path = taskclose.close(home, args.task, args.proof, result=args.result or "")
        except taskclose.CloseError as err:
            print(f"lifeos: {err}", file=sys.stderr)
            return 2
        print(f"closed: {path.relative_to(home)}")
    else:
        for t in list_tasks(home, args.status):
            print(f"{t['id']:<40} {t['status']:<7} {t['due']:<11} {t['goal']}")
    return 0


def cmd_week(args):
    home = find_home(args.home)
    if getattr(args, "draft", False):
        target = draft_weekly_review(home, args.week)
        print(target.relative_to(home))
        return 0
    if getattr(args, "redteam", False):
        print(build_redteam_pack(home, args.week), end="")
        return 0
    numbers = week_numbers(home, args.week)
    print(json.dumps(numbers, indent=2) if args.json else render_markdown(numbers))
    return 0


def cmd_log(args):
    home = find_home(args.home)
    if args.log_action == "proof":
        line = log.log_proof(home, args.area, args.proof, args.link, date=args.date)
    elif args.log_action == "ledger":
        line = log.log_ledger(home, args.task, args.model, args.minutes, args.note, date=args.date)
    elif args.log_action == "health":
        line = log.log_health(home, args.sleep, args.gym, args.energy, note=args.note, date=args.date)
    elif args.log_action == "hours":
        line = log.log_hours(home, args.area, args.hours, note=args.note, date=args.date)
    else:
        return 2
    print(line)
    return 0


def cmd_runs(args):
    home = find_home(args.home)
    summary = runs.summarize_runs(home, status=args.status, model=args.model, task=args.task, limit=args.limit)
    print(json.dumps(summary, indent=2) if args.json else runs.render_runs(summary))
    return 0


def cmd_verify(args):
    if args.seal:
        try:
            sealed = verify.seal(find_home(args.home))
        except verify.SealError as err:
            print(f"lifeos: {err}", file=sys.stderr)
            return 2
        print(f"{sealed['legacy']} older records sealed. Keep this outside the file too: {sealed['sha256']}")
        return 0
    result = verify.verify_chain(find_home(args.home), anchor=args.anchor)
    print(json.dumps(result, indent=2) if args.json else verify.render(result))
    return 0 if result["ok"] and result["anchor_found"] is not False else 1


def cmd_replay(args):
    try:
        out = replay.replay_run(find_home(args.home), args.run_id)
    except replay.ReplayError as err:
        print(f"lifeos: {err}", file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2) if args.json else replay.render(out))
    return 0 if out["identical"] else (2 if not out["supported"] else 1)


def cmd_canary(args):
    g, o = canary.guard_score(), canary.outbound_check()
    print(json.dumps({"guard": g, "outbound": o}, indent=2) if args.json else canary.render(g, o))
    return 0 if not g["misses"] and not g["benign_flagged"] and o["ok"] else 1


def cmd_panel(args):
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    try:
        out = panel.run_panel(find_home(args.home), models, args.task, args.budget, full=args.full)
    except panel.PanelError as err:
        print(f"lifeos: {err}", file=sys.stderr)
        return 2
    except (ToolMissing, Blocked, AskError) as err:
        print(f"lifeos: {err}", file=sys.stderr)
        return 3
    print(json.dumps({k: out[k] for k in ("pack_sha256", "run_ids", "failed", "report")}, indent=2) if args.json
          else "Panel\n" + out["text"])
    return 0


def cmd_rate(args):
    home = find_home(args.home)
    if getattr(args, "walk", False):
        ratewalk.walk(home)
        return 0
    if not (args.task and args.model and args.score is not None):
        print("lifeos: give TASK MODEL SCORE, or use --walk to rate the answers that are still unrated", file=sys.stderr)
        return 2
    try:
        from .context import task_file
        from .delegate import task_text
        path = task_file(home, args.task)
        raw = path.read_text(encoding="utf-8")
        row = learn.add_rating(home, path.stem, args.model, args.score, task_text(path), note=args.note,
                               kind=learn.explicit_kind(raw))
    except (learn.LearnError, ValueError, FileNotFoundError) as err:
        print(f"lifeos: {err}", file=sys.stderr)
        return 2
    print(f"rated {row['model']} {row['score']}/5 for: {row['kind']}")
    print("router: " + learn.recommend(home, task_text(path))["why"])
    if learn.review_note(raw):
        print("note: " + learn.review_note(raw), file=sys.stderr)
    if row["score"] <= 2 and not row["note"]:
        print("note: a low score with no note teaches the router little; add a note with --note", file=sys.stderr)
    return 0


def cmd_unrate(args):
    removed = learn.remove_last(find_home(args.home), args.task, args.model)
    if removed is None:
        print(f"lifeos: no rating found for {args.task}", file=sys.stderr)
        return 1
    print(f"removed the rating {removed['model']} {removed['score']}/5 of {args.task}")
    return 0


def cmd_learn(args):
    home = find_home(args.home)
    rep = learn.report(home)
    print(json.dumps(rep, indent=2) if args.json else learn.render(rep))
    return 0


def cmd_predict(args):
    try:
        pid = calibrate.predict(find_home(args.home), args.claim, args.p)
    except calibrate.CalibrationError as err:
        print(f"lifeos: {err}", file=sys.stderr)
        return 2
    print(f"{pid} recorded at {args.p} %. Resolve it later: lifeos resolve {pid} yes|no")
    return 0


def cmd_resolve(args):
    try:
        calibrate.resolve(find_home(args.home), args.id, args.outcome == "yes")
    except calibrate.CalibrationError as err:
        print(f"lifeos: {err}", file=sys.stderr)
        return 2
    print(f"{args.id} resolved: {args.outcome}")
    return 0


def cmd_calibration(args):
    rep = calibrate.report(find_home(args.home))
    print(json.dumps(rep, indent=2) if args.json else calibrate.render(rep))
    return 0


def cmd_focus(args):
    home, today = find_home(args.home), dt.date.today()
    if args.json:
        print(json.dumps(focus.ranked(home, today), indent=2, default=str))
    else:
        print(focus.text(home, today))


def cmd_forge(args):
    return (brain if args.action in brain.ACTIONS else forge).run(args, find_home(args.home), dt.date.today())


def cmd_mistakes(args):
    items = mistakes.quiz(find_home(args.home), args.count)
    if args.json:
        print(json.dumps(items, indent=2))
    elif not items:
        print("No open mistakes. Practise with `lifeos study attempt` and they will show up here.")
    else:
        print("Your mistake quiz (answers hidden; check with the study desk):")
        for n, item in enumerate(items, 1):
            print(f"{n}. {item['prompt']}  [{item['id']}]")
    return 0


def cmd_numbers(args):
    commands = len(next(a for a in build_parser()._actions if isinstance(a, argparse._SubParsersAction)).choices)
    data = numbers.build(find_home(args.home), commands=commands)
    page = numbers.render(data)
    if args.html:
        Path(args.html).write_text(numbers.render_html(data), encoding="utf-8")
        print(f"wrote {args.html}")
    elif args.out:
        Path(args.out).write_text(page, encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(json.dumps(data, indent=2) if args.json else page)
    return 0


def cmd_savings(args):
    s = savings.compute(find_home(args.home))
    print(json.dumps(s, indent=2) if args.json else savings.render(s))
    return 0


def cmd_demo(args):
    try:
        steps = demo.run(args.example)
    except (OSError, ValueError, KeyError) as err:
        print(f"lifeos: demo needs the examples/demo-home folder from the repository ({err}).", file=sys.stderr)
        return 2
    print(json.dumps(steps, indent=2) if args.json else demo.render(steps))
    return 0 if all(s["ok"] for s in steps) else 1


def cmd_history_scan(args):
    try:
        out = history.scan(".", args.max_commits)
    except (OSError, subprocess.CalledProcessError):
        print("lifeos: run this inside a git repository.", file=sys.stderr)
        return 2
    for f in out["findings"]:
        print(f"BLOCK {f['commit']} {f['file']}  {f['kind']}  {f['excerpt']}")
    if out["findings"]:
        print(f"\n{len(out['findings'])} finding(s) in {out['commits']} commit(s). A removed secret is still in the history: "
              "rotate it, then clean the history.", file=sys.stderr)
        return 1
    print(f"history ok: {out['commits']} commit(s) checked", file=sys.stderr)
    return 0


def cmd_hook(args):
    try:
        path = hooks.install(".", args.force)
    except hooks.HookError as err:
        print(f"lifeos: {err}", file=sys.stderr)
        return 2
    print(f"installed {path}: the guard now runs before every commit")
    return 0


def cmd_prove(args):
    commands = len(next(a for a in build_parser()._actions if isinstance(a, argparse._SubParsersAction)).choices)
    out = prove.run(find_home(args.home), run_tests=not args.skip_tests, commands=commands)
    page = prove.render(out)
    if args.out:
        Path(args.out).write_text(page, encoding="utf-8")
        print(f"wrote {args.out}: {'PASS' if out['ok'] else 'FAIL'}")
    else:
        print(page)
    return 0 if out["ok"] else 1


def cmd_digest(args):
    d = digest.build(find_home(args.home))
    print(json.dumps(d, indent=2) if args.json else digest.render(d))
    return 0


def cmd_arch(args):
    page = arch.page()
    if args.check:
        path = Path(args.check)
        if path.exists() and path.read_text(encoding="utf-8") == page:
            print(f"{args.check} matches the code")
            return 0
        print(f"{args.check} is missing or stale: run `lifeos arch --write {args.check}`", file=sys.stderr)
        return 1
    if args.write:
        Path(args.write).write_text(page, encoding="utf-8", newline="\n")
        print(f"wrote {args.write}")
    else:
        print(page)
    return 0


def cmd_experiment(args):
    home = find_home(args.home)
    try:
        if args.exp_action == "start":
            e = experiment.start(home, args.change, args.metric, args.days)
            print(f"{e['id']} started: {args.metric} baseline {e['baseline']} ({e['baseline_points']} data points). "
                  f"Finish after {e['days']} days: lifeos experiment end {e['id']}")
        elif args.exp_action == "end":
            out = experiment.end(home, args.id)
            print(f"{out['id']}: {out['verdict'].upper()}. {out['why']}")
        else:
            print(experiment.render(experiment.list_all(home)))
    except experiment.ExperimentError as err:
        print(f"lifeos: {err}", file=sys.stderr)
        return 2
    return 0


def cmd_pipeline(args):
    home = find_home(args.home)
    try:
        rows = pipeline.run(home, args.name, main, execute=args.run)
    except pipeline.PipelineError as err:
        print(f"lifeos: {err}", file=sys.stderr)
        return 2
    print(pipeline.render(rows, args.run))
    return 1 if any(r["status"] == "failed" for r in rows) else 0


def cmd_decide(args):
    home = find_home(args.home)
    try:
        if args.dec_action == "add":
            path = decision.record(home, args.title, args.why, args.revisit, args.predict, args.p)
            print(f"Recorded {path.name}")
        else:
            rows = decision.due(home) if args.dec_action == "due" else decision.list_all(home)
            print(decision.render(rows))
    except decision.DecisionError as err:
        print(f"lifeos: {err}", file=sys.stderr)
        return 2
    return 0


def cmd_backup(args):
    try:
        if args.check:
            res = backup.check(args.check)
            print(f"backup ok: {res['files']} file(s) match the manifest." if res["ok"]
                  else "backup BAD:\n" + "\n".join(res["errors"]))
            return 0 if res["ok"] else 1
        if getattr(args, "restore", None):
            aside = backup.restore(find_home(args.home), args.restore)
            print("Restored the logs from the backup." + (f" The logs it replaced are kept in {aside.name}." if aside else ""))
            return 0
        if not args.out:
            print("lifeos: give --out DIR, --check DIR or --restore DIR", file=sys.stderr)
            return 2
        folder = backup.make(find_home(args.home), args.out)
        print(f"Backed up to {folder}. Check it any time: lifeos backup --check {folder}")
    except backup.BackupError as err:
        print(f"lifeos: {err}", file=sys.stderr)
        return 2
    return 0


def cmd_redact(args):
    code = 0
    for name in args.files:
        try:
            dest, n = redact.copy(name, args.out)
            print(f"{dest}: {n} line(s) redacted")
        except redact.RedactError as err:
            print(f"lifeos: {err}", file=sys.stderr)
            code = 2
    return code


def cmd_release(args):
    try:
        p = release.plan(args.repo)
    except OSError as err:
        print(f"lifeos: cannot read the repository: {err}", file=sys.stderr)
        return 2
    print(release.render(p))
    return 1 if p["problems"] else 0


def cmd_earn(args):
    home = find_home(args.home)
    print(earn.render(earn.review(home, days=args.days)))
    print()
    print(earn.render_latency(earn.latency(home, days=args.days), args.days, why=earn.failure_kinds(home, days=args.days), limits=earn.limit_days(home, days=args.days)))
    return 0


def cmd_today(args):
    print(today.render(today.build(find_home(args.home))))
    return 0


def cmd_lint(args):
    found = lint.check(find_home(args.home))
    print(lint.render(found))
    return 1 if found else 0


def cmd_stale(args):
    print(stale.render(stale.find(find_home(args.home), days=args.days)))
    return 0


def cmd_completion(args):
    print(completion.script(args.shell, build_parser()))
    return 0


def cmd_schema(args):
    page = schema.page()
    if args.check:
        path = Path(args.check)
        if path.exists() and path.read_text(encoding="utf-8") == page:
            print(f"{args.check} matches the code")
            return 0
        print(f"{args.check} is missing or stale: run `lifeos schema --write {args.check}`", file=sys.stderr)
        return 1
    if args.write:
        Path(args.write).write_text(page, encoding="utf-8", newline="\n")
        print(f"wrote {args.write}")
    else:
        print(page)
    return 0


def cmd_timeline(args):
    print(timeline.render(timeline.weeks(find_home(args.home), count=args.weeks)))
    return 0


def cmd_export(args):
    try:
        path = export.write(find_home(args.home), args.out)
    except export.ExportError as err:
        print(f"lifeos: {err}", file=sys.stderr)
        return 2
    print(f"Wrote {path}")
    return 0


def cmd_selftest(args):
    rows = selftest.run(main, args.example)
    print(selftest.render(rows))
    return 0 if all(r["ok"] for r in rows) else 1


def cmd_kaizen(args):
    home = find_home(args.home)
    if getattr(args, "draft", False):
        target = kaizen.draft_system_health(home, month=args.month)
        print(target.relative_to(home))
        return 0
    report = kaizen.system_health(home, month=args.month)
    print(json.dumps(report, indent=2) if args.json else kaizen.render_system_health(report), end="" if not args.json else "\n")
    return 0


def cmd_route(args):
    home = find_home(args.home)
    decision = router.evaluate_route(home, " ".join(args.target), tier=args.tier, full=args.full)
    print(json.dumps(decision, indent=2) if args.json else router.render_route(decision))
    if not args.json:  # advice from your own ratings, never a silent switch
        print("learned: " + learn.recommend(home, " ".join(args.target))["why"])
    return 1 if decision["blocked"] else 0


def cmd_cockpit(args):
    home = find_home(args.home)
    if getattr(args, "serve", False):
        try:
            hosts = [cockpit.clean_allow_host(h) for h in (args.allow_host or ())]
        except ValueError as err:
            print(f"lifeos: {err}", file=sys.stderr)
            return 2
        print(f"LifeOS Cockpit serving on http://127.0.0.1:{args.port}/#learning", file=sys.stderr)
        owner = getattr(args, "owner", "") or ""
        if hosts and not owner:
            print("lifeos: --allow-host needs --owner YOUR@LOGIN, otherwise every device on your tailnet gets in", file=sys.stderr)
            return 2
        cockpit.serve_cockpit(home, port=args.port, allow_hosts=hosts, owner=owner)
        return 0
    target = cockpit.export_cockpit(home, out_path=args.export)
    try:
        print(target.relative_to(home))
    except ValueError:
        print(target)
    return 0


def cmd_exam(args):
    home = find_home(args.home)
    if getattr(args, "score_skill", None) is not None:
        res = exam.record_exam_score(home, args.score_skill, args.score_pct, proof_link=args.link or "reviews/exam.md")
        print(json.dumps(res))
        return 0
    if getattr(args, "draft", False):
        target = exam.write_exam_draft(home, month=args.month, module=args.module, overwrite=args.overwrite)
        print(target.relative_to(home))
        return 0
    print(exam.generate_monthly_exam(home, month=args.month, module=args.module))
    return 0


def cmd_bakeoff(args):
    home = find_home(args.home)
    if getattr(args, "draft", False):
        target = bakeoff.write_bakeoff(
            home, quarter=args.quarter, task_type=args.task_type,
            model_a=args.model_a, model_b=args.model_b, scores_json=args.scores, overwrite=args.overwrite,
        )
        print(target.relative_to(home))
        return 0
    scores = json.loads(args.scores) if args.scores else None
    print(bakeoff.render_bakeoff_card(args.quarter or "2026-Q4", args.task_type, model_a=args.model_a, model_b=args.model_b, scores=scores))
    return 0


def cmd_showcase(args):
    home = find_home(args.home)
    if getattr(args, "draft", False):
        target = showcase.write_weekly_post(home, week=args.week, overwrite=args.overwrite)
        print(target.relative_to(home))
        return 0
    print(showcase.generate_weekly_post(home, week=args.week))
    return 0


def cmd_context(args):
    home = find_home(args.home)
    if getattr(args, "explain", False):
        print(render_explanation(explain_pack(home, args.task, args.budget)))
        return 0
    pack, tokens = build_pack(home, args.task, args.budget)
    print(pack)
    print(f"[context pack: about {tokens} tokens, budget {args.budget}]", file=sys.stderr)
    return 0


def cmd_ask(args):
    home = find_home(args.home)
    try:
        estimate = build_pack(home, args.task, args.budget, task_first=True, names=None if args.full else MINIMAL)[1]
        gate = governor.check(home, args.model, estimate)
    except (ValueError, FileNotFoundError, OSError):
        gate = None  # the real run below reports a bad task or budget with its own message
    for note in pre_notes(home, args.model, args.task):  # hints, never blocks
        print("note: " + note, file=sys.stderr)
    if gate is not None:
        print(governor.render(gate), file=sys.stderr)
        if not gate["allowed"] and not args.dry_run and not getattr(args, "force", False):
            print("lifeos: nothing was sent. Use --force to send anyway, or wait for the reset.", file=sys.stderr)
            return 4
    if getattr(args, "failover", False):
        return cmd_delegate(argparse.Namespace(home=args.home, task=args.task, model=args.model, budget=args.budget, full=args.full,
                                               dry_run=args.dry_run, learned=False))
    try:
        result = run_ask(
            home, args.model, args.task, args.budget, args.dry_run,
            full=args.full, run_id=getattr(args, "run_id", None),
        )
    except Blocked as error:
        print(f"lifeos: BLOCKED. {error}", file=sys.stderr)
        return 1
    except ToolMissing as error:
        print(f"lifeos: {error}", file=sys.stderr)
        return 2
    except AskError as error:
        print(f"lifeos: {error}", file=sys.stderr)
        if error.answer:  # the model answered but saving failed: show it so it is not lost
            print(error.answer)
        return 3
    if args.dry_run:
        print(result[0])
        print(f"[dry run: about {result[1]} tokens, nothing sent]", file=sys.stderr)
    else:
        print(f"{args.model} answered; result appended to {result.relative_to(home)}")
        line = egress.share_line(home, args.model)
        if line:
            print(line)
        for line in post_notes(result):
            print(line)
    return 0


def cmd_delegate(args):
    home = find_home(args.home)
    try:
        out = run_delegate(home, args.task, args.model, args.budget, args.full, dry_run=args.dry_run,
                           learned=args.learned)
    except Blocked as error:
        print(f"lifeos: BLOCKED. {error}", file=sys.stderr)
        return 1
    except ToolMissing as error:
        print(f"lifeos: {error}", file=sys.stderr)
        return 2
    except AskError as error:
        print(f"lifeos: {error}", file=sys.stderr)
        return 3
    chain = " -> ".join(out.get("chain") or [])
    print(f"{out['model']}: {out['reason']}" + (f" · chain {chain}" if chain else "")
          + (" [dry run, nothing sent]" if args.dry_run else ""))
    for note in out.get("notes") or []:
        print(f"NOTE {note}")
    if out["text"]:
        print(f"\n{out['text']}\n\n[result appended to {out['path'].relative_to(home)}]")
    if out["flags"]:  # also when the answer is empty, the case CHECK exists for (a dry run has no flags)
        print("CHECK (free, no model): " + "; ".join(out["flags"]))
    return 0


def cmd_seats(args):
    home = find_home(args.home)
    rows = seats.table(read_run_records(home), dt.datetime.now(dt.timezone.utc))
    print(json.dumps(rows, indent=2) if args.json else seats.render_table(rows))
    return 0


def cmd_review(args):
    home = find_home(args.home)
    revs = [r.strip() for r in args.reviewers.split(",") if r.strip()]
    try:
        out = run_review(
            home, args.task, reviewers=revs, budget=args.budget, dry_run=args.dry_run,
            repo=getattr(args, "repo", None), commit=getattr(args, "commit", "HEAD"),
            run_id=getattr(args, "run_id", None),
        )
    except Blocked as error:
        print(f"lifeos: BLOCKED. {error}", file=sys.stderr)
        return 1
    except ToolMissing as error:
        print(f"lifeos: {error}", file=sys.stderr)
        return 2
    except AskError as error:
        print(f"lifeos: {error}", file=sys.stderr)
        return 3
    if args.dry_run:
        print(out["pack"])
        print(f"[dry run: blind review pack ({out['sha256']}) for {', '.join(out['reviewers'])}, ~{out['tokens']} tokens]",
              file=sys.stderr)
        return 0
    commit_note = f", commit {out['commit_sha'][:12]}" if out.get("commit_sha") else ""
    print(f"blind review ({out['group_run_id']}, pack {out['sha256'][:12]}{commit_note}) -> {out['path'].relative_to(home)}")
    failed = ", ".join(f"{r['model']} {r['summary']}" for r in out.get("failures", []))
    print(f"review summary: {len(revs)} asked, {len(out['results'])} answered" + (f", {failed}" if failed else ""))
    for r in out["results"]:
        warn = f" [CHECK: {'; '.join(r['flags'])}]" if r["flags"] else ""
        print(f"  {r['label']} ({r['run_id']}){warn}")
    return 4 if out.get("status") == "partial" else 0


def cmd_mcp(args):
    home = find_home(args.home)
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    mcp.serve(home, sys.stdin, sys.stdout)
    return 0


def cmd_commands(args):
    page = commandsdoc.render(build_parser())
    if args.out:
        Path(args.out).write_text(page, encoding="utf-8", newline="")
        print(f"wrote {args.out}")
    else:
        print(page, end="")
    return 0


def cmd_next(args):
    print(nextup.render(nextup.choose(find_home(args.home))))
    return 0


def cmd_waiting(args):
    home = find_home(args.home)
    try:
        if args.waiting_action == "add":
            entry = waiting.add(home, " ".join(args.item), who=args.who, when=args.when)
            print(f"added: {entry['item']} ({entry['who']}, {entry['when']})")
        elif args.waiting_action == "done":
            print(f"removed: {waiting.remove(home, args.number)['item']}")
        else:
            print(waiting.render(waiting.read(home)))
    except waiting.WaitingError as err:
        print(f"lifeos: {err}", file=sys.stderr)
        return 2
    return 0


def cmd_selfcheck(args):
    problems = selfcheck.run(find_home(args.home))
    print(selfcheck.render(problems))
    return selfcheck.exit_code(problems)


def cmd_egress(args):
    home = find_home(args.home)
    print(egress.render(egress.report(home, days=args.days, task=args.task), args.days, task=args.task))
    for warning in egress.over_share(home):
        print(warning)
    return 0


def cmd_sunday(args):
    home = find_home(args.home)
    print(sunday.build(home))
    if getattr(args, "save", False):
        try:
            print(f"saved: {sunday.save(home).relative_to(home)}")
        except sunday.SaveRefused as err:
            print(f"lifeos: {err}", file=sys.stderr)
            return 2
    return 0


def cmd_dash_export(args):
    commands = len(next(a for a in build_parser()._actions if isinstance(a, argparse._SubParsersAction)).choices)
    for path in dashdata.export(find_home(args.home), args.out, commands=commands):
        print(f"wrote {path}")
    print("These files hold task goals and rating notes: private. Load them only into a page only you can open.")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(prog="lifeos", description="LifeOS Engine: tasks, weekly numbers, context packs, privacy guard.")
    parser.add_argument("--home", help="LifeOS data repo (default: LIFEOS_HOME or the current folder)")
    parser.add_argument("--version", action="version", version=f"lifeos {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    task = sub.add_parser("task", help="create or list task files")
    task_sub = task.add_subparsers(dest="action", required=True)
    new = task_sub.add_parser("new", help="create a task file from one sentence")
    new.add_argument("sentence", nargs="+")
    new.add_argument("--route", default="Claude Code -> Codex review")
    new.add_argument("--level", default="L2", choices=["L0", "L1", "L2", "L3"])
    new.add_argument("--due")
    cl = task_sub.add_parser("close", help="mark a task done with its proof (a link, a file, a test or a PR number)")
    cl.add_argument("task", help="task id or prefix")
    cl.add_argument("--proof", required=True)
    cl.add_argument("--result", help="optional result text, written above the proof")
    bl = task_sub.add_parser("block", help="pause a task on purpose, with the reason")
    bl.add_argument("task", help="task id or prefix")
    bl.add_argument("--reason", required=True)
    lst = task_sub.add_parser("list", help="list task files")
    lst.add_argument("--status", choices=["inbox", "doing", "done"])
    task.set_defaults(func=cmd_task)

    week = sub.add_parser("week", help="numbers for the weekly review, from the logs")
    week.add_argument("--week", help="ISO week such as 2026-W47 (default: this week)")
    week.add_argument("--json", action="store_true")
    week.add_argument("--draft", action="store_true", help="write reviews/<week>.md pre-filled with log numbers (never overwrites)")
    week.add_argument("--redteam", action="store_true", help="print a facts-only Red-Team pack for item 6 of the weekly review")
    week.set_defaults(func=cmd_week)

    ctx = sub.add_parser("context", help="print a context pack for another model, within a token budget")
    ctx.add_argument("task", nargs="?", help="task id or prefix, for example T-261116")
    ctx.add_argument("--budget", type=int, default=6000)
    ctx.add_argument("--explain", action="store_true", help="show why each file was included, trimmed or excluded, plus sha256")
    ctx.set_defaults(func=cmd_context)

    ask = sub.add_parser("ask", help="send a task's context pack to another model and write the answer back")
    ask.add_argument("model", choices=sorted(ADAPTERS))
    ask.add_argument("task", help="task id or prefix, for example T-261116")
    ask.add_argument("--budget", type=int, default=6000)
    ask.add_argument("--full", action="store_true", help="also send now.md and me.md (default: task and rules only)")
    ask.add_argument("--run-id", help="explicit run_id for idempotent retry")
    ask.add_argument("--dry-run", action="store_true", help="show the pack and token cost; send nothing")
    ask.add_argument("--force", action="store_true", help="send even if the budget governor holds the call")
    ask.add_argument("--failover", action="store_true", help="if this seat fails, let the next seat in its chain answer (like delegate; private tasks stay local)")
    ask.set_defaults(func=cmd_ask)

    dele = sub.add_parser("delegate", help="let LifeOS pick the best-fitting model for a task, run it, and print the answer")
    dele.add_argument("task", help="task id or prefix, for example T-261116")
    dele.add_argument("--model", choices=sorted(ADAPTERS), help="override the pick")
    dele.add_argument("--budget", type=int, default=6000)
    dele.add_argument("--full", action="store_true", help="also send now.md and me.md")
    dele.add_argument("--dry-run", action="store_true", help="show which model would take it; send nothing")
    dele.add_argument("--learned", action="store_true",
                      help="use your ratings: pick the model that clearly scores best for this kind of work")
    dele.set_defaults(func=cmd_delegate)

    rate_p = sub.add_parser("rate", help="rate a model's work on a task from 1 to 5 (feeds `learn` and `delegate --learned`)")
    rate_p.add_argument("task", nargs="?")
    rate_p.add_argument("model", nargs="?")
    rate_p.add_argument("score", type=int, nargs="?")
    rate_p.add_argument("--walk", action="store_true", help="rate every answer `today` lists as unrated, at the prompt")
    rate_p.add_argument("--note", default="")
    rate_p.set_defaults(func=cmd_rate)

    unrate_p = sub.add_parser("unrate", help="remove the last rating of a task (a mistake), optionally of one model")
    unrate_p.add_argument("task")
    unrate_p.add_argument("model", nargs="?")
    unrate_p.set_defaults(func=cmd_unrate)

    his_p = sub.add_parser("history-scan", help="scan every commit on every branch for class C data (masked output)")
    his_p.add_argument("--max-commits", type=int)
    his_p.set_defaults(func=cmd_history_scan)
    hook_p = sub.add_parser("hook", help="install the pre-commit hook that runs the guard")
    hook_sub = hook_p.add_subparsers(dest="hook_action", required=True)
    hook_ins = hook_sub.add_parser("install")
    hook_ins.add_argument("--force", action="store_true")
    hook_p.set_defaults(func=cmd_hook)

    prv_p = sub.add_parser("prove", help="run tests, guard score, outbound stop and ledger chain; write one proof file")
    prv_p.add_argument("--out")
    prv_p.add_argument("--skip-tests", action="store_true")
    prv_p.set_defaults(func=cmd_prove)
    cv_p = sub.add_parser("proof", help="show measured skill evidence")
    cv_p.add_argument("action", choices=("cv",))
    cv_p.set_defaults(func=lambda args: print("\n".join(skillproof.lines(find_home(args.home)))) or 0)
    dig_p = sub.add_parser("digest", help="Sunday review in numbers: did every part earn its place this week?")
    dig_p.add_argument("--json", action="store_true")
    dig_p.set_defaults(func=cmd_digest)

    sav_p = sub.add_parser("savings", help="tokens the context packs saved, from your own ledger")
    sav_p.add_argument("--json", action="store_true")
    sav_p.set_defaults(func=cmd_savings)
    demo_p = sub.add_parser("demo", help="60-second tour on made-up data: guard, blind panel, tamper-evident ledger, replay")
    demo_p.add_argument("--example", help="path to examples/demo-home (default: the one in the repository)")
    demo_p.add_argument("--json", action="store_true")
    demo_p.set_defaults(func=cmd_demo)

    exp_p = sub.add_parser("experiment", help="one tested rule change at a time; kept only if the numbers improve (rule 11)")
    exp_sub = exp_p.add_subparsers(dest="exp_action", required=True)
    exp_start = exp_sub.add_parser("start")
    exp_start.add_argument("change")
    exp_start.add_argument("--metric", required=True, choices=sorted(experiment.METRICS))
    exp_start.add_argument("--days", type=int, default=28)
    exp_end = exp_sub.add_parser("end")
    exp_end.add_argument("id")
    exp_sub.add_parser("list")
    exp_p.set_defaults(func=cmd_experiment)
    arch_p = sub.add_parser("arch", help="draw the module graph from the real imports (Mermaid); --check fails when docs are stale")
    arch_p.add_argument("--write", metavar="FILE")
    arch_p.add_argument("--check", metavar="FILE")
    arch_p.set_defaults(func=cmd_arch)
    pl_p = sub.add_parser("pipeline", help="run a saved flow of lifeos commands with gates (dry run unless --run)")
    pl_p.add_argument("name")
    pl_p.add_argument("--run", action="store_true")
    pl_p.set_defaults(func=cmd_pipeline)
    debate.register(sub, find_home)
    dc_p = sub.add_parser("decide", help="short decision records with a revisit date and an optional calibrated prediction")
    dc_sub = dc_p.add_subparsers(dest="dec_action", required=True)
    dc_add = dc_sub.add_parser("add")
    dc_add.add_argument("title")
    dc_add.add_argument("--why", required=True)
    dc_add.add_argument("--revisit", default="")
    dc_add.add_argument("--predict", default="")
    dc_add.add_argument("--p", type=int, default=70)
    dc_sub.add_parser("list")
    dc_sub.add_parser("due")
    dc_p.set_defaults(func=cmd_decide)
    bk_p = sub.add_parser("backup", help="copy logs/ with a hash manifest; --check verifies a backup; --restore puts one back")
    bk_p.add_argument("--out")
    bk_p.add_argument("--check")
    bk_p.add_argument("--restore", help="put a checked backup's logs back; the logs it replaces are moved aside, never deleted")
    bk_p.set_defaults(func=cmd_backup)
    rd_p = sub.add_parser("redact", help="write copies of files with guard-flagged lines replaced, for sharing")
    rd_p.add_argument("files", nargs="+")
    rd_p.add_argument("--out", required=True)
    rd_p.set_defaults(func=cmd_redact)
    rl_p = sub.add_parser("release", help="read-only release plan from CHANGELOG [Unreleased]; never tags")
    rl_p.add_argument("--repo", default=".")
    rl_p.set_defaults(func=cmd_release)
    ea_p = sub.add_parser("earn", help="rule 10: did each part of the system earn its place? uses per log in the last N days")
    ea_p.add_argument("--days", type=int, default=30)
    ea_p.set_defaults(func=cmd_earn)
    td_p = sub.add_parser("today", help="one screen for the day: next task, due decisions and words, open predictions, experiment")
    td_p.set_defaults(func=cmd_today)
    li_p = sub.add_parser("lint", help="check task files: front matter, done_when, level, status, due, proof on done tasks")
    li_p.set_defaults(func=cmd_lint)
    sl_p = sub.add_parser("stale", help="open tasks, unresolved predictions and due decisions older than N days")
    sl_p.add_argument("--days", type=int, default=14)
    sl_p.set_defaults(func=cmd_stale)
    cp_p = sub.add_parser("completion", help="print a tab-completion script for PowerShell or bash, generated from the real commands")
    cp_p.add_argument("shell", choices=["powershell", "bash"])
    cp_p.set_defaults(func=cmd_completion)
    sc_p = sub.add_parser("schema", help="the format of every log and file the engine writes, generated from the code")
    sc_p.add_argument("--write")
    sc_p.add_argument("--check")
    sc_p.set_defaults(func=cmd_schema)
    tl_p = sub.add_parser("timeline", help="proofs and minutes saved per week, oldest first, with a bar")
    tl_p.add_argument("--weeks", type=int, default=8)
    tl_p.set_defaults(func=cmd_timeline)
    ex_p = sub.add_parser("export", help="one redacted evidence page for a CV or portfolio: proofs, numbers, ledger head, rhythm")
    ex_p.add_argument("--out", required=True)
    ex_p.set_defaults(func=cmd_export)
    st_p = sub.add_parser("selftest", help="run the commands on a throwaway copy of the demo home; PASS or FAIL for each")
    st_p.add_argument("--example", help="path to examples/demo-home (default: the one in the repository)")
    st_p.set_defaults(func=cmd_selftest)

    num_p = sub.add_parser("numbers", help="one page of checkable facts: code, tests, guard score, ledger (counts only)")
    num_p.add_argument("--out", help="write the page to this file")
    num_p.add_argument("--html", help="write a self-contained HTML page (no script, no links) to this file")
    num_p.add_argument("--json", action="store_true")
    num_p.set_defaults(func=cmd_numbers)

    vq_p = sub.add_parser("verify-quotes", help="check that the quoted lines of the latest answer in a task are really in its context (no model call)")
    vq_p.add_argument("task", help="task id or prefix")
    vq_p.set_defaults(func=cmd_verify_quotes)

    cmd_p = sub.add_parser("commands", help="the list of commands as a page generated from the parser (docs/COMMANDS.md)")
    cmd_p.add_argument("--out", help="write the page to this file")
    cmd_p.set_defaults(func=cmd_commands)

    hm_p = sub.add_parser("help-me", help="print the daily loop: make a task, ask, check, rate, review the week")
    hm_p.set_defaults(func=cmd_help_me)

    nx_p = sub.add_parser("next", help="the one thing to do now, with the exact command (damaged files, overdue task, unrated answer, waiting item, next task)")
    nx_p.set_defaults(func=cmd_next)
    wt_p = sub.add_parser("waiting", help="the waiting list: add an item, list them, mark one done (waiting.json, no hand editing)")
    wt_sub = wt_p.add_subparsers(dest="waiting_action", required=True)
    wt_add = wt_sub.add_parser("add", help="add one thing that is waiting")
    wt_add.add_argument("item", nargs="+")
    wt_add.add_argument("--who", default="you")
    wt_add.add_argument("--when", default="anytime", help="a date such as 2026-12-01, or words such as anytime")
    wt_sub.add_parser("list", help="show the list")
    wt_done = wt_sub.add_parser("done", help="remove an entry by its number in `waiting list`")
    wt_done.add_argument("number", type=int)
    wt_p.set_defaults(func=cmd_waiting)
    sc_p = sub.add_parser("selfcheck", help="check your own files: ledger, tasks, ratings, waiting, predictions, experiments, vocabulary, decisions (read only)")
    sc_p.set_defaults(func=cmd_selfcheck)
    eg_p = sub.add_parser("egress", help="what left this laptop: calls, tokens and failures per cloud seat (counts only, never text)")
    eg_p.add_argument("--days", type=int, default=30)
    eg_p.add_argument("--task", help="only what left for this task (id or prefix)")
    eg_p.set_defaults(func=cmd_egress)
    sun_p = sub.add_parser("sunday", help="the numbers for the weekly review on one page: earn, seat speed, ratings, stale items, open mistakes")
    sun_p.add_argument("--save", action="store_true", help="also keep the page as reports/week-YYYY-Www.md")
    sun_p.set_defaults(func=cmd_sunday)

    dx_p = sub.add_parser("dash-export", help="write the data files for a dashboard (numbers, runs, ratings, tasks, waiting list) to a folder")
    dx_p.add_argument("--out", required=True, help="folder to write the five JSON files to (they are private)")
    dx_p.set_defaults(func=cmd_dash_export)

    foc_p = sub.add_parser("focus", help="which course to practise next: ranks topics by exam date, weak spots and days since last practice")
    foc_p.add_argument("--json", action="store_true")
    foc_p.set_defaults(func=cmd_focus)
    frg_p = sub.add_parser("forge", help="the system writes its own questions: brief, notes, map, coverage, blind, compare, file; and with no model: gen, mock, miss, forecast, facts, skills, style, sql, write, exam, rules")
    frg_p.add_argument("action", choices=("brief", "notes", "map", "coverage", "blind", "compare", "file", "gen", "mock", "miss", "forecast", "facts", "skills", "style", "sql", "write", "exam", "rules"))
    frg_p.add_argument("arg", nargs="?", help="brief: topic (default: the one that needs it most); notes/file: the file")
    frg_p.add_argument("answers", nargs="?", help="compare: the second reader's answers, one `1 B` per line")
    frg_p.add_argument("--topic", help="notes/map: topic name (default: the file name)")
    frg_p.add_argument("--notes", help="file: your notes; an answer the notes do not contain is rejected")
    frg_p.add_argument("--seed", type=int, default=1)
    frg_p.add_argument("--count", type=int, default=20)
    frg_p.set_defaults(func=cmd_forge)
    mis_p = sub.add_parser("mistakes", help="quiz yourself on the verified questions you missed most")
    mis_p.add_argument("--count", type=int, default=5)
    mis_p.add_argument("--json", action="store_true")
    mis_p.set_defaults(func=cmd_mistakes)
    pul_p = sub.add_parser("pulse", help="the question of the hour (07:00-22:00), a phone-calendar file, and one-line answers")
    pul_p.add_argument("--ics", metavar="FILE", help="write a daily repeating calendar file with one reminder per hour")
    pul_p.add_argument("--answer", metavar="TEXT", help="log a short answer to logs/pulse.md")
    pul_p.add_argument("--at", metavar="ISO", help=argparse.SUPPRESS)
    pul_p.set_defaults(func=pulse.cmd_pulse)
    dri_p = sub.add_parser("drill", help="make a quiz, test, midterm or exam on demand (Python or SQL); grade it in the Cockpit")
    dri_p.add_argument("kind", choices=sorted(drill.KINDS))
    dri_p.add_argument("--subject", choices=drill.SUBJECTS, default="mixed")
    dri_p.add_argument("--seed", type=int, help="same seed, same questions")
    dri_p.add_argument("--json", action="store_true")
    dri_p.set_defaults(func=drill.cmd_drill)
    syl_p = sub.add_parser("syllabus", help="copy the table of contents of the GitHub repos listed in logs/skills.md, then read them in the Cockpit")
    syl_p.add_argument("action", choices=["sync", "show"])
    syl_p.add_argument("skill", nargs="?", help="show: only this skill")
    syl_p.set_defaults(func=syllabus.cmd_syllabus)
    tg_p = sub.add_parser("telegram", help="hourly: read your replies, grade them, send the next question, plans and the evening summary")
    tg_p.add_argument("action", choices=["tick", "reply"], help="reply: handle the message in TELEGRAM_TEXT now (live mode)")
    tg_p.add_argument("--tz", default="Europe/Berlin", help="your time zone (default Europe/Berlin)")
    tg_p.add_argument("--at", metavar="ISO", help=argparse.SUPPRESS)
    tg_p.set_defaults(func=telegram.cmd_telegram)
    voc_p = sub.add_parser("vocab", help="your own German words: add, quiz, answer (local only, no model)")
    voc_sub = voc_p.add_subparsers(dest="vocab_action", required=True)
    voc_add = voc_sub.add_parser("add")
    voc_add.add_argument("word")
    voc_add.add_argument("meaning")
    voc_add.add_argument("--example", default="")
    voc_quiz = voc_sub.add_parser("quiz")
    voc_quiz.add_argument("--count", type=int, default=10)
    voc_quiz.add_argument("--reveal", action="store_true")
    voc_ans = voc_sub.add_parser("answer")
    voc_ans.add_argument("word")
    voc_ans.add_argument("result", choices=["good", "again"])
    voc_p.set_defaults(func=cmd_vocab)

    pre_p = sub.add_parser("predict", help="write down what you expect and how sure you are (1-99 %%), before you know")
    pre_p.add_argument("claim")
    pre_p.add_argument("--p", type=int, required=True, help="probability in percent, 1 to 99")
    pre_p.set_defaults(func=cmd_predict)
    res_p = sub.add_parser("resolve", help="record what happened to a prediction")
    res_p.add_argument("id")
    res_p.add_argument("outcome", choices=["yes", "no"])
    res_p.set_defaults(func=cmd_resolve)
    cal_p = sub.add_parser("calibration", help="Brier score and confidence bands from your resolved predictions")
    cal_p.add_argument("--json", action="store_true")
    cal_p.set_defaults(func=cmd_calibration)

    learn_p = sub.add_parser("learn", help="show your ratings per kind of work and which model scores best")
    learn_p.add_argument("--json", action="store_true")
    learn_p.set_defaults(func=cmd_learn)

    rev = sub.add_parser("review", help="run an independent blind review (rule 7) across multiple models")
    rev.add_argument("task", help="task id or prefix, for example T-261116")
    rev.add_argument("--reviewers", default="codex,claude", help="comma-separated reviewer models (default: codex,claude)")
    rev.add_argument("--repo", help="git repository path to inspect and mount in an isolated read-only worktree")
    rev.add_argument("--commit", default="HEAD", help="git commit or ref to review when --repo is set (default: HEAD)")
    rev.add_argument("--run-id", help="explicit parent run_id for idempotent retry")
    rev.add_argument("--budget", type=int, default=6000)
    rev.add_argument("--dry-run", action="store_true", help="show the blind review pack and hash; send nothing")
    rev.set_defaults(func=cmd_review)

    rad = sub.add_parser("radar", help="four dated radars (masters, jobs, projects, ideas) with stale-item check; `radar add KIND ITEM DETAIL LINK` logs a row")
    rad.add_argument("words", nargs="*", help="a radar name to show, or: add KIND ITEM DETAIL LINK")
    rad.add_argument("--all", action="store_true", help="list every item, not only the stale ones")
    rad.set_defaults(func=cmd_radar)

    dly = sub.add_parser("daily", help="today's study pack as a PDF: one page each for class, career and german, taken from learning/lessons/")
    dly.set_defaults(func=cmd_daily)

    scc = sub.add_parser("scorecard", help="six yes/no proofs for one day (pack, questions, lesson test, study hours, gym, sleep) from the plain logs")
    scc.add_argument("--date", default=None, help="YYYY-MM-DD, default today")
    scc.set_defaults(func=cmd_scorecard)

    srt = sub.add_parser("sort-csv", help="add a spending category to a bank CSV, fully local (Ollama), never in a repo")
    srt.add_argument("file")
    srt.add_argument("--out", help="default: <file>.sorted.csv beside the input")
    srt.add_argument("--column", help="the text column (default: found by name)")
    srt.add_argument("--categories", help="comma separated; default: groceries,rent,transport,...")
    srt.set_defaults(func=cmd_sort_csv)

    serve = sub.add_parser("mcp", help="run a local MCP server so chat apps can read and write task files")
    serve.set_defaults(func=cmd_mcp)

    guard = sub.add_parser("guard", help="block class C data before it enters a repo")
    guard.add_argument("paths", nargs="*")
    guard.add_argument("--staged", action="store_true", help="check the files staged for commit")
    guard.set_defaults(func=cmd_guard)

    doctor = sub.add_parser("doctor", help="check the data repo and the token cost of its core files")
    doctor.add_argument("--tools", action="store_true", help="check binary availability of local and remote model CLIs")
    doctor.add_argument("--live", action="store_true", help="probe live provider health (local Ollama tags and CLI --version)")
    doctor.add_argument("--smoke", action="store_true", help="run an authenticated live smoke request per provider")
    doctor.add_argument("--only", help="with --smoke or --live: probe only these seats, comma separated (saves usage)")
    doctor.set_defaults(func=cmd_doctor)

    lab_p = sub.add_parser("lab", help="Prompt Lab: validate cards, pack test inputs, and score results offline")
    lab_sub = lab_p.add_subparsers(dest="lab_action", required=True)
    lab_chk = lab_sub.add_parser("check", help="validate a prompt card and print its prompt and tests hashes")
    lab_chk.add_argument("card", help="card path or name in prompts/cards/")
    lab_pck = lab_sub.add_parser("pack", help="print the card's prompt and five test inputs")
    lab_pck.add_argument("card", help="card path or name in prompts/cards/")
    lab_pck.add_argument("--filled", action="store_true", help="print five finished prompts instead")
    lab_pck.add_argument("--results", help="write the empty results file with locked hashes (never overwrites)")
    lab_scr = lab_sub.add_parser("score", help="score a results file offline and log one proof row")
    lab_scr.add_argument("card", help="card path or name in prompts/cards/")
    lab_scr.add_argument("results", help="results file path")
    lab_scr.add_argument("--dry-run", action="store_true", help="score without writing to logs/proofs.csv")
    lab_p.set_defaults(func=cmd_lab)

    log_p = sub.add_parser("log", help="append a validated row to proofs.csv, ledger.csv, health.csv, or hours.csv")
    log_sub = log_p.add_subparsers(dest="log_action", required=True)
    log_prf = log_sub.add_parser("proof", help="append a proof row to logs/proofs.csv")
    log_prf.add_argument("--area", required=True)
    log_prf.add_argument("--proof", required=True)
    log_prf.add_argument("--link", required=True)
    log_prf.add_argument("--date", help="YYYY-MM-DD (default: today)")
    log_ldg = log_sub.add_parser("ledger", help="append a ledger row to logs/ledger.csv")
    log_ldg.add_argument("--task", required=True)
    log_ldg.add_argument("--model", required=True)
    log_ldg.add_argument("--minutes", required=True)
    log_ldg.add_argument("--note", required=True)
    log_ldg.add_argument("--date", help="YYYY-MM-DD (default: today)")
    log_hlt = log_sub.add_parser("health", help="append a daily health row to logs/health.csv")
    log_hlt.add_argument("--sleep", required=True)
    log_hlt.add_argument("--gym", required=True)
    log_hlt.add_argument("--energy", required=True)
    log_hlt.add_argument("--note", default="")
    log_hlt.add_argument("--date", help="YYYY-MM-DD (default: today)")
    log_hrs = log_sub.add_parser("hours", help="append a study/work hours row to logs/hours.csv")
    log_hrs.add_argument("--area", required=True)
    log_hrs.add_argument("--hours", required=True)
    log_hrs.add_argument("--note", default="")
    log_hrs.add_argument("--date", help="YYYY-MM-DD (default: today)")
    log_p.set_defaults(func=cmd_log)

    runs_p = sub.add_parser("runs", help="inspect execution run records and summary analytics from logs/runs.jsonl")
    runs_p.add_argument("--status", help="filter by terminal status (ok, failed, timeout, blocked, tool_missing, partial)")
    runs_p.add_argument("--model", help="filter by provider model name")
    runs_p.add_argument("--task", help="filter by task id or prefix")
    runs_p.add_argument("--limit", type=int, default=20, help="max recent records to display (default: 20)")
    runs_p.add_argument("--json", action="store_true", help="output structured JSON summary and records")
    runs_p.set_defaults(func=cmd_runs)

    ver_p = sub.add_parser("verify", help="prove logs/runs.jsonl was not edited, reordered or cut (hash chain)")
    ver_p.add_argument("--anchor", help="a head hash you saved earlier; checks the log still contains that exact state")
    ver_p.add_argument("--seal", action="store_true", help="once: pin the older, unchained records so a later rewrite of them is caught")
    ver_p.add_argument("--json", action="store_true", help="output structured JSON")
    ver_p.set_defaults(func=cmd_verify)

    rpl_p = sub.add_parser("replay", help="rebuild an ask run's context from today's files and prove it is the same input")
    rpl_p.add_argument("run_id")
    rpl_p.add_argument("--json", action="store_true", help="output structured JSON")
    rpl_p.set_defaults(func=cmd_replay)

    can_p = sub.add_parser("canary", help="guard score on generated fake identifiers, and proof ask never sends them")
    can_p.add_argument("--json", action="store_true", help="output structured JSON")
    can_p.set_defaults(func=cmd_canary)

    pan_p = sub.add_parser("panel", help="ask two to four models the same task blind, then report where they disagree")
    pan_p.add_argument("task")
    pan_p.add_argument("--models", required=True, help="comma-separated, for example claude,codex,gemini")
    pan_p.add_argument("--budget", type=int, default=6000)
    pan_p.add_argument("--full", action="store_true", help="also send now.md and me.md")
    pan_p.add_argument("--json", action="store_true")
    pan_p.set_defaults(func=cmd_panel)

    kzn_p = sub.add_parser("kaizen", help="monthly System Health check and 4-week trial audit")
    kzn_p.add_argument("--month", help="YYYY-MM (default: current month)")
    kzn_p.add_argument("--draft", action="store_true", help="write reviews/<YYYY-MM>.md without overwriting")
    kzn_p.add_argument("--json", action="store_true", help="output structured JSON health report")
    kzn_p.set_defaults(func=cmd_kaizen)

    rte_p = sub.add_parser("route", help="evaluate the 6-question routing decision for a task or prompt")
    rte_p.add_argument("target", nargs="+", help="task id (e.g. T-261116) or free-text task description")
    rte_p.add_argument("--tier", help="override 5-tier data classification (PUBLIC, INTERNAL, PERSONAL, SENSITIVE, SECRET)")
    rte_p.add_argument("--full", action="store_true", help="evaluate with me.md and now.md included")
    rte_p.add_argument("--json", action="store_true", help="output structured JSON routing decision")
    rte_p.set_defaults(func=cmd_route)

    seat_p = sub.add_parser("seats", help="show every model seat: 7-day spend against its one limit, rest, and replacement")
    seat_p.add_argument("--json", action="store_true", help="output the seat table as JSON")
    seat_p.set_defaults(func=cmd_seats)

    ckp_p = sub.add_parser("cockpit", help="export or serve the learning-first LifeOS Cockpit (#focus, #library, #recall, #mastery)")
    ckp_p.add_argument("--export", help="output HTML file path (default: <home>/cockpit/index.html)")
    ckp_p.add_argument("--serve", action="store_true", help="run a local HTTP server bound strictly to 127.0.0.1")
    ckp_p.add_argument("--port", type=int, default=8765, help="localhost port for --serve (default: 8765)")
    ckp_p.add_argument("--owner", default="", metavar="LOGIN", help="with --allow-host: only this Tailscale login (header Tailscale-User-Login) may use the cockpit")
    ckp_p.add_argument("--allow-host", action="append", metavar="NAME.ts.net", help="also accept this Tailscale name as Host (for `tailscale serve`); still binds only to 127.0.0.1")
    ckp_p.set_defaults(func=cmd_cockpit)

    std_p = sub.add_parser("study", help="local-first notes, grounded question banks, retrieval practice and exams")
    std_sub = std_p.add_subparsers(dest="study_action", required=True)
    std_src = std_sub.add_parser("sources", help="list indexed Markdown/text learning sources")
    std_src.add_argument("--json", action="store_true")
    std_imp = std_sub.add_parser("import", help="copy a UTF-8 Markdown/text file into the guarded source library")
    std_imp.add_argument("file")
    std_imp.add_argument("--title")
    std_imp.add_argument("--subject", default="general")
    std_imp.add_argument("--source-url", default="")
    std_bnk = std_sub.add_parser("bank", help="create a grounded draft question bank from one learning source")
    std_bnk.add_argument("source", help="LifeOS-relative source path, for example learning/sources/python.md")
    std_bnk.add_argument("--overwrite", action="store_true")
    std_cur = std_sub.add_parser("curricula", help="list ordered learning journeys and their source steps")
    std_ref = std_sub.add_parser("refresh", help="create missing grounded banks for curriculum sources")
    std_ref.add_argument("--curriculum", help="optional curriculum id")
    std_sub.add_parser("gaps", help="show sanitized weak concepts and their remediation sources")
    std_sub.add_parser("audit", help="verify source hashes, citation support and curriculum concept coverage")
    std_ver = std_sub.add_parser("verify", help="record human trust state for one grounded question")
    std_ver.add_argument("bank")
    std_ver.add_argument("question")
    std_ver.add_argument("--trust", choices=study.TRUST_STATES, default="verified")
    std_att = std_sub.add_parser("attempt", help="record a verified retrieval attempt and next-review interval")
    std_att.add_argument("question")
    std_att.add_argument("--rating", choices=study.RATINGS, required=True)
    std_att.add_argument("--seconds", type=int, default=0)
    std_exm = std_sub.add_parser("exam", help="compose a printable exam plus separate key from verified questions")
    std_exm.add_argument("--title", default="Practice Exam")
    std_exm.add_argument("--subject")
    std_exm.add_argument("--count", type=int, default=10)
    std_exm.add_argument("--minutes", type=int, default=60)
    std_p.set_defaults(func=cmd_study)

    exm_p = sub.add_parser("exam", help="generate or score a 60-90 min Monthly No-AI Exam")
    exm_p.add_argument("--month", help="YYYY-MM (default: current month)")
    exm_p.add_argument("--module", default="Core module", help="module or course focus")
    exm_p.add_argument("--draft", action="store_true", help="write reviews/exam-<YYYY-MM>.md")
    exm_p.add_argument("--overwrite", action="store_true", help="overwrite existing exam draft")
    exm_p.add_argument("--score-skill", help="skill name in logs/skills.md to record a graded no-AI exam score")
    exm_p.add_argument("--score-pct", type=int, default=0, help="exam score percentage (0-100); >=80 elevates level to 3")
    exm_p.add_argument("--link", help="proof link for logs/proofs.csv")
    exm_p.set_defaults(func=cmd_exam)

    bkf_p = sub.add_parser("bakeoff", help="generate or score a blind Role Bake-Off scorecard")
    bkf_p.add_argument("--quarter", help="YYYY-Q1..Q4 (default: current quarter)")
    bkf_p.add_argument("--task-type", default="Decision Memo", help="task category being compared")
    bkf_p.add_argument("--model-a", default="claude")
    bkf_p.add_argument("--model-b", default="chatgpt")
    bkf_p.add_argument("--scores", help="JSON dict of X/Y task scores to unseal winner")
    bkf_p.add_argument("--draft", action="store_true", help="write reviews/bakeoff-<quarter>-<slug>.md")
    bkf_p.add_argument("--overwrite", action="store_true")
    bkf_p.set_defaults(func=cmd_bakeoff)

    shw_p = sub.add_parser("showcase", help="draft a 20-minute Build-in-Public weekly proof post & case study")
    shw_p.add_argument("--week", help="ISO week such as 2026-W46")
    shw_p.add_argument("--draft", action="store_true", help="write reviews/post-<week>.md")
    shw_p.add_argument("--overwrite", action="store_true")
    shw_p.set_defaults(func=cmd_showcase)
    return parser


def main(argv=None):
    console.tolerate_encoding()
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (HomeError, FileNotFoundError, ValueError) as error:
        print(f"lifeos: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
