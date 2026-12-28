#!/usr/bin/env python3
"""render.py ROUND.yaml [-o index.html] [--check] [--look]

Reads a round file (references/round-file.md) and writes the decision page next to it.
Prints every problem at once, one per line with its line number, then the path of the page.
--look opens the page in a headless browser, reports what a person would trip over on every step, and writes look.jpg (NAME-look.jpg for a page that isn't index.html).
--words lists the words of the page, to translate them with `words:`.
Exit: 0 clean, 1 there were problems (the page is still written when the file could be read)."""
import sys, os
try: import yaml
except ImportError:                       # another python came first in PATH
    if sys.executable != "/usr/bin/python3" and os.path.exists("/usr/bin/python3"): os.execv("/usr/bin/python3", ["/usr/bin/python3", *sys.argv])
    sys.exit("PyYAML is missing: pip install pyyaml, or your system's python3-yaml")
import json, re, difflib, hashlib, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
problems = []
def bad(path, msg, line=None): problems.append((line or 0, path, msg.replace("?. ", "? ")))

# ------------------------------------------------------------------ reading: every value is text and knows its line
class S(str): line = 0
class M(dict): line = 0
class L(list): line = 0
def mk(c, v, line): x = c(v); x.line = line; return x
PUA = 0xE100
hide = lambda c: chr(PUA + ord(c))
show = lambda t: re.sub(r"[\ue100-\ue17f]", lambda m: chr(ord(m[0]) - PUA), t)
KEYS = {
 "file": "title ask lang words stage context settled later decisions clashes calls",
 "context": "head text pic", "undo": "level text", "clash": "when text short", "call": "say why",
 "decision": "id tab kind q undo guess options criteria pick shifts note limit scale starters statement pic do group stage compare html size",
 "guess": "say because ask keep answers", "answer": "id label say pic",
 "option": "id name what pic part good bad more marks do takes moves", "move": "on text",
 "criterion": "id name draw unit less of words", "pick": "id ids at text say data why sure unless",
 "shift": "when id ids at text say data why sure unless first", "limit": "of unit",
 "scale": "min max step unit left right points cut", "cut": "below above text"}
KEYS = {k: v.split() for k, v in KEYS.items()}
ALLKEYS = {k for v in KEYS.values() for k in v}; PT = False

def compose(src):
    """Parse. A sign YAML trips over inside plain text is taken as text; a broken structure is reported."""
    src = re.sub(r"(?<=\S) #(?=\d)", " " + hide("#"), src.replace("\t", "  "))
    for _ in range(400):
        try: return src, yaml.compose(src, Loader=getattr(yaml, "CBaseLoader", yaml.BaseLoader))
        except yaml.YAMLError as e:
            m = getattr(e, "problem_mark", None)
            if not m: bad("file", str(e).replace("\n", " ")); return src, None
            lines = src.split("\n"); ln = lines[m.line] if m.line < len(lines) else ""; c = ln[m.column:m.column + 1]; before = ln[:m.column]; new = None
            word = re.fullmatch(r"\s*(?:- )?\s*([\w.-]+)", before)
            if c == ":" and word and word[1] in ALLKEYS: pass          # a key in the wrong place, not text
            elif c and c in ":*&!%@`?": new = before + hide(c) + ln[m.column + 1:]
            else:
                a = re.search(r"(?<![^\s\[{,])[*&!]\S*$", before)           # *word* or !word at the start of a text
                v = re.match(r"(\s*(?:- )*(?:[\w.-]+: +)?)([\[\"'{|>])(.*)", ln)
                if a: new = before[:a.start()] + hide(ln[a.start()]) + ln[a.start() + 1:]
                elif v:                                                  # - [x] done    name: "Big" letters    a: > b
                    shut = {"[": "]", "{": "}", "|": "", ">": ""}.get(v[2], v[2])
                    if shut in ln[len(v[1]) + 1:m.column] and m.column > len(v[1]): new = v[1] + hide(v[2]) + v[3]
            if new is None or new == ln:
                why = e.problem or "can't be read"
                if c == ":" and word: why = f"`{word[1]}` doesn't line up with the keys around it, or a {{ [ or quote above it isn't closed"
                elif not ln.strip(): why += " (a { [ or quote above isn't closed?)"
                bad("file", f"{why}: {show(ln.strip())[:90]!r}. The page can't be drawn until this is fixed", m.line + 1); return src, None
            lines[m.line] = new; src = "\n".join(lines)
    bad("file", "too many unreadable signs; quote the values"); return src, None

def build(n, src, path=""):
    line = n.start_mark.line + 1
    if isinstance(n, yaml.ScalarNode):
        t = n.value
        if n.tag and n.tag.startswith("!") and len(n.tag) > 1 and not n.style: t = (n.tag + " " + t).strip()
        return mk(S, show(t).strip(), line)
    if isinstance(n, yaml.SequenceNode):
        out = mk(L, [], line); prev = None
        for c in n.value:
            if prev is not None and isinstance(c, yaml.ScalarNode) and isinstance(prev, yaml.ScalarNode) and n.flow_style and src[prev.end_mark.index:c.start_mark.index] == "," \
               and re.search(r"\d$", out[-1]) and re.match(r"\d{1,2}(?!\d)" if PT else r"\d{3}(?!\d)", c.value) and not (out[-1].isdigit() and c.value.isdigit()):
                out[-1] = mk(S, out[-1] + "," + show(c.value), line)     # 4,000 is one number
            else:
                x = build(c, src, path)
                if n.flow_style and prev is not None and isinstance(x, S) and re.match(r"(and|but|or|so|because|which)\s", x): bad(path or "file", f"the list breaks at a comma before {x!r}. Quote the whole item", c.start_mark.line + 1)
                out.append(x)
            prev = c
        return out
    out = mk(M, {}, line); last = None; end = None
    for k, v in n.value:
        kl = k.start_mark.line + 1; key = show(k.value).strip() if isinstance(k, yaml.ScalarNode) else "?"
        if n.flow_style and isinstance(v, yaml.ScalarNode) and v.value == "" and not v.style and not re.match(r"\s*:", src[k.end_mark.index:]):
            if last and isinstance(out[last], S): out[last] = mk(S, out[last] + show(src[end:k.start_mark.index]) + key, out[last].line)   # {text: One, two}: the comma was text
            else: bad(path or "file", f"{key!r} has no value", kl)
        else:
            if key in out: bad(path or "file", f"`{key}` is written twice; the last one counts", kl)
            out[key] = build(v, src, f"{path}.{key}".strip(".")); last = key
        end = max(k.end_mark.index, v.end_mark.index)
    return out

# ------------------------------------------------------------------ small readers
def close(x, names, n=3): return difflib.get_close_matches(x, list(names), n, .5)
def hint(x, names):
    c = close(str(x), names, 2); return f". Did you mean {' or '.join(f'`{i}`' for i in c)}?" if c else f". There is: {', '.join(names) or 'nothing'}"
def text(v, path, default=""):
    if v is None: return default
    if isinstance(v, M) and len(v) == 1: k, x = next(iter(v.items())); return f"{k}: {text(x, path)}"      # a colon in plain text
    if isinstance(v, (M, L)): bad(path, "should be one text", v.line); return default
    return str(v)
VARS = []
def isvar(v): return isinstance(v, L) and any(isinstance(x, M) and "when" in x for x in v)
def follow(v, path, read, many=False):
    """a text that follows the picks: [{when: .., text: ..}, .., default]. The first match wins"""
    if isinstance(v, M) and "when" in v: v = mk(L, [v], v.line)
    if not isvar(v): return read(v)
    out = []; rest = mk(L, [], v.line)
    for x in v:
        if isinstance(x, M) and "when" in x:
            for k in x:
                if k not in ("when", "text"): bad(path, f"a variant has `when` and `text`, not `{k}`", x.line)
            if x.get("text") is None: bad(path, "a variant needs a `text`", x.line)
            if rest: bad(path, "a text without `when` is the default and comes last", x.line)
            out.append(dict(w=x["when"], t=read(x.get("text"))))
        else: rest.append(x)
    if not rest: bad(path, "has variants but no default: put a plain text last", v.line)
    elif len(rest) > 1 and not many: bad(path, f"has {len(rest)} texts without `when`; only the first is used", v.line)
    r = dict(vars=out, t=read(rest if many else rest[0] if rest else None)); VARS.append((r, path)); return r
def vtext(v, path): return follow(v, path, lambda x: text(x, path))
def vtexts(v, path): return follow(v, path, lambda x: [vtext(y, path) if isvar(y) else text(y, path) for y in x] if isinstance(x, L) else texts(x, path), True)
def conditions(D):
    for r, path in VARS: r["vars"] = [{**x, "w": w} for x in r["vars"] for w in [cond(x["w"], path, D)] if w is not None]
def texts(v, path):
    if v is None or v == "": return []
    return [text(x, path) for x in v] if isinstance(v, L) else [text(v, path)]
def items(v, path):
    """a list of maps; a map of maps counts too: {post: {name: ..}} becomes [{id: post, name: ..}]"""
    if v is None or v == "": return []
    if isinstance(v, M) and v and all(isinstance(x, M) for x in v.values()): return [mk(M, {"id": mk(S, k, x.line), **x}, x.line) for k, x in v.items()]
    if isinstance(v, M): return [v]
    if not isinstance(v, L): bad(path, "should be a list", v.line); return []
    out = []
    for x in v:
        if isinstance(x, M): out.append(x)
        elif isinstance(x, S): out.append(mk(M, {"": x}, x.line))
    return out
def keys(m, kind, path):
    for k in m:
        if k and k not in KEYS[kind]: bad(path, f"unknown key `{k}`{hint(k, KEYS[kind])}", getattr(m[k], "line", m.line))
def obj(v, kind, path, main):
    """a map; plain text stands for its main key"""
    if v is None or v == "": return None
    if isinstance(v, L): bad(path, "should be `key: value` pairs, not a list", v.line); return None
    if isinstance(v, S): return mk(M, {main: v}, v.line)
    keys(v, kind, path); return v
def num(t):
    """the first number in a text: R$1,640 -> 1640, 4k -> 4000, 1/2 -> 0.5"""
    if t is None: return None
    t = str(t).replace("½", ".5").replace("−", "-")
    if PT: t = re.sub(r"(?<=\d) mil\b", "k", re.sub(r"(?<=\d),(?=\d)", ".", re.sub(r"(?<=\d)\.(?=\d{3}(?!\d))", "", t)))       # 1.640,50
    m = re.search(r"(-?)(?:R\$|\$|€|£)?\s*(\d[\d,]*\.?\d*|\.\d+)(?:/(\d+))?\s*([kKM](?![a-zA-Z]))?", t)
    if not m: return None
    n = float(m[2].replace(",", "")); n = n / float(m[3]) if m[3] and float(m[3]) else n
    n *= {"k": 1e3, "K": 1e3, "M": 1e6}.get(m[4], 1) * (-1 if m[1] else 1); return int(n) if n == int(n) else n
def number(v, path, default=None):
    if v is None: return default
    n = num(text(v, path))
    if n is None: bad(path, f"{str(v)!r} is not a number", getattr(v, "line", 0)); return default
    return n
yes = lambda v: str(v).lower() in ("true", "yes", "1", "on")
def mark(t):
    """a trailing ! is a problem, a trailing * the main one"""
    t = t.strip(); return (t[:-1].strip(), {"!": "x", "*": "k"}[t[-1]]) if len(t) > 1 and t[-1] in "!*" else (t, "")

# ------------------------------------------------------------------ icons
LIB = json.load(open(os.path.join(HERE, "icons.json"), encoding="utf-8")); used = {}
SYN = dict(robot="bot", ai="sparkles", agent="bot", money="banknote", email="mail", letter="mail", person="user", people="users", human="user", photo="image", picture="image", delete="trash-2", remove="trash-2", time="clock", world="globe", web="globe", website="globe", browser="app-window", window="app-window", chat="message-square", message="message-square", talk="message-circle", warning="triangle-alert", danger="triangle-alert", error="circle-x", ok="check", yes="check", no="x", stop="octagon-x", idea="lightbulb", document="file-text", page="file-text", doc="file-text", question="circle-question-mark", help="circle-question-mark", fast="zap", speed="gauge", slow="turtle", price="tag", cost="coins", cash="banknote", bike="bike", shop="store", cart="shopping-cart", box="package", parcel="package", server="server", computer="monitor", mobile="smartphone", cellphone="smartphone", happy="smile", sad="frown", angry="angry", team="users", secret="key-round", security="shield", script="scroll-text", loop="repeat", memory="brain", skill="graduation-cap", tool="wrench", test="flask-conical", chart="chart-column", coffee="coffee", date="calendar", arrow="arrow-right", github="github", home="house", settings="settings", sound="volume-2", voice="mic", write="pencil", edit="pencil", read="book-open", look="eye", growth="trending-up", drop="trending-down")
def icon(name, path, line=0):
    n = re.sub(r"[\s_]+", "-", name.strip()); n = n if n in LIB["icons"] or n in LIB["alias"] else re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", n).lower()
    n = LIB["alias"].get(n, n)
    if n not in LIB["icons"]:
        near = [SYN[n]] if n in SYN else []
        parts = [p for p in n.split("-") if len(p) > 2]
        near += [i for i in close(n, LIB["icons"], 3) if i not in near]
        near += sorted((i for i in LIB["icons"] if set(parts) & set(i.split("-")) and i not in near), key=len)[:3]
        near += [SYN[p] for p in parts if p in SYN and SYN[p] not in near]
        near = near[:5]; use = near[0] if near else "circle-question-mark"
        bad(path, f"no icon `{name}`; closest: {', '.join(near) or 'none'}. Drew `{use}`", line); n = use
    used[n] = LIB["icons"][n]; return n

# ------------------------------------------------------------------ pictures
PICS = "people icons flow bars parts share time layers screen chat code files svg img html".split()
HTML = []                                                                  # every live page once: {src, w, h, name}
def asset(ref, folder, path):
    """a local file as part of the page, so that a sandboxed frame can show it"""
    import base64, mimetypes
    from urllib.parse import unquote
    if re.match(r"(?i)([a-z][a-z0-9+.-]*:|//|#|$)", ref): return None
    f = os.path.join(folder, unquote(re.split(r"[?#]", ref)[0]))
    if not os.path.isfile(f): bad(path, f"the HTML uses `{ref}`, and there is no such file in {folder}"); return None
    return f, "data:%s;base64,%s" % (mimetypes.guess_type(f)[0] or "application/octet-stream", base64.b64encode(open(f, "rb").read()).decode())
def markup(v, path):
    """HTML written in the round, or the name of a file beside it"""
    t = text(v, path); folder = ROOT
    if not t: return ""
    if "<" not in t:
        f = os.path.abspath(os.path.join(ROOT, os.path.expanduser(t)))
        if not os.path.isfile(f): bad(path, f"no file at {f}" if re.search(r"\.\w+$", t) else f"{t!r} is neither HTML nor the name of an HTML file", getattr(v, "line", 0)); return ""
        t = open(f, encoding="utf-8", errors="replace").read(); folder = os.path.dirname(f)
        if not t.strip(): bad(path, f"{f} is empty", getattr(v, "line", 0))
    def css(m):
        r = asset(m[2], folder, path); return f'url("{r[1]}")' if r else m[0]
    def tag(m):
        r = asset(m[3], folder, path)
        if not r: return m[0]
        body = lambda: open(r[0], encoding="utf-8", errors="replace").read()
        if m[1].lower() == "link": return "<style>" + re.sub(r"url\(([\"']?)([^)\"']+)\1\)", css, body()) + "</style>" if "stylesheet" in m[0] else m[0]
        if m[1].lower() == "script": return "<script>" + body().replace("</script", "<\\/script") + "</script"+">" if "module" not in m[0] else m[0].replace(m[3], r[1])
        return m[0].replace(m[3], r[1])
    t = re.sub(r"(?is)<(script)\b([^>]*?)\bsrc=[\"']([^\"']+)[\"'][^>]*>\s*</script>", tag, t)
    t = re.sub(r"(?is)<(link)\b([^>]*?)\bhref=[\"']([^\"']+)[\"'][^>]*>", tag, t)
    t = re.sub(r"(?is)<(img|source|video|audio|input)\b([^>]*?)\bsrc=[\"']([^\"']+)[\"'][^>]*>", tag, t)
    return re.sub(r"(?i)url\(([\"']?)(?!data:)([^)\"'#]+)\1\)", css, t)
def live(v, path, size=None, name=""):
    """its number in HTML, or None"""
    if isinstance(v, M): size = v.get("size", size); [bad(path, f"unknown key `{k}`; there is: html, size", v.line) for k in v if k not in ("html", "size")]; v = v.get("html")
    src = markup(v, path); w = h = 0
    if not src: return None
    if size:
        m = re.fullmatch(r"\s*(\d+)\s*(?:[x×]\s*(\d+))?\s*(?:px)?\s*", text(size, path))
        if m: w, h = int(m[1]), int(m[2] or 0)
        else: bad(path, f"`size` is width x height, like 390x844, not {size!r}", getattr(size, "line", 0))
    x = dict(src=src, w=w, h=h, name=name)
    for i, y in enumerate(HTML):
        if (y["src"], y["w"], y["h"]) == (src, w, h): return i
    HTML.append(x); return len(HTML) - 1
MOODS = ["happy", "ok", "sad", "angry"]; LOOKS = {}; SHOWN = set()
def look(name):
    """one look per name: the same in every picture and every round, unless two names of a page would look alike"""
    n = name.lower()
    if n not in LOOKS: i = int(hashlib.sha1(n.encode()).hexdigest(), 16) % 12; LOOKS[n] = -1 if n == "you" else next((j % 12 for j in range(i, i + 12) if j % 12 not in LOOKS.values()), i)
    return LOOKS[n]
def pairs(v, path):
    if isinstance(v, M): return [(k, text(x, path)) for k, x in v.items()]
    out = []
    for x in v if isinstance(v, L) else [v]:
        if isinstance(x, M): out += [(k, text(y, path)) for k, y in x.items()]
        else: a, _, b = str(x).partition(":"); out.append((a.strip(), b.strip()))
    return out
def pic(v, path, outdir):
    if v is None or v == "": return None
    if isinstance(v, S):
        k, s, r = str(v).partition(":")
        if s and k.strip() in PICS: v = mk(M, {k.strip(): mk(S, r.strip(), v.line)}, v.line)
        else: bad(path, f"a picture is written {{kind: content}}, for example {{icons: [mail]}}. Kinds: {', '.join(PICS)}", v.line); return None
    if isinstance(v, L) and v and all(isinstance(x, M) and set(x) & set(PICS) for x in v):      # two pictures side by side
        if len(v) > 2: bad(path, f"{len(v)} pictures; two fit side by side, the rest is left out", v.line)
        l = [q for q in (pic(x, f"{path}[{i + 1}]", outdir) for i, x in enumerate(v[:2])) if q]
        return dict(k="two", l=l) if len(l) > 1 else l[0] if l else None
    if isinstance(v, L): v = mk(M, {"icons": v}, v.line)
    k = next((k for k in v if k in PICS), None)
    for x in v:
        if x == "size" and k == "html": continue
        if x not in PICS: bad(path, f"no picture `{x}`{hint(x, PICS)}", v.line)
        elif x != k: bad(path, f"one picture at a time: `{x}` is left out", v.line)
    if not k: return None
    c = v[k]; line = getattr(c, "line", v.line); p = f"{path}.{k}"
    if c == "" or c == []: bad(p, "is empty", line); return None
    if k == "html":
        n = live(c, p, v.get("size")); return None if n is None else dict(k=k, h=n)
    if k == "people":
        out = []
        for x in texts(c, p):
            ics = re.findall(r"\[([^\]]+)\]", x); m = re.match(r"\s*(?:(\w+)\s+)?([^:(]+?)\s*(?:\(([^)]*)\))?\s*(?::\s*(.*))?$", re.sub(r"\s*\[[^\]]+\]", "", x).strip()); mood = "ok"
            if not m: bad(p, f"can't read {x!r}. Write `sad Bia (in Recife): I can't have it [package]`", line); continue
            nm = m[2]
            if m[1] and m[1].lower() in MOODS: mood = m[1].lower()
            elif m[1]:
                nm = f"{m[1]} {nm}"
                if m[1].islower() and close(m[1], MOODS): bad(p, f"no mood `{m[1]}`{hint(m[1], MOODS)}", line)
            l = []
            for i in ics: n, _, cap = i.partition(":"); n, mm = mark(n); l.append(dict(i=icon(n, p, line), t=cap.strip(), m=mm))
            say = (m[4] or "").strip().strip('"')
            if len(say) > 70: bad(p, f"{nm} says {len(say)} characters; up to 70 fit in a bubble", line)
            SHOWN.add(nm); out.append(dict(mood=mood, t=nm, n=m[3] or "", s=say, l=l[:2], c=look(nm)))
        if len(out) > 2: bad(p, f"{len(out)} people; one or two fit", line)
        return dict(k=k, l=out[:2]) if out else None
    if k == "icons":
        out = []
        for x in texts(c, p):
            n, _, cap = x.partition(":"); n, m = mark(n); cap = cap.strip()
            if not m and cap: cap, m = mark(cap)
            out.append(dict(i=icon(n, p, line), t=cap, m=m))
        if len(out) > 6: bad(p, f"{len(out)} icons are too many to read; 1 to 5 work", line)
        return dict(k=k, l=out)
    if k == "flow":
        s = " > ".join(texts(c, p)) if isinstance(c, L) else text(c, p); out = []
        for i, part in enumerate(re.split(r"\s*(<>|<->|->|→|>)\s*", s)):
            if i % 2: out[-1]["a"] = "<>" if "<" in part else ">"; continue
            m = re.match(r"\s*(?:\[([^\]]+)\])?\s*(.*)", part); t, mk_ = mark(m[2]) if m[2] else ("", "")
            ic = m[1] or ""
            if ic and not mk_: ic, mk_ = mark(ic)
            if not ic and not t: bad(p, "an arrow has nothing on one side", line)
            out.append(dict(i=icon(ic, p, line) if ic else "", t=t, m=mk_, a=""))
        if len(out) < 2: bad(p, 'needs at least two steps: "[user] You > [bot] Agent"', line)
        if len(out) > 6: bad(p, f"{len(out)} steps are too many to read; 2 to 5 work", line)
        return dict(k=k, l=out)
    if k in ("bars", "parts"):
        out = []
        for a, b in pairs(c, p):
            t, m = mark(a); n = num(b)
            if n is None or n < 0: bad(p, f"`{a}: {b}` needs a number from 0 up", line); n = 0
            out.append(dict(t=t, v=b, n=n, m=m))
        u = {re.sub(r"[\d.,\s½−-]+|(?<=\d)[kKM]", "", x["v"]) for x in out}
        if len(u) > 1: bad(p, f"mixes units ({', '.join(sorted(x or 'plain number' for x in u))}), so the lengths would mislead; compare one thing", line)
        if not any(x["n"] for x in out): bad(p, "every value is 0, so there is nothing to draw", line)
        return dict(k=k, l=out)
    if k == "share":
        m = re.match(r"\s*(\S*\d\S*)\s*(?:of|out of|/|de)\s*(\S*\d\S*)\s*(.*)", text(c, p)); a, b = (num(m[1]), num(m[2])) if m else (None, None)
        if not m or not b or a is None: bad(p, f"{str(c)!r} should read like `42 of 340`", line); return None
        if a > b: bad(p, f"{m[1]} of {m[2]}: the part is bigger than the whole", line)
        return dict(k=k, a=a, b=b, ta=m[1], tb=m[2], t=m[3])
    if k == "time": return dict(k=k, l=[dict(zip(("t", "m"), mark(a)), x=b) for a, b in pairs(c, p)])
    if k == "layers":
        if len(texts(c, p)) > 6: bad(p, "more than 6 layers can't be read", line)
        return dict(k=k, l=[dict(zip(("t", "m"), mark(x))) for x in texts(c, p)])
    if k == "screen":
        out = []
        for x in (c if isinstance(c, L) else str(c).split("\n")):
            x = text(x, p).strip(); r = re.match(r"([(\[])([ xX*•]?)([)\]])\s+(.+)", x)
            if not x: continue
            if re.fullmatch(r"-{3,}", x): out.append(dict(k="hr", t=""))
            elif re.match(r"#+\s", x): out.append(dict(k="h", t=x.lstrip("# ")))
            elif r: out.append(dict(k="r" if r[1] == "(" else "c", on=bool(r[2].strip()), t=r[4]))
            elif re.fullmatch(r"~.*~", x): out.append(dict(k="img", t=x.strip("~ ")))
            elif re.fullmatch(r"_{2,}.*", x): out.append(dict(k="in", t=x.strip("_ ")))
            elif re.fullmatch(r"(\[[^\]]+\]\s*)+", x): out.append(dict(k="b", l=re.findall(r"\[([^\]]+)\]", x)))
            else: out.append(dict(k="t", t=x))
        return dict(k=k, l=out)
    if k == "chat":
        out = []
        for a, b in pairs(c, p):
            if not b: bad(p, f"{a!r} should read `you: ...` or `me: ...`", line)
            w = a.lower(); out.append(dict(w=w if w in ("you", "me") else "x", n=a, t=b or a))
        return dict(k=k, l=out)
    if k == "code": return dict(k=k, t="\n".join(texts(c, p)))
    if k == "files":
        out = []
        raw = c if isinstance(c, L) else str(c).split("\n")
        for x in raw:
            x = text(x, p) if isinstance(x, M) else INDENT.get((getattr(x, "line", 0), str(x)), str(x))
            n, m = mark(x.strip()); out.append(dict(d=(len(x) - len(x.lstrip())) // 2, t=n, m=m, f=n.endswith("/")))
        icon("folder", p); icon("file", p); return dict(k=k, l=out)
    if k == "svg":
        t = text(c, p)
        if "<" not in t: bad(p, "is no SVG", line); return None
        return dict(k=k, t=t if "<svg" in t else f'<svg viewBox="0 0 240 112">{t}</svg>')
    if k == "img":
        f = text(c, p)
        if re.match(r"(https?|data):", f): return dict(k=k, t=f)
        full = os.path.abspath(os.path.join(ROOT, os.path.expanduser(f)))
        if not os.path.exists(full): bad(p, f"no picture at {full}", line); return None
        from urllib.parse import quote; return dict(k=k, t=quote(os.path.relpath(full, outdir)))

# ------------------------------------------------------------------ the round
KINDS = ["one", "many", "rank", "scale", "open", "yes", "free"]
def cond(v, path, D):
    """`ship = local & launch.guess = all` -> [[id, guess?, op, value], ..]; None when it names nothing"""
    s = text(v, path); line = getattr(v, "line", 0); out = []
    if not s: bad(path, "needs a `when`", line); return None
    for part in re.split(r"\s*(?:&&?|\band\b)\s*", s):
        m = re.fullmatch(r"\s*([\w-]+)(\.guess)?\s*(!=|<=|>=|==?|<|>|\bhas\b|\blacks\b)\s*(.+?)\s*", part)
        if not m: bad(path, f"can't read {part!r}. Write `id = option`, `id != option`, `id.guess = answer`, `id has item`, `id lacks item`, `id < 90`", line); return None
        i, g, op, val = m[1], bool(m[2]), m[3].replace("==", "="), m[4].strip("\"'")
        if i not in D: bad(path, f"no decision `{i}`{hint(i, D)}", line); return None
        d = D[i]; kind = d["kind"]
        if g:
            ids = [a["id"] for a in d["guess"]["ans"]] if d["guess"] else []
            if not ids: bad(path, f"`{i}` has no guess with answers", line); return None
            if val not in ids: bad(path, f"`{i}` has no answer `{val}`{hint(val, ids)}", line); return None
            if op not in ("=", "!="): bad(path, f"an answer is compared with = or !=, not `{op}`", line); return None
        elif kind == "scale":
            if op in ("has", "lacks") or num(val) is None: bad(path, f"`{i}` is a number: compare it like `{i} < {d['scale']['max']}`", line); return None
            val = num(val)
        elif kind in ("open", "free"): bad(path, f"`{i}` is {'an open question' if kind == 'open' else 'a free step'}; its answer can't be compared", line); return None
        else:
            ids = d["keys"] if kind != "yes" else ["yes", "no"]
            if val not in ids: bad(path, f"`{i}` has no option `{val}`{hint(val, ids)}", line); return None
            if kind == "many" and op in ("=", "!=", "has", "lacks"): op = {"=": "has", "!=": "lacks"}.get(op, op)
            elif op not in ("=", "!="): bad(path, f"`{op}` doesn't work on `{i}`; use = or !=" + (" (= means: in first place)" if kind == "rank" else ""), line); return None
        out.append([i, g, op, val])
    return out

def value(m, d, path):
    """what a pick or a shift points at, in the form the kind needs"""
    kind = d["kind"]; line = m.line
    if kind in ("one", "yes"):
        v = text(m.get("id"), path) or None; ids = d["keys"] if kind == "one" else ["yes", "no"]
        if v and kind == "yes": v = {"true": "yes", "false": "no"}.get(v.lower(), v.lower())
        if v and v not in ids: bad(path, f"no option `{v}`{hint(v, ids)}", line); return None
        return v
    if kind in ("many", "rank"):
        raw = m.get("ids", m.get("id"))
        if raw is None: return None
        ids = [x.strip() for t in texts(raw, path) for x in t.split(",") if x.strip()]; ok = []
        for x in ids:
            if x not in d["keys"]: bad(path, f"no option `{x}`{hint(x, d['keys'])}", line)
            elif x not in ok: ok.append(x)
        if kind == "rank" and ids and set(ok) != set(d["keys"]):
            rest = [k for k in d["keys"] if k not in ok]; bad(path, f"the order leaves out {', '.join(rest)}; put at the end", line); ok += rest
        return ok
    if kind == "scale":
        v = number(m.get("at", m.get("id")), path); s = d["scale"]
        if v is not None and not s["min"] <= v <= s["max"]: bad(path, f"{v} is outside {s['min']} to {s['max']}", line); v = min(max(v, s["min"]), s["max"])
        return v
    if kind == "free":
        say = text(m.get("say"), path)
        if not say and m.get("data") is not None: bad(path, "`data` needs a `say`, the sentence for it", line)
        return dict(say=say, data=plain(m.get("data"))) if say else None
    return text(m.get("text", m.get("id")), path) or None
def plain(v):
    """data for the agent's own page: numbers and true/false as such"""
    if isinstance(v, M): return {str(k): plain(x) for k, x in v.items()}
    if isinstance(v, L): return [plain(x) for x in v]
    if isinstance(v, S) and re.fullmatch(r"-?(0|[1-9]\d*)(\.\d+)?|true|false|null", v): return json.loads(v)
    return v

def mark_value(raw, c, path, line):
    """a mark as {n: number to draw, t: text to show}. `6 = 2 to 6 days` draws 6 and shows the words"""
    s = text(raw, path)
    if s in ("", "?"): return dict(n=None, t="")
    m = re.match(r"\s*(\S*\d\S*)\s*=\s*(.+)", s); n = num(m[1] if m else s); t = m[2] if m else ""
    if n is None: bad(path, f"{s!r} needs a number to draw (`6 = 2 to 6 days` draws 6 and shows the words; `?` where you don't know)", line); return dict(n=None, t=s)
    if c["draw"] == "dots" and (n != int(n) or not 1 <= n <= 5): bad(path, f"dots go from 1 to 5, not {s}", line); n = min(5, max(1, round(n)))
    if not t and not re.fullmatch(r"-?[\d.,]+", s): t = s
    return dict(n=n, t=t)

AGREE = ["Do you agree?", "Você concorda?"]; CLOSER = ["Which is closer to you?", "Qual é mais a sua cara?"]
def decision(m, i, D, outdir):
    did = text(m.get("id"), f"decisions[{i + 1}]"); p = f"decisions.{did or i + 1}"
    if not did: did = re.sub(r"\W+", "-", text(m.get("tab"), p).lower()).strip("-") or f"d{i + 1}"; bad(p, f"needs an `id`; called it `{did}`", m.line)
    if not re.fullmatch(r"[\w-]+", did): n = re.sub(r"[^\w-]+", "-", did); bad(p, f"an id has letters, digits and - only; called it `{n}`", m.line); did = n
    if did in D: bad(p, "this id is used twice; the second one is left out", m.line); return
    keys(m, "decision", p); g = lambda k: m.get(k); kind = text(g("kind"), p) or "one"
    if kind not in KINDS: bad(p, f"no kind `{kind}`{hint(kind, KINDS)}. Drew it as `one`", m.line); kind = "one"
    d = dict(id=did, kind=kind, q=text(g("q"), p), tab=text(g("tab"), p), note=text(g("note"), p), do=vtext(g("do"), p + ".do"), keys=[], opts={}, crit={}, ck=[], guess=None, shifts=[], statement=text(g("statement"), p), pic=pic(g("pic"), p + ".pic", outdir), group=text(g("group"), p), _m=m, _p=p)
    D[did] = d
    if kind == "yes" and not d["statement"]:
        bad(p, "a `yes` needs a `statement` to agree with" + (f"; used `q`" if d["q"] else ""), m.line); d["statement"], d["q"] = d["q"], AGREE[PT]
    if not d["q"]:
        d["q"] = AGREE[PT] if kind == "yes" else d["tab"] or did
        if kind != "yes": bad(p, "has no question `q`", m.line)
    if not d["tab"]: d["tab"] = did.replace("-", " ").capitalize(); bad(p, "has no `tab`, its 1 to 3 words in the step bar", m.line)
    elif len(d["tab"]) > 24: bad(p + ".tab", f"{d['tab']!r} is too long for the step bar; 1 to 3 words", m["tab"].line)
    u = g("undo")
    if u is not None:
        if isinstance(u, S): u = mk(M, {"level": u} if re.fullmatch(r"[123]", u) else {"text": u}, u.line)
        u = obj(u, "undo", p + ".undo", "text") or {}; lv = number(u.get("level"), p + ".undo.level", 0)
        if u.get("level") is not None and lv not in (1, 2, 3): bad(p + ".undo", "level is 1 easy, 2 costly or 3 can't be undone", m.line); lv = 0
        d["undo"] = [lv, vtext(u.get("text"), p + ".undo")]
    # guess
    gm = obj(g("guess"), "guess", p + ".guess", "say")
    if gm:
        gp = p + ".guess"; ans = []
        for j, a in enumerate(items(gm.get("answers"), gp + ".answers")):
            aid = text(a.get("id"), gp) or f"a{j + 1}"; ap = f"{gp}.{aid}"; keys(a, "answer", ap); lb = text(a.get("label", a.get("")), ap); sy = text(a.get("say"), ap)
            if not lb: bad(ap, "needs a `label`, the words under the picture", a.line); lb = sy or aid
            if j and not sy: bad(ap, "needs a `say`: how it reads after \"because\" when they choose it. Used the label", a.line); sy = lb
            if aid in [x["id"] for x in ans]: bad(ap, "this answer id is used twice", a.line); aid += str(j)
            ans.append(dict(id=aid, label=lb, say=sy, pic=pic(a.get("pic"), ap + ".pic", outdir)))
        say = text(gm.get("say"), gp) or (ans[0]["say"] if ans else "")
        if not say: bad(gp, "needs a `say`: what you assume, as it reads after \"because\"", gm.line); say = ans[0]["label"] if ans else ""
        say = re.sub(r"(?i)^because\s+", "", say)
        if len(ans) == 1 or len(ans) > 4: bad(gp, f"has {len(ans)} answer{'s' * (len(ans) > 1)}; 2 to 4 work, your guess first", gm.line)
        if not ans: bad(gp, "needs `answers`, 2 to 4 with pictures, your guess first", gm.line)
        if ans:
            if ans[0]["say"] == "" or len(ans[0]["say"]) == 0: ans[0]["say"] = say
            if not text(gm.get("ask"), gp): bad(gp, "needs an `ask`, the question over the pictures", gm.line)
            if any(a["pic"] for a in ans) and not all(a["pic"] for a in ans): bad(gp, "some answers have a picture and some don't: " + ", ".join(a["id"] for a in ans if not a["pic"]), gm.line)
            d["guess"] = dict(say=say, because=re.sub(r"(?i)^because\s+", "", text(gm.get("because"), gp)), ask=text(gm.get("ask"), gp) or CLOSER[PT], keep=yes(gm.get("keep")), ans=ans)
    # criteria
    for j, c in enumerate(items(g("criteria"), p + ".criteria")):
        nm = text(c.get("name", c.get("")), p); cid = text(c.get("id"), p) or re.sub(r"\W+", "-", nm.lower()); cp = f"{p}.criteria.{cid}"; keys(c, "criterion", cp)
        dr = text(c.get("draw"), cp) or ("dots" if c.get("words") else "bar")
        if dr not in DRAWS: bad(cp, f"can't draw `{dr}`{hint(dr, DRAWS)}. Drew a bar", c.line); dr = "bar"
        w = texts(c.get("words"), cp)
        if dr == "dots" and w and len(w) != 5: bad(cp, f"`words` has {len(w)}; it needs 5, for 1 to 5 dots", c.line); w = []
        if w and dr != "dots": bad(cp, "`words` only go with `draw: dots`", c.line); w = []
        of = number(c.get("of"), cp + ".of")
        if not nm: bad(cp, "needs a `name`", c.line); nm = cid
        d["crit"][cid] = dict(name=nm, draw=dr, unit=text(c.get("unit"), cp), less=yes(c.get("less")), of=of, words=w); d["ck"].append(cid)
    if len(d["ck"]) > 3: bad(p, f"{len(d['ck'])} criteria; the page shows 3 at a time, so the rest is left out", m.line); d["ck"] = d["ck"][:3]
    # options
    os_ = items(g("options"), p + ".options")
    if kind in ("scale", "open", "yes", "free") and os_: bad(p, f"`{kind}` has no options; they are left out", m.line); os_ = []
    if kind in ("one", "many", "rank") and len(os_) < 2: bad(p, f"has {len(os_)} option{'s' * (len(os_) != 1)}; it needs at least 2 (or `kind: open` / `yes`)", m.line)
    if kind == "one" and len(os_) > 6: bad(p, f"has {len(os_)} options; more than 6 can't be compared at a glance", m.line)
    for j, o in enumerate(os_):
        nm = text(o.get("name", o.get("")), p); oid = text(o.get("id"), p) or re.sub(r"\W+", "-", nm.lower()).strip("-")[:24] or f"o{j + 1}"; op = f"{p}.options.{oid}"; keys(o, "option", op)
        if not re.fullmatch(r"[\w-]+", oid): n = re.sub(r"[^\w-]+", "-", oid); bad(op, f"an id has letters, digits and - only; called it `{n}`", o.line); oid = n
        if oid in d["opts"]: bad(op, "this option id is used twice; the second one is left out", o.line); continue
        if not nm: bad(op, "needs a `name`", o.line); nm = oid
        mm = o.get("marks") if isinstance(o.get("marks"), M) else mk(M, {}, o.line); marks = {}
        if o.get("marks") is not None and not isinstance(o.get("marks"), M): bad(op + ".marks", "should be {criterion: value}", o.line)
        for c in mm:
            if c not in d["crit"]: bad(op + ".marks", f"no criterion `{c}`{hint(c, d['crit'])}", mm.line)
        for c in d["ck"]:
            if c not in mm: bad(op + ".marks", f"no value for `{c}` (write `?` if you don't know)", mm.line)
            marks[c] = follow(mm.get(c), f"{op}.marks.{c}", lambda x: mark_value(x, d["crit"][c], f"{op}.marks.{c}", mm.line))
        d["keys"].append(oid)
        part = {}
        if o.get("part") is not None:
            if not isinstance(o["part"], M): bad(op + ".part", "should be {name of the part: file.html}", o.line)
            else: part = {str(k): text(v, f"{op}.part.{k}") if re.fullmatch(r"[\w -]+", str(v)) else markup(v, f"{op}.part.{k}") for k, v in o["part"].items()}   # a plain word is a setting for the stage's script
        d["opts"][oid] = dict(name=nm, part=part, what=vtext(o.get("what"), op + ".what"), pic=pic(o.get("pic"), op + ".pic", outdir), good=vtexts(o.get("good"), op + ".good"), bad=vtexts(o.get("bad"), op + ".bad"), more=vtext(o.get("more"), op + ".more"), marks=marks, do=vtext(o.get("do"), op + ".do"), takes=number(o.get("takes"), op + ".takes"), _moves=o.get("moves"), _line=o.line)
    wp = [k for k in d["keys"] if d["opts"][k]["pic"]]
    if wp and len(wp) < len(d["keys"]): bad(p, "some options have a picture and some don't: " + ", ".join(k for k in d["keys"] if k not in wp), m.line)
    # live html
    if g("stage") is not None: d["stage"] = live(g("stage"), p + ".stage", name=d["q"])
    if g("compare") is not None:
        d["compare"] = text(g("compare"), p)
        if d["compare"] not in ("side", "flip"): bad(p + ".compare", "is `side` (next to each other) or `flip` (one at a time, in the same place)", m.line); d["compare"] = "flip"
        elif not any(o["part"] or (o["pic"] or {}).get("k") == "html" for o in d["opts"].values()): bad(p + ".compare", "only works when options have a `part` or a `pic: {html: ..}`", m.line)
    if kind == "free":
        d["html"] = live(g("html"), p + ".html", g("size"), d["q"])
        if g("html") is None: bad(p, "a `free` step needs `html`, a file or the HTML itself", m.line)
        if d["html"] is None: d["html"] = len(HTML); HTML.append(dict(src="<p></p>", w=0, h=0, name=d["q"]))
        elif not re.search(r"\bdecide\s*\(", HTML[d["html"]]["src"]): bad(p + ".html", "never calls `decide({say: ..})`, so the page can't get an answer from it", m.line)
    elif g("html") is not None: bad(p, "`html` on a decision only works with `kind: free`; for a mockup use `pic: {html: ..}` on an option", m.line)
    # limit
    lm = obj(g("limit"), "limit", p + ".limit", "of")
    if lm and kind != "many": bad(p + ".limit", "only works with `kind: many`", lm.line)
    elif lm:
        of = number(lm.get("of"), p + ".limit.of")
        if of:
            d["limit"] = dict(of=of, unit=text(lm.get("unit"), p) or re.sub(r"^[\d.\s]+", "", text(lm.get("of"), p)))
            for k in d["keys"]:
                if d["opts"][k]["takes"] is None: bad(f"{p}.options.{k}", "needs `takes`, because the decision has a limit", d["opts"][k]["_line"]); d["opts"][k]["takes"] = 0
        else: bad(p + ".limit", "needs `of`: how much there is", lm.line)
    elif any(d["opts"][k]["takes"] is not None for k in d["keys"]): bad(p, "options have `takes` but the decision has no `limit: {of: .., unit: ..}`", m.line)
    # scale
    if kind == "scale":
        sp = p + ".scale"; s = obj(g("scale"), "scale", sp, "unit") or mk(M, {}, m.line); f = lambda k, z=None: number(s.get(k), f"{sp}.{k}", z)
        free = s.get("min") is None and s.get("max") is None; lo, hi = f("min", 0), f("max", 10)
        if free and not (s.get("left") and s.get("right")): bad(sp, "needs `min` and `max`, or `left` and `right` for a place between two ends", s.line)
        if hi <= lo: bad(sp, f"max {hi} must be more than min {lo}", s.line); hi = lo + 10
        st = f("step") or (1 if hi - lo <= 200 else round((hi - lo) / 100) or 1)
        if st <= 0 or st > hi - lo: bad(sp, f"step {st} doesn't fit between {lo} and {hi}", s.line); st = (hi - lo) / 10
        n = (hi - lo) / st
        if abs(n - round(n)) > 1e-6: hi2 = lo + int(n) * st; bad(sp, f"steps of {st} from {lo} don't end at {hi} but at {hi2:g}", s.line); hi = int(hi2) if hi2 == int(hi2) else hi2
        pts = []
        pt = s.get("points")
        if pt is not None and not isinstance(pt, M): bad(sp + ".points", "should be {99: \"what happens there\", 104: ..}", pt.line); pt = None
        for k, v in (pt or {}).items():
            x = num(k); pp = f"{sp}.points.{k}"
            if x is None: bad(pp, "the place on the scale must be a number", pt.line); continue
            if not lo <= x <= hi or abs((x - lo) / st - round((x - lo) / st)) > 1e-6: bad(pp, f"isn't on the scale ({lo} to {hi} in steps of {st})", pt.line); continue
            q = dict(at=x, t="", marks={}, parts=[])
            if isinstance(v, M):
                for c in v:
                    if c == "text": q["t"] = vtext(v[c], pp)
                    elif c == "parts": q["parts"] = (pic(mk(M, {"parts": v[c]}, v.line), pp, outdir) or {}).get("l", [])
                    elif c not in d["crit"]: bad(pp, f"no criterion `{c}`{hint(c, [*d['crit'], 'text', 'parts'])}", v.line)
                for c in d["ck"]:
                    if c not in v: bad(pp, f"no value for `{c}` (write `?` if you don't know)", v.line)
                    q["marks"][c] = follow(v.get(c), pp, lambda x: mark_value(x, d["crit"][c], pp, v.line))
            else:
                q["t"] = vtext(v, pp)
                if d["ck"]: q["marks"] = {c: dict(n=None, t="") for c in d["ck"]}; bad(pp, f"write the criteria: {{{', '.join(c + ': ..' for c in d['ck'])}}}", pt.line)
            pts.append(q)
        if d["ck"] and not pts: bad(p, "criteria on a scale need `points` with a value for each", m.line); d["ck"] = []
        cu = obj(s.get("cut"), "cut", sp + ".cut", "text"); cut = None
        if cu:
            b, a = number(cu.get("below"), sp + ".cut"), number(cu.get("above"), sp + ".cut")
            if (b is None) == (a is None): bad(sp + ".cut", "needs one of `below` or `above`, a number", cu.line)
            else: cut = dict(below=b, above=a, text=text(cu.get("text"), sp + ".cut"))
        d["scale"] = dict(min=lo, max=hi, step=st, unit=text(s.get("unit"), sp), left=text(s.get("left"), sp), right=text(s.get("right"), sp), free=free, points=sorted(pts, key=lambda q: q["at"]), cut=cut)
    elif g("scale") is not None: bad(p, "`scale` only works with `kind: scale`", m.line)
    d["starters"] = texts(g("starters"), p + ".starters")
    for k, w in (("starters", "open"), ("statement", "yes")):
        if g(k) is not None and kind != w: bad(p, f"`{k}` only works with `kind: {w}`", m.line)
    if d["pic"] and kind not in ("open", "yes"): bad(p, "`pic` on a decision only shows with `open` and `yes`; give pictures to the options or the answers", m.line)

DRAWS = ["bar", "dots", "people", "squares", "coins"]
def second(d, D):
    """what points at other decisions, once all of them are known"""
    m, p = d["_m"], d["_p"]; kind = d["kind"]
    def reco(x, path, base=None):
        sure = number(x.get("sure"), path + ".sure")
        if sure is not None and sure not in (1, 2, 3): bad(path, "`sure` is 1 to 3", x.line); sure = min(3, max(1, round(sure)))
        return dict(v=value(x, d, path), why=vtext(x.get("why"), path + ".why"), sure=sure, unless=follow(x.get("unless"), path + ".unless", lambda y: re.sub(r"(?i)^unless\s+", "", text(y, path))))
    pk = m.get("pick")
    if isinstance(pk, L): pk = mk(M, {"ids": pk}, pk.line)
    pk = obj(pk, "pick", p + ".pick", {"scale": "at", "open": "text", "free": "say"}.get(kind, "id"))
    d["pick"] = reco(pk, p + ".pick") if pk else dict(v=None, why="", sure=None, unless="")
    if d["pick"]["v"] is None:
        if kind == "yes" and pk: d["pick"]["v"] = "yes"
        elif kind in ("open", "free") or not pk and not d["ck"]: pass                 # a plain fact only they know: no suggestion
        elif not pk: bad(p, "compares the options but has no `pick`, so the page suggests nothing. Say what you recommend, or leave out the criteria", m.line)
        else: want = {"one": "id: ..", "many": "ids: [..]", "rank": "ids: [..]", "scale": "at: .."}[kind]; bad(p, f"has no pick I can use. Say what you recommend: `pick: {{{want}, why: ..}}`", (pk or m).line)
    if pk and not d["pick"]["why"]: bad(p + ".pick", "has no `why`", pk.line)
    if d.get("limit") and d["pick"]["v"]:
        t = sum(d["opts"][k]["takes"] for k in d["pick"]["v"])
        if t > d["limit"]["of"]: bad(p + ".pick", f"your own list takes {t:g} of {d['limit']['of']:g} {d['limit']['unit']}", pk.line)
    for j, x in enumerate(items(m.get("shifts"), p + ".shifts")):
        sp = f"{p}.shifts[{j + 1}]"; keys(x, "shift", sp); w = cond(x.get("when"), sp + ".when", D)
        if w is None: continue
        if any(c[0] == d["id"] and not c[1] for c in w): bad(sp, "depends on this decision's own pick, so it can never matter; use `.guess`, another decision or a clash", x.line); continue
        r = reco(x, sp); r["when"] = w; r["first"] = text(x.get("first"), sp)
        if r["first"] and r["first"] not in d["ck"]: bad(sp, f"`first`: no criterion `{r['first']}`{hint(r['first'], d['ck'])}", x.line); r["first"] = ""
        if r["v"] is None:
            r["v"] = d["pick"]["v"]
            if not any(x.get(k) for k in ("id", "ids", "at", "text", "first", "why")): bad(sp, "changes nothing: give it an `id`, `why` or `first`", x.line)
        elif not r["why"]: bad(sp, "has no `why`", x.line)
        d["shifts"].append(r)
    for k in d["keys"]:
        o = d["opts"][k]; o["moves"] = []; mv = o.pop("_moves"); ln = o.pop("_line")
        for x in items(mv, f"{p}.options.{k}.moves"):
            keys(x, "move", f"{p}.options.{k}.moves"); on = text(x.get("on"), p)
            if on and on not in D: bad(f"{p}.options.{k}.moves", f"no decision `{on}`{hint(on, D)}", x.line); on = ""
            t = text(x.get("text", x.get("")), p)
            if t: o["moves"].append(dict(on=on, text=t))
            else: bad(f"{p}.options.{k}.moves", "needs a `text`", ln)

def round_(m, outdir):
    keys(m, "file", "file"); D = {}; stage = live(m["stage"], "stage") if m.get("stage") is not None else None
    ds = items(m.get("decisions"), "decisions")
    if not ds: bad("decisions", "there are none", m.line)
    for i, x in enumerate(ds): decision(x, i, D, outdir)
    for d in D.values(): second(d, D)
    conditions(D)
    # every part has its place on the stage, or in a part that is put there
    for d in D.values():
        used_ = [(k, n) for k, o in d["opts"].items() for n in o["part"]]
        if not used_:
            if d.get("stage") is not None: bad(d["_p"], "has a `stage`, but no option has a `part` to put on it", d["_m"].line)
            continue
        S_ = d.get("stage") if d.get("stage") is not None else stage
        if S_ is None: bad(d["_p"], "options have a `part`, but there is no `stage` with it", d["_m"].line); [o.update(part={}) for o in d["opts"].values()]; continue
        there = set(re.findall(r"data-part=[\"']?([\w-]+)", " ".join([HTML[S_]["src"], *(h for e in D.values() for o in e["opts"].values() for h in o["part"].values())])))
        for n in dict.fromkeys(n for _, n in used_):
            if n not in there: bad(d["_p"], f"no `data-part=\"{n}\"` on the stage{hint(n, sorted(there))}", d["_m"].line)
    if stage is not None and not any(o["part"] for d in D.values() for o in d["opts"].values()): bad("stage", "no option has a `part` to put on it", 1)
    clashes = []
    for j, x in enumerate(items(m.get("clashes"), "clashes")):
        p = f"clashes[{j + 1}]"; keys(x, "clash", p); w = cond(x.get("when"), p + ".when", D); t = text(x.get("text"), p)
        if not t: bad(p, "needs a `text`: what doesn't fit", x.line)
        if w is None: continue
        if all(c[1] for c in w): bad(p, "only looks at guesses; one side must be a pick", x.line); continue
        clashes.append(dict(short=text(x.get("short"), p), when=w, text=t or "These don't fit together", on=list(dict.fromkeys(c[0] for c in w))))
    # an answer that moves nothing makes the question pointless
    seen = {(c[0], c[3]) for d in D.values() for s in d["shifts"] for c in s["when"] if c[1]} | {(c[0], c[3]) for x in [*clashes, *(dict(when=v["w"]) for r, _ in VARS for v in r["vars"])] for c in x["when"] if c[1]}
    negs = {c[0] for d in D.values() for s in d["shifts"] for c in s["when"] if c[1] and c[2] == "!="} | {c[0] for r, _ in VARS for v in r["vars"] for c in v["w"] if c[1] and c[2] == "!="}
    for d in D.values():
        for a in (d["guess"]["ans"][1:] if d["guess"] else []):
            if (d["id"], a["id"]) not in seen and d["id"] not in negs: bad(d["_p"] + ".guess", f"answer `{a['id']}` changes nothing: no shift or clash says `{d['id']}.guess = {a['id']}`", d["_m"].line)
    ctx = []
    for j, x in enumerate(m.get("context") if isinstance(m.get("context"), L) else [m["context"]] if m.get("context") else []):
        p = f"context[{j + 1}]"
        if isinstance(x, M) and not (set(x) & set(KEYS["context"])): x = text(x, p)
        if isinstance(x, M): keys(x, "context", p); ctx.append(dict(head=text(x.get("head"), p), text=text(x.get("text"), p), pic=pic(x.get("pic"), p + ".pic", outdir)))
        else: ctx.append(dict(head="", text=text(x, p), pic=None))
    if len(ctx) > 4: bad("context", f"{len(ctx)} blocks; 1 to 4 fit on the first screen", m["context"].line)
    if not m.get("title"): bad("title", "is missing", 1)
    calls = [dict(say=text(x.get("say", x.get("")), "calls"), why=text(x.get("why"), "calls")) for x in items(m.get("calls"), "calls") if keys(x, "call", "calls") is None]
    disagree(D, clashes)
    for d in D.values(): d.pop("_m"); d.pop("_p")
    return dict(stage=stage, title=text(m.get("title"), "title") or ["Decisions", "Decisões"][PT], ask=text(m.get("ask"), "ask"), context=ctx, settled=texts(m.get("settled"), "settled"), later=texts(m.get("later"), "later"), order=list(D), d=D, clashes=clashes, calls=calls)

STOP = set("about after again also because been before being both does dont each even every from have here into just know less like made make many more most much need only other over rather should some something such than that them then there these they thing things this those until very want what when where which while will with without would your youre youd nothing anything matters".split())
def stems(t): return {w[:5] for w in re.findall(r"[a-zà-ÿ0-9]+", re.sub(r"['’]", "", t.lower())) if len(w) > 3 and w not in STOP}
def disagree(D, clashes):
    """what happens when the person disagrees: every correction, every pick and every pair of picks, with the page's own rules"""
    first = {i: d["guess"]["ans"][0]["id"] for i, d in D.items() if d["guess"] and d["guess"]["ans"]}
    def world(a, d):
        busy = set(); memo = {}
        def rec(i):
            x = D[i]
            if i in busy: return x["pick"]
            top = not busy
            if top and i in memo: return memo[i]
            busy.add(i)
            try: r = next((s for s in x["shifts"] if all(ev(c) for c in s["when"])), x["pick"])
            finally: busy.discard(i)
            if top: memo[i] = r
            return r
        def ev(c):
            i, g, op, val = c; v = a.get(i, first.get(i)) if g else d[i] if i in d else rec(i)["v"]
            if v is None or v == []: return op == "lacks" and v == []
            if D[i]["kind"] == "rank" and not g: v = v[0]
            return {"=": lambda: v == val, "!=": lambda: v != val, "has": lambda: val in v, "lacks": lambda: val not in v, "<": lambda: v < val, ">": lambda: v > val, "<=": lambda: v <= val, ">=": lambda: v >= val}[op]()
        return rec, ev
    def picks(i):
        """the picks worth trying: every option, every item switched, a number on each side of what a condition asks"""
        d = D[i]; v = d["pick"]["v"]; k = d["kind"]
        if k == "one": return d["keys"]
        if k == "yes": return ["yes", "no"]
        if k == "many": return [[x for x in d["keys"] if (x in (v or [])) != (x == o)] for o in d["keys"]]
        if k == "rank": return [[o] + [x for x in (v or d["keys"]) if x != o] for o in d["keys"]]
        if k == "scale":
            s = d["scale"]; at = [c[3] for x in [*clashes, *(z for e in D.values() for z in e["shifts"])] for c in x["when"] if c[0] == i and not c[1]] + [c[3] for r, _ in VARS for x in r["vars"] for c in x["w"] if c[0] == i and not c[1]]
            return sorted({min(max(x, s["min"]), s["max"]) for y in at for x in (y - s["step"], y, y + s["step"])} | {s["min"], s["max"]}) if at else []
        return []
    def show(i, v):
        d = D[i]
        if d["kind"] == "many": b = d["pick"]["v"] or []; ch = [f"{'with' if x in v else 'without'} {x}" for x in d["keys"] if (x in v) != (x in b)]; return f"{i} {' and '.join(ch)}" if 0 < len(ch) < 3 else f"{i} = [{', '.join(v)}]"
        return f"{i} = {v[0] + ' first' if d['kind'] == 'rank' else v}"
    P = {i: picks(i) for i in D}; ids = list(D); found = {}; out = []; short = lambda t: t if len(t) < 64 else t[:60].rsplit(" ", 1)[0] + "…"
    fixes = [(i, x["id"]) for i in first for x in D[i]["guess"]["ans"][1:]]; one = [(i, v) for i in ids for v in P[i]]
    def calm(a, d, i): ev = world(a, d)[1]; return not any(any(x[0] == i and not x[1] for x in c["when"]) and all(ev(x) for x in c["when"]) for c in clashes)
    def test(a, d, said, deep=False):
        rec, ev = world(a, d)
        for n, c in enumerate(clashes):
            if not all(ev(x) for x in c["when"]): continue
            mine = list(dict.fromkeys(x[0] for x in c["when"] if not x[1] and x[0] not in d))
            if len(mine) == 1 and P[mine[0]] and not any(calm(a, {**d, mine[0]: v}, mine[0]) for v in P[mine[0]]): continue      # no option avoids it: the picks themselves collide
            if mine: note((n, tuple(show(i, rec(i)["v"]) for i in mine)), said, deep)
        for i, x in D.items():
            if x.get("limit") and i not in d and rec(i)["v"]:
                t = sum(x["opts"][k]["takes"] for k in rec(i)["v"])
                if t > x["limit"]["of"] and rec(i) is not x["pick"]: note((i, f"{t:g}"), said, deep)
    def note(k, said, deep):
        if k not in found: found[k] = [deep, []]
        if found[k][0] == deep and said not in found[k][1]: found[k][1].append(said)
    test({}, {}, "")
    for i, x in fixes: test({i: x}, {}, f"{i}.guess = {x}")
    for i, v in one: test({}, {i: v}, show(i, v))
    for n, (i, v) in enumerate(one):
        for k, w in one[n + 1:]:
            if k != i: test({}, {i: v, k: w}, f"{show(i, v)} & {show(k, w)}", True)
    for k, (deep, said) in found.items():
        when = "from the start" if "" in said else "after " + ", or ".join(f"`{s}`" for s in said[:3]) + (f" and {len(said) - 3} more" if len(said) > 3 else "")
        if isinstance(k[0], str): out.append((D[k[0]]["_m"].line, k[0], f"{when} the page suggests a list that takes {k[1]} of {D[k[0]]['limit']['of']:g}")); continue
        c = clashes[k[0]]; i = next(x[0] for x in c["when"] if not x[1] and show(x[0], 0 if D[x[0]]["kind"] not in ("many", "rank") else D[x[0]]["keys"]).split(" ")[0] == k[1][0].split(" ")[0])
        out.append((D[i]["_m"].line, i, f"{when} the page still suggests {' and '.join(f'`{x}`' for x in k[1])}, which clashes: \"{short(c['text'])}\" Add a shift" + (f" to `{i}`" if len(k[1]) == 1 else "")))
    now = lambda t, ev: next((v["t"] for v in t["vars"] if all(ev(c) for c in v["w"])), t["t"]) if isinstance(t, dict) else t
    state = lambda a, d: (lambda w: ([{**x, "why": now(x["why"], w[1]), "unless": now(x["unless"], w[1])} for x in map(w[0], ids)], [all(w[1](x) for x in c["when"]) for c in clashes] + [str(now(t, w[1])) for t, _ in VARS]))(world(a, d))
    diff = lambda p, q: p[1] != q[1] or any(any(x.get(k) != y.get(k) for k in ("v", "why", "sure", "unless")) or (x.get("first") or "") != (y.get("first") or "") for x, y in zip(p[0], q[0]))
    base = [({}, state({}, {}))] + [({i: v}, state({}, {i: v})) for i, v in one]
    named = {c[0] for d in D.values() for s in d["shifts"] for c in s["when"] if c[1]} | {c[0] for x in clashes for c in x["when"] if c[1]} | {c[0] for r, _ in VARS for x in r["vars"] for c in x["w"] if c[1]}
    stale = {}
    for i, x in fixes:
        if i in named and not any(diff(s, state({i: x}, d)) for d, s in base): out.append((D[i]["_m"].line, i, f"the correction `{i}.guess = {x}` changes nothing anywhere, also not after a pick: an earlier shift hides it, or it says the same"))
        old = stems(D[i]["guess"]["say"]); w = world({i: x}, {})
        for k in ids:
            r = w[0](k)
            for f in ("why", "unless"):
                said = now(r.get(f), w[1]) or ""; hit = old & stems(said)
                if len(hit) > 1 and len(hit) * 2 >= len(old): stale.setdefault((k, f, said, i), []).append(x)
    for (k, f, t, i), l in stale.items(): out.append((D[k]["_m"].line, k, f"after the correction {' or '.join(f'`{i}.guess = {x}`' for x in l)} its `{f}` still says what they just corrected: \"{short(t)}\" Add a shift with another `{f}`"))
    for ln, i, msg in out[:18]: bad(f"decisions.{i}", msg, ln)
    if len(out) > 18: bad("decisions", f"{len(out) - 18} more like these when the person disagrees")

def proper(o, acc):
    """words written with a capital in the middle of a sentence are names; the page keeps their capital"""
    if isinstance(o, str): acc.update(re.findall(r"(?<=[a-zà-ÿ,;] )([A-ZÀ-Ý][\w'’-]*)", o))
    elif isinstance(o, dict): [proper(v, acc) for k, v in o.items() if k not in ("i", "k", "when", "part", "data")]
    elif isinstance(o, list): [proper(v, acc) for v in o]
    return acc

INDENT = {}
def indents(n):
    """`files` needs the leading spaces the reader strips"""
    if isinstance(n, yaml.ScalarNode):
        if n.value[:1] == " ": INDENT[(n.start_mark.line + 1, show(n.value).strip())] = show(n.value).rstrip()
    else:
        for c in n.value: [indents(x) for x in c] if isinstance(c, tuple) else indents(c)

def look_at(page, data):
    """every step in a headless browser: one line per fault, and one sheet with all of them"""
    import subprocess, tempfile, shutil, glob
    from urllib.parse import quote
    ab = shutil.which("agent-browser") or next(iter(sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/*/bin/agent-browser")), reverse=True)), None)
    if not ab: bad("look", "agent-browser isn't installed, so nobody looked at the page"); return
    env = {**os.environ, "PATH": os.path.dirname(ab) + os.pathsep + os.environ.get("PATH", "")}; ses = [ab, "--session", f"look-{os.getpid()}"]
    steps = [("_start", 1, "Start")]
    for i in data["order"]:
        d = data["d"][i]; steps += [(i, 0, f"{d['tab']}: the question")] if d["guess"] else []; steps.append((i, 1, f"{d['tab']}: the options" if d["keys"] else d["tab"]))
        steps += [(i, k, f"{d['tab']}: {d['opts'][k]['name']}") for k in d["keys"] if d["opts"][k].get("part") or (d["opts"][k].get("pic") or {}).get("k") == "html"]   # every option of a live mockup
    steps.append(("_end", 1, "Your answers, with every suggestion taken")); shots = []; faulty = set()
    with tempfile.TemporaryDirectory() as tmp:
        cmds = [["open", "file://" + quote(page)], ["set", "viewport", "1440", "900"], ["eval", open(os.path.join(HERE, "look.js"), encoding="utf-8").read()]]
        for n, (i, o, _) in enumerate(steps): cmds += [["eval", f"SHOW({json.dumps(i)},{o})" if isinstance(o, int) else f"PEEK({json.dumps(i)},{json.dumps(o)})"], ["screenshot", f"{tmp}/{n}.png"]]
        cmds.append(["errors"])
        try:
            r = subprocess.run([*ses, "batch", "--json"], input=json.dumps(cmds), capture_output=True, text=True, env=env)
            try: res = json.loads(r.stdout)
            except ValueError: bad("look", f"the browser gave no answer: {(r.stderr or r.stdout).strip()[-300:]}"); return
        finally: subprocess.run([*ses, "close"], capture_output=True, env=env)
        for x in res[:3]:
            if not x.get("success"): bad("look", f"the page didn't work: {str(x.get('error')).splitlines()[0]}"); return
        errs = [str(e.get("text") or e.get("message") or e) if isinstance(e, dict) else str(e) for e in (res[-1].get("result") or {}).get("errors") or []]
        for e in dict.fromkeys(e.split("\n")[0] for e in errs): bad("look", f"script error: {e}")
        if not (res[2].get("result") or {}).get("result"): bad("look", "the page's script didn't start, so there is nothing to look at"); return
        for n, (i, o, t) in enumerate(steps):
            x, y = res[3 + 2 * n], res[4 + 2 * n]
            said = (x.get("result") or {}).get("result") if x.get("success") else [f"script error: {x.get('error')}"]
            if said == "same": continue
            for f in said or []: bad(f"look, {t}", f); faulty.add(n)
            if y.get("success"): shots.append((n, t, f"{tmp}/{n}.png"))
        sheet(shots, faulty, lookfile(page))

def lookfile(page):
    b = os.path.splitext(page)[0]; return os.path.join(os.path.dirname(page), "look.jpg") if os.path.basename(b) == "index" else b + "-look.jpg"
def sheet(shots, faulty, out):
    from PIL import Image, ImageDraw, ImageFont
    cols = 2 if len(shots) <= 8 else 3; gap = 10; w = (1500 - gap * (cols + 1)) // cols; h = w * 900 // 1440; cap = 24
    im = Image.new("RGB", (1500, -(-len(shots) // cols) * (h + cap + gap) + gap), "#5b6664"); dr = ImageDraw.Draw(im); lato = "/usr/share/fonts/truetype/lato/Lato-Regular.ttf"; font = ImageFont.truetype(lato, 15) if os.path.exists(lato) else ImageFont.load_default(15)
    for k, (n, t, f) in enumerate(shots):
        x, y = gap + k % cols * (w + gap), gap + k // cols * (h + cap + gap); s = Image.open(f).convert("RGB").crop((0, 0, 1440, 900)).resize((w, h), Image.LANCZOS)
        dr.text((x, y + 2), t + ("  (see the message)" if n in faulty else ""), fill="#ffd7c9" if n in faulty else "#fff", font=font); im.paste(s, (x, y + cap))
        if n in faulty: dr.rectangle((x - 3, y + cap - 3, x + w + 2, y + cap + h + 2), outline="#ff5a2b", width=3)
    im.save(out, quality=82); print(out)

def main():
    global ROOT
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("round", nargs="?"); a.add_argument("-o", "--out"); a.add_argument("--check", action="store_true", help="only look for problems"); a.add_argument("--look", action="store_true", help="check every step in a browser and write look.jpg"); a.add_argument("--words", action="store_true", help="list the words of the page"); a = a.parse_args()
    if a.words: print("words:\n" + "\n".join(f"  {json.dumps(k, ensure_ascii=False)}: " for k in json.load(open(os.path.join(HERE, "pt-BR.json"), encoding="utf-8")))); return
    if not a.round: sys.exit("which round? render.py ROUND.yaml")
    src = os.path.abspath(a.round); ROOT = os.path.dirname(src); out = os.path.abspath(a.out) if a.out else os.path.join(ROOT, "index.html")
    if os.path.isdir(out) or not os.path.splitext(out)[1]: out = os.path.join(out, "index.html")
    if out == src: sys.exit("the page would overwrite the round file; choose another -o")
    try: raw = open(src, encoding="utf-8").read()
    except (OSError, UnicodeDecodeError) as e: sys.exit(f"can't read {src}: {e}")
    global PT; lang = re.search(r"(?m)^lang:[ \t]*[\"']?([\w-]+)", raw); lang = lang[1] if lang else "en"; PT = lang.lower().startswith("pt")
    table = json.load(open(os.path.join(HERE, "pt-BR.json"), encoding="utf-8"))
    s, node = compose(raw); data = None
    if node is not None:
        m = build(node, s); indents(node)
        if isinstance(m, M): data = round_(m, os.path.dirname(out))
        else: bad("file", "should start with keys like `title:` and `decisions:`", 1)
    elif not problems: bad("file", "is empty")
    if data:
        w = m.get("words") if isinstance(m.get("words"), M) else {}
        for k in w:
            if k not in table: bad("words", f"the page has no {str(k)!r}{hint(k, table)}", m["words"].line)
        data["lang"] = "pt-BR" if lang.lower() in ("pt", "pt-br") else lang; data["words"] = {**(table if PT else {}), **{str(k): str(v) for k, v in w.items()}}; data["html"] = HTML
        left = [k for k in table if k not in data["words"]]
        if not PT and not lang.lower().startswith("en") and left: bad("lang", f"{lang}: {len(left)} of {len(table)} page words are still in English. `render.py --words` lists them; translate them under `words:`")
    def tell(l):
        for ln, p, msg in sorted(dict.fromkeys(l), key=lambda x: x[0]): print(f"line {ln}  {p}: {msg}" if ln else f"{p}: {msg}", file=sys.stderr)
    tell(problems); told = len(problems)
    if data and data["order"] and not a.check:
        data["names"] = sorted(proper(data, set()) | {w.split()[0] for w in SHOWN}); data["key"] = hashlib.sha1((out + data["title"]).encode()).hexdigest()[:12]
        js = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
        t = open(os.path.join(HERE, "template.html"), encoding="utf-8").read(); esc = data["title"].replace("&", "&amp;").replace("<", "&lt;")
        for k, v in (("/*LANG*/", data["lang"]), ("/*TITLE*/", esc), ("/*ICONS*/{}", js(used)), ("/*DATA*/null", js(data))): t = t.replace(k, v, 1)
        os.makedirs(os.path.dirname(out), exist_ok=True); open(out, "w", encoding="utf-8").write(t); print(out)
        if a.look: look_at(out, data); tell(problems[told:])
    elif a.check and not problems: print(f"ok: {len(data['order'])} decision{'s' * (len(data['order']) > 1)}")
    if problems: print(f"{len(set(problems))} problem{'s' * (len(set(problems)) > 1)}" + ("" if data and data["order"] else ", no page written"), file=sys.stderr)
    sys.exit(1 if problems else 0)
if __name__ == "__main__": main()
