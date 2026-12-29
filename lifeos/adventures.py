"""Private adventure plan transitions; no booking, payments or external communication."""
import copy
import datetime as dt
import hashlib
import json
import re
from pathlib import Path
from . import beyond
from .store import atomic_write_bytes, store_lock

COST_KEYS = ("admission", "fees", "transit", "extras")
CATEGORIES = {"watch_sport", "play_sport", "swimming", "games", "food", "culture", "outdoors", "other", "cinema"}
STATUSES = {"manual", "listed", "unknown", "cancelled", "sold_out"}
HARD = 6000
MAX_BYTES = 192_000
ID = re.compile(r"[A-Za-z0-9_-]{1,48}")
URL = re.compile(r'https://[a-z0-9.-]+(?:[/?#][^\x00-\x20\x7f<>"\\]*)?')

def require(ok, message):
    if not ok:
        raise ValueError(message)

def cents(value):
    return type(value) is int and 0 <= value <= 999_999_999

def date(value):
    require(isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value), "Invalid date.")
    return dt.date.fromisoformat(value)

def valid_cost(cost):
    require(type(cost) is dict and set(cost) == set(COST_KEYS), "Provide all cost categories.")
    require(all(v is None or cents(v) for v in cost.values()), "Invalid cost; use integer cents or null.")
    return dict(cost)

def total(cost):
    return None if any(v is None for v in cost.values()) else sum(cost.values())

def checked_time(value):
    require(isinstance(value, str) and len(value) <= 40, "Invalid source check time.")
    t = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(t.utcoffset() is not None, "Source check time needs an offset.")
    return t

def guide_checked(guide):
    require(type(guide) is dict and set(guide) == {"weeks", "trip", "approvedSourceUrls"}, "Guide schema invalid.")
    urls = guide["approvedSourceUrls"]
    require(type(urls) is list and len(urls) <= 720 and all(isinstance(u, str) and len(u) <= 700 and URL.fullmatch(u) for u in urls), "Invalid guide URLs.")
    weeks = guide["weeks"]
    require(type(weeks) is list and len(weeks) <= 60, "Invalid guide weeks.")
    keys = set()
    for w in weeks:
        require(type(w) is dict and set(w) == {"key", "options"}, "Invalid weekend.")
        k = date(w["key"])
        require(k.weekday() == 5 and k not in keys, "Expected unique Saturday.")
        keys.add(k)
        opts = w["options"]
        require(type(opts) is list and len(opts) <= 12, "Invalid option list.")
        ids = set()
        for o in opts:
            require(type(o) is dict and set(o) == {"id", "category", "title", "venue", "date", "time",
                    "status", "checkedAt", "sourceUrl", "caveat", "cost"}, "Invalid option fields.")
            require(isinstance(o["id"], str) and ID.fullmatch(o["id"]) and o["id"] not in ids, "Invalid/duplicate option ID.")
            ids.add(o["id"])
            require(o["category"] in CATEGORIES and o["status"] in STATUSES, "Invalid category or status.")
            require(abs((date(o["date"]) - k).days) <= 1, "Option outside weekend.")
            require(all(isinstance(o[x], str) and len(o[x]) <= 800 for x in ("title","venue","time","caveat")), "Invalid description.")
            require((o["status"] == "manual" and o["sourceUrl"] is None and o["checkedAt"] is None) or
                    (o["status"] != "manual" and o["sourceUrl"] in urls), "Unverified guide URL.")
            if o["checkedAt"] is not None:
                checked_time(o["checkedAt"])
            valid_cost(o["cost"])
    trip = guide["trip"]
    if trip is not None:
        require(type(trip) is dict and set(trip) == {"start","end","label","budgetCents"}, "Invalid separate trip.")
        require(date(trip["start"]) <= date(trip["end"]) and isinstance(trip["label"],str)
                and len(trip["label"]) <= 200 and (trip["budgetCents"] is None or cents(trip["budgetCents"])), "Invalid trip.")
    return guide

def material(o):
    return {k:copy.deepcopy(o[k]) for k in ("date","title","venue","time","sourceUrl","status","cost")}

def blank():
    return {"records": [], "declines": [], "estimates": []}

ACTIVE = ("tentative", "planned", "confirmed", "done")
COMMITTED = ("planned", "confirmed", "done", "cancelled")


def _check_budget(records, day, amount, replacing=None):
    if amount is None:
        return
    used = sum((r["actualCents"] if r["actualCents"] is not None else r["estimateCents"] or 0)
               for r in records if r is not replacing and r["date"][:7] == day[:7]
               and r["status"] in COMMITTED)
    require(used + amount <= HARD, "Monthly hard limit exceeded.")


def _pick(records, declines, active, rec, opt, week, today):
    require(opt and opt["status"] not in ("cancelled", "sold_out"),
            "Listing removed, cancelled or sold out.")
    require(date(opt["date"]) >= today, "This occurrence already passed.")
    require(not active or active["status"] in ("tentative", "planned"), "Cancel the current plan explicitly.")
    require(not rec or rec is active, "Previous spending/history retained.")
    if rec and rec["status"] == "planned" and material(rec["snapshot"]) == material(opt):
        return
    quote = opt["cost"]["admission"]
    _check_budget(records, opt["date"], quote, active)
    # A lower-bound fare is not a known ticket total.
    estimate = None if re.match(r"^from\b", opt["caveat"], re.I) else quote
    if active:
        records.remove(active)
    # Picking a card is also an explicit restoration of that option.
    declines[:] = [d for d in declines if (d["week"], d["id"]) != (week, opt["id"])]
    records.append(dict(week=week, id=opt["id"], date=opt["date"], status="planned",
                        estimateCents=estimate, actualCents=None, snapshot=copy.deepcopy(opt)))


def _ticket(records, rec, opt, amount):
    require(rec and rec["status"] == "planned" and cents(amount), "Enter a valid ticket amount for your plan.")
    require(opt and material(rec["snapshot"]) == material(opt), "Source details changed; select again.")
    _check_budget(records, rec["date"], amount, rec)
    rec["estimateCents"] = amount


def _confirm_plan(rec, opt, records, today, now, own_cost):
    require(rec and rec["status"]=="tentative" and opt, "Choose a current tentative plan first.")
    require(date(opt["date"])>=today, "This occurrence already passed.")
    require(material(rec["snapshot"])==material(opt), "Source details changed; select again.")
    ready = opt["status"]=="manual" or (
        opt["status"]=="listed" and opt["checkedAt"] and
        dt.timedelta(0)<=now-checked_time(opt["checkedAt"])<=dt.timedelta(days=1))
    require(ready,"Recheck source and availability before confirming.")
    estimate=total(own_cost(opt)); require(estimate is not None,"Check all cost amounts first.")
    _check_budget(records, opt["date"], estimate, rec)
    rec["status"]="confirmed";rec["estimateCents"]=estimate


def _action_fields(body):
    require(type(body) is dict and type(body.get("action")) is str, "Invalid action.")
    act = body["action"]
    allowed = {"accept","decline","undo","confirm","complete","cancel","estimate","actual","pick","unpick","ticket"}
    require(act in allowed, "Unknown action.")
    keys = {"action","week"} | (set() if act == "undo" else {"id"})
    if act == "estimate": keys.add("cost")
    if act == "actual": keys.add("actual")
    if act == "ticket": keys.add("amount")
    require(set(body) == keys, "Unexpected action fields.")
    week = body["week"]; require(date(week).weekday()==5,"Invalid week.")
    oid = body.get("id")
    require(act == "undo" or isinstance(oid,str) and ID.fullmatch(oid),"Invalid option ID.")
    return act, week, oid


def transition(guide, previous, body, now):
    """Only a typed action; state is supplied by the private authority, never the client."""
    guide_checked(guide)
    require(now.utcoffset() is not None, "Offset-aware clock required.")
    today=beyond.berlin_now(now).date()
    state = copy.deepcopy(previous)
    act, week, oid = _action_fields(body)
    options = {o["id"]:o for w in guide["weeks"] if w["key"]==week for o in w["options"]}
    records, declines, estimates = (state[x] for x in ("records","declines","estimates"))
    require(week in {w["key"] for w in guide["weeks"]} or any(r["week"]==week for r in records),"Unknown weekend.")
    rec = next((r for r in records if r["week"]==week and r["id"]==oid),None)
    active = next((r for r in records if r["week"]==week and r["status"] in ACTIVE),None)
    opt = options.get(oid)
    skipped = next((r for r in declines if r["week"]==week and r["id"]==oid),None)
    def own_cost(o):
        prior=next((e for e in estimates if e["week"]==week and e["id"]==o["id"]),None)
        if prior is None:return o["cost"]
        if prior["material"]==material(o):return prior["cost"]
        return dict(admission=o["cost"]["admission"],fees=None,transit=None,extras=None)
    def accept(o):
        require(o is not None and o["status"] not in ("cancelled","sold_out"),"Listing removed, cancelled or sold out.")
        require(date(o["date"])>=today,"This occurrence already passed.")
        require(not any(d["week"]==week and d["id"]==o["id"] for d in declines),"Restore the option first.")
        if active:
            require(active["id"]==o["id"],"Decline or cancel the current plan first.")
            return
        old=next((x for x in records if x["week"]==week and x["id"]==o["id"]),None)
        require(not old or old["status"]=="cancelled" and old["actualCents"] is None and old["estimateCents"]==0,"Previous spending retained.")
        if old: records.remove(old)
        records.append(dict(week=week,id=o["id"],date=o["date"],status="tentative",estimateCents=total(own_cost(o)),actualCents=None,snapshot=copy.deepcopy(o)))
    if act=="accept":
        accept(opt)
    elif act=="pick":
        _pick(records, declines, active, rec, opt, week, today)
    elif act=="unpick":
        require(rec and rec["status"]=="planned" and rec["actualCents"] is None,"Only uncommitted plans can be removed.")
        records.remove(rec)
    elif act=="ticket":
        _ticket(records, rec, opt, body["amount"])
    elif act=="decline":
        require(opt or rec,"Unknown option.")
        if not skipped:
            restoring=bool(active and active["id"]==oid)
            require(not restoring or active["status"]=="tentative","Cancel a confirmed plan explicitly.")
            if restoring: records.remove(active)
            declines.append(dict(week=week,id=oid,restoreTentative=restoring))
    elif act=="undo":
        last=next((r for r in reversed(declines) if r["week"]==week),None)
        if last:
            require(not active,"Decline or cancel the current plan first.")
            declines.remove(last)
            if last["restoreTentative"] and last["id"] in options: accept(options[last["id"]])
    elif act=="estimate":
        require(opt and (not rec or rec["status"]=="tentative"),"Only current tentative options can be estimated.")
        cost=valid_cost(body["cost"])
        estimates[:]=[e for e in estimates if e["week"]!=week or e["id"]!=oid]
        estimates.append(dict(week=week,id=oid,cost=cost,material=material(opt)))
        if rec: rec["estimateCents"]=total(cost)
    elif act=="confirm":
        _confirm_plan(rec, opt, records, today, now, own_cost)
    elif act=="complete":
        require(rec and rec["status"] in ("confirmed","planned"),"Choose the plan first.")
        rec["status"]="done"
    elif act=="cancel":
        require(rec and rec["status"] in ("tentative","confirmed","planned"),"No active plan to cancel.")
        if rec["status"]=="tentative": rec["estimateCents"]=0
        rec["status"]="cancelled"
    elif act=="actual":
        require(rec and rec["status"] in ("done","cancelled") and cents(body["actual"]),"Record a known actual expense after finishing or cancelling.")
        rec["actualCents"]=body["actual"]
    return state

def _paths(home):
    home = beyond.authority_home(home)
    require(not beyond.is_git_home(home), "Use a separate authoritative private home. Git-home sync is not configured.")
    folder = Path(home)/".lifeos-private"
    require(folder.is_dir() and not folder.is_symlink(), "Private adventure guide is not configured.")
    guide = folder/"adventures-guide.json"
    state = folder/"adventures-state.json"
    require(guide.is_file() and not guide.is_symlink() and not state.is_symlink(), "Private adventure guide is not configured.")
    return home, guide, state

def _read(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_BYTES,"Private adventure data unavailable.")
    raw=path.read_bytes()
    require(len(raw)<=MAX_BYTES,"Private adventure data too large.")
    return json.loads(raw, object_pairs_hook=beyond.unique_pairs)

def _encode(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")

def _validate_state(state):
    require(type(state) is dict and set(state)=={"records","declines","estimates"}, "Invalid stored adventure state.")
    for name in state:
        require(type(state[name]) is list and len(state[name])<=720,"Invalid stored adventure list.")
    found=set();active=set()
    for r in state["records"]:
        require(type(r) is dict and set(r)=={"week","id","date","status","estimateCents","actualCents","snapshot"},"Invalid stored record.")
        k=date(r["week"]); od=date(r["date"])
        require(k.weekday()==5 and abs((od-k).days)<=1 and isinstance(r["id"],str) and ID.fullmatch(r["id"]),"Invalid stored occurrence.")
        require(r["status"] in (*ACTIVE,"cancelled"),"Invalid stored status.")
        require(all(r[x] is None or cents(r[x]) for x in ("estimateCents","actualCents")),"Invalid stored amount.")
        require(r["status"]!="confirmed" or r["estimateCents"] is not None,"Missing committed estimate.")
        require(r["status"] not in ("tentative","planned","confirmed") or r["actualCents"] is None,
                "Active choices cannot have recorded spending.")
        require((r["week"],r["id"]) not in found,"Duplicate stored record.")
        found.add((r["week"],r["id"]))
        if r["status"] in ACTIVE:
            require(r["week"] not in active,"Multiple stored active choices.");active.add(r["week"])
        snap=r["snapshot"]
        require(type(snap) is dict and snap.get("id")==r["id"] and snap.get("date")==r["date"],"Invalid stored listing.")
        urls=[] if snap.get("sourceUrl") is None else [snap["sourceUrl"]]
        guide_checked({"weeks":[{"key":r["week"],"options":[snap]}],"trip":None,"approvedSourceUrls":urls})
    for name,extra in (("declines","restoreTentative"),("estimates","cost")):
        found=set()
        for row in state[name]:
            expected={"week","id",extra}|({"material"} if name=="estimates" else set())
            require(type(row) is dict and set(row)==expected and date(row["week"]).weekday()==5
                    and isinstance(row["id"],str) and ID.fullmatch(row["id"]),"Invalid stored choice.")
            require((row["week"],row["id"]) not in found,"Duplicate stored choice.");found.add((row["week"],row["id"]))
            if name=="estimates":
                valid_cost(row[extra])
                m=row["material"]
                require(type(m) is dict and set(m)=={"date","title","venue","time","sourceUrl","status","cost"},"Invalid estimate source.")
                date(m["date"]);valid_cost(m["cost"])
                require(all(isinstance(m[k],str) and len(m[k])<=800 for k in ("title","venue","time")) and m["status"] in STATUSES,"Invalid estimate source.")
                require(m["sourceUrl"] is None or isinstance(m["sourceUrl"],str) and len(m["sourceUrl"])<=700
                        and URL.fullmatch(m["sourceUrl"]), "Invalid estimate URL.")
            else:require(type(row[extra]) is bool,"Invalid stored decline.")
    return state

def _snapshot(guide_path,state_path):
    guide=guide_checked(_read(guide_path))
    db=_read(state_path) if state_path.exists() else {"revision":0,"state":blank()}
    require(type(db) is dict and set(db)=={"revision","state"} and type(db["revision"]) is int and db["revision"]>=0,"Invalid state revision.")
    _validate_state(db["state"])
    version=hashlib.sha256(_encode({"guide":guide,"db":db})).hexdigest()
    return {"guide":guide,"revision":db["revision"],"version":version,"state":db["state"]}

def snapshot(home):
    home,guide,state=_paths(home)
    with store_lock(home):
        return _snapshot(guide,state)

def apply(home, request, now=None):
    """Single-home private persistence, exact guide+state version compare before writing."""
    require(type(request) is dict and set(request)=={"version","action"} and isinstance(request["version"],str),"Expected version and typed action.")
    home,guide_path,state_path=_paths(home)
    now=now or dt.datetime.now(dt.timezone.utc)
    with store_lock(home):
        view=_snapshot(guide_path,state_path)
        require(request["version"]==view["version"],"Your guide or saved plans changed; refresh before retrying.")
        state=_validate_state(transition(view["guide"],view["state"],request["action"],now))
        db={"revision":view["revision"]+1,"state":state}
        raw=_encode(db)
        require(len(raw)<=MAX_BYTES,"Adventure history is too large.")
        atomic_write_bytes(state_path,raw)
        return _snapshot(guide_path,state_path)
