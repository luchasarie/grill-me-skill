#!/usr/bin/env python3
"""Which decision pages wait for an answer, and which decisions get looked at again later.

  pages.py wait ROUND.yaml [--by 2027-01-10 --why "that's when the disk runs out"]   puts it on the waiting list
  pages.py answered ROUND.yaml                                                      takes it off (also takes a name from `list`)
  pages.py look-back ROUND.yaml --on 2027-02-05 --chose "..." --expect "..." --check "..."
  pages.py list                                                                     what waits, what gets looked at when
  pages.py due                                                                      do today's look-backs (run it daily, see the README)

A look-back runs a fresh agent that measures how it turned out. As expected, or impossible to tell: noted, no message.
Different: it goes on the waiting list, with a desktop notification where notify-send exists. Notes stay in ~/.local/state/grill-me/look-back/.
"""
import argparse, datetime, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

HOME = Path.home()
CARDS = Path(os.environ.get("GRILL_ME_WAITING") or HOME / ".local/state/grill-me/waiting")
BACK = Path(os.environ.get("GRILL_ME_LOOK_BACK") or HOME / ".local/state/grill-me/look-back")
VERDICT = {"type": "object", "required": ["result", "found"], "additionalProperties": False, "properties": {
    "result": {"enum": ["as_expected", "different", "cannot_tell"]}, "found": {"type": "string"}}}
ASK = """Some time ago a person took a decision on your colleague's advice. Find out how it turned out.
Decision ({title}): {chose}
Expected by now: {expect}
How to tell: {check}
The decision page, if you need the background: {path}
Measure it now; notes are leads. You are only here to look: leave everything as it is.
"different" means the outcome itself is worse or other than expected, in a way that could change the decision. "found" is for the person, who has forgotten it all: two or three plain sentences in {lang}, with what was decided, what you measured, and for "different" what you'd do now."""


def save(folder, name, data):
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / f".{name}.tmp"
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    tmp.replace(folder / f"{name}.json")


def round_(file):
    try: import yaml
    except ImportError:                       # another python came first in PATH
        if sys.executable != "/usr/bin/python3" and os.path.exists("/usr/bin/python3"): os.execv("/usr/bin/python3", ["/usr/bin/python3", *sys.argv])
        sys.exit("PyYAML is missing: pip install pyyaml, or your system's python3-yaml")
    f = Path(file).resolve()
    f = f / "index.yaml" if f.is_dir() else f.with_suffix(".yaml")
    m = yaml.safe_load(f.read_text())
    parts = f.parent.parts
    start = max((i + 1 for i, p in enumerate(parts) if p == "claude-artifacts"), default=len(parts) - 1)
    return re.sub(r"[^A-Za-z0-9._-]+", "-", "-".join((*parts[start:], *([] if f.stem == "index" else [f.stem])))), f, m


def day(t): return datetime.date.fromisoformat(t).isoformat()


def due():
    for f in sorted(BACK.glob("*.json")):
        b = json.loads(f.read_text())
        if b["on"] > datetime.date.today().isoformat(): continue
        cwd = b["cwd"] if b.get("cwd") and Path(b["cwd"]).is_dir() else str(HOME)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("KITTY_", "CLAUDE", "ANTHROPIC"))}
        r = subprocess.run([shutil.which("claude") or str(HOME / ".local/bin/claude"), "-p", "--model", "sonnet", "--output-format", "json", "--json-schema", json.dumps(VERDICT)],
                           input=ASK.format(**b), capture_output=True, text=True, cwd=cwd, env=env)
        try: v = json.loads(r.stdout)["structured_output"]
        except (ValueError, KeyError, TypeError):   # it stays due, so tomorrow's run tries again
            print(f"{f.stem}: no verdict, tomorrow again. {(r.stderr or r.stdout)[-300:]}", file=sys.stderr); continue
        if v["result"] == "different":
            save(CARDS, f"look-back-{f.stem}", {"id": f"look-back-{f.stem}", "kind": "look-back", "title": b["title"], "about": v["found"], "decisions": None,
                 "path": b["path"], "due": None, "due_why": None, "created_at": time.time(), "session": b.get("session"), "cwd": cwd})
            if shutil.which("notify-send"): subprocess.run(["notify-send", f"Look again: {b['title']}", v["found"]])
        save(BACK / "done", f.stem, {**b, **v, "looked": datetime.date.today().isoformat()})
        f.unlink()
        print(f"{f.stem}: {v['result']}. {v['found']}")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="do", required=True)
    w = s.add_parser("wait"); w.add_argument("round"); w.add_argument("--by", type=day); w.add_argument("--why")
    s.add_parser("answered").add_argument("round")
    l = s.add_parser("look-back"); l.add_argument("round")
    l.add_argument("--on", type=day, required=True)
    for k in ("chose", "expect", "check"): l.add_argument(f"--{k}", required=True)
    s.add_parser("list"); s.add_parser("due")
    a = a.parse_args()
    if a.do == "due": return due()
    if a.do == "list":
        for f in sorted(CARDS.glob("*.json")): c = json.loads(f.read_text()); print("waits", c["due"] or "no date", f.stem, "|", c["title"], *(["|", c["about"]] if c["kind"] == "look-back" else []), "|", c["path"])
        for f in sorted(BACK.glob("*.json")): b = json.loads(f.read_text()); print("looks back", b["on"], f.stem, "|", b["chose"])
        return
    if a.do == "answered" and (CARDS / f"{a.round}.json").exists():
        (CARDS / f"{a.round}.json").unlink(); return print(f"{a.round} answered")
    id, f, m = round_(a.round)
    page = f.with_suffix(".html")
    base = {"title": m["title"].replace("`", ""), "path": str(page), "session": os.environ.get("CLAUDE_CODE_SESSION_ID"), "cwd": os.getcwd()}
    if a.do == "wait":
        if not page.exists(): sys.exit(f"{page} is missing, run render.py first")
        save(CARDS, id, {"id": id, "kind": "page", **base, "about": " ".join(filter(None, [(m.get("ask") or "").replace("`", ""), None if a.by else a.why])), "decisions": len(m["decisions"]), "due": a.by, "due_why": a.why if a.by else None, "created_at": time.time()})
        print(f"{id} waits" + (f", by {a.by}" if a.by else ""))
    elif a.do == "answered":
        (CARDS / f"{id}.json").unlink(missing_ok=True); print(f"{id} answered")
    else:
        n = len(list(BACK.glob(f"**/{id}.*.json"))) + 1
        save(BACK, f"{id}.{n}", {**base, "lang": m.get("lang", "en"), "on": a.on, "chose": a.chose, "expect": a.expect, "check": a.check})
        print(f"looks back on {a.on}")


if __name__ == "__main__": main()
