#!/usr/bin/env python3
"""Good Cup team site check. Run before every push of a Good Cup team page.

  python3 checks/site_check.py [folder]     check the site (default: the repo root above this file)
  python3 checks/site_check.py --selftest   prove every check can fail, then pass on a clean site

Checks every text file the site serves (.html .js .css .md .txt .json), skipping vendor and .min files:
  spill    no IP address, personal email, chat or share link, local disk path or secrets path
  hosts    github.io links only point at the goodcup-ph organization
  noindex  every .html page asks search engines not to index it
  font     a font rule that names Good Sans also names "GC Sans" (the embedded name)
  logo     no wordmark or lockup logo files; the Good Cup mark is icon-only
  ascii    no em or en dashes, smart quotes or ellipsis characters in page copy
  links    every relative link or image points at a file that exists
Exit 0 only when every check passes. Standard library only, no network.
"""
import os, re, shutil, sys, tempfile

TEXT_EXT = {".html", ".htm", ".js", ".css", ".md", ".txt", ".json"}
SKIP_DIRS = {".git", "node_modules", "vendor", "checks", "__pycache__"}
IP = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
SPILL = [(re.compile(r"t\.me/"), "chat link"), (re.compile(r"share-download/\?id="), "share link"),
         (re.compile(r"/Users/|[A-Z]:\\\\Users"), "local disk path"), (re.compile(r"\.secrets"), "secrets path")]
GHIO = re.compile(r"https?://([\w-]+)\.github\.io", re.I)
FONT = re.compile(r"font(?:-family)?\s*:[^;{}<>\n]*(?:Good Sans|var\(--gc-font-sans\))", re.I)
LOGO = re.compile(r"[\w-]*logo[\w-]*(?:wordmark|lockup|logotype|horizontal|stacked)[\w-]*\.(?:png|svg|jpe?g|webp)"
                  r"|[\w-]*(?:wordmark|lockup|logotype)[\w-]*logo[\w-]*\.(?:png|svg|jpe?g|webp)", re.I)
BAD = {"—": "em dash", "–": "en dash", "“": "smart quote", "”": "smart quote",
       "‘": "smart quote", "’": "smart quote", "…": "ellipsis char"}
LINK = re.compile(r"""(?:href|src)\s*=\s*["']([^"'#?]+)""", re.I)
OK_EMAIL_DOMAINS = ("example.com",)  # team pages carry no email addresses; say "the team chat"


def site_files(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith(".")]
        for f in files:
            if os.path.splitext(f)[1].lower() in TEXT_EXT and ".min." not in f and f != "preflight.local.json":
                yield os.path.join(d, f)


def check(root):
    probs = []
    root = os.path.abspath(root)
    files = list(site_files(root))
    if not files:
        probs.append(("links", root, "no site files found (a check that reads nothing has failed)"))
    for p in files:
        rel = os.path.relpath(p, root)
        try:
            text = open(p, encoding="utf-8").read()
        except Exception:
            continue
        ext = os.path.splitext(p)[1].lower()
        for n, line in enumerate(text.splitlines(), 1):
            where = f"{rel}:{n}"
            for m in IP.finditer(line):
                parts = [int(x) for x in m.group(0).split(".")]
                if all(x <= 255 for x in parts) and parts[0] not in (0, 127):
                    probs.append(("spill", where, "IP address"))
            for m in EMAIL.finditer(line):
                dom = m.group(0).rsplit("@", 1)[1].lower()
                if not dom.endswith(OK_EMAIL_DOMAINS) and not re.search(r"\.(png|jpe?g|svg|webp|js|css)$", dom):
                    probs.append(("spill", where, "email address"))
            for rx, what in SPILL:
                if rx.search(line):
                    probs.append(("spill", where, what))
            for m in GHIO.finditer(line):
                if m.group(1).lower() != "goodcup-ph":
                    probs.append(("hosts", where, f"github.io link outside goodcup-ph ({m.group(1)})"))
            if FONT.search(line) and "GC Sans" not in line:
                probs.append(("font", where, 'Good Sans named without "GC Sans" first'))
            if LOGO.search(line):
                probs.append(("logo", where, "wordmark or lockup logo; use the icon-only mark"))
            if ext in (".html", ".htm", ".md", ".txt"):
                for ch, what in BAD.items():
                    if ch in line:
                        probs.append(("ascii", where, what))
        if ext in (".html", ".htm"):
            low = text.lower()
            redirect = 'http-equiv="refresh"' in low or "location.replace" in low
            if "noindex" not in low and not redirect:
                probs.append(("noindex", rel, "page has no noindex robots tag"))
            for m in LINK.finditer(text):
                u = m.group(1).strip()
                if not u or re.match(r"^(?:[a-z]+:|//|data:|\$|\{)", u, re.I) or "${" in u:
                    continue
                target = os.path.normpath(os.path.join(root if u.startswith("/") else os.path.dirname(p), u.lstrip("/")))
                if u.endswith("/"):
                    target = os.path.join(target, "index.html")
                if not os.path.exists(target):
                    probs.append(("links", rel, f"missing file {u}"))
    return probs


def report(probs, root):
    names = ["spill", "hosts", "noindex", "font", "logo", "ascii", "links"]
    for name in names:
        hits = [p for p in probs if p[0] == name]
        print(f"{'FAIL' if hits else 'PASS':5} {name:8} {len(hits)} hit(s)")
        for _, where, what in hits[:15]:
            print(f"        {where}  {what}")
        if len(hits) > 15:
            print(f"        ... {len(hits) - 15} more")
    n = len(list(site_files(root)))
    print(f"\nsite_check: {'FAIL' if probs else 'PASS'} ({n} files read)")
    return 1 if probs else 0


def selftest():
    t = tempfile.mkdtemp(prefix="site-check-")
    clean = ('<!doctype html><html><head><meta name="robots" content="noindex, nofollow">'
             '<style>body{font-family:"GC Sans","Good Sans",system-ui}</style></head>'
             '<body><img src="a.png"><a href="https://goodcup-ph.github.io/studio/">Studio</a> Ask the team chat</body></html>')
    ip = ".".join(["10", "0", "0", "5"])  # built at run time so this file itself scans clean
    bad = {
        "spill": clean.replace("Ask the team chat", "Ask " + ip),
        "hosts": clean.replace("goodcup-ph.github.io", "someone-else.github.io"),
        "noindex": clean.replace('<meta name="robots" content="noindex, nofollow">', ""),
        "font": clean.replace('"GC Sans",', ""),
        "logo": clean.replace("a.png", "a.png\"><img src=\"logo-wordmark.png"),
        "ascii": clean.replace("Studio</a>", "Studio — home</a>"),
        "links": clean.replace("a.png", "missing.png"),
    }
    ok = True
    def site(name, html):
        d = os.path.join(t, name); os.makedirs(d)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(html)
        open(os.path.join(d, "a.png"), "wb").write(b"\x89PNG")
        open(os.path.join(d, "logo-wordmark.png"), "wb").write(b"\x89PNG")
        return d
    got = check(site("clean", clean))
    print(f"{'ok  ' if not got else 'FAIL'} clean site passes ({len(got)} hits)")
    ok &= not got
    for name, html in bad.items():
        kinds = {p[0] for p in check(site(name, html))}
        hit = name in kinds and kinds == {name}
        print(f"{'ok  ' if hit else 'FAIL'} {name} is caught (got {sorted(kinds)})")
        ok &= hit
    empty = os.path.join(t, "empty"); os.makedirs(empty)
    e = check(empty)
    print(f"{'ok  ' if e else 'FAIL'} an empty folder fails")
    ok &= bool(e)
    shutil.rmtree(t, ignore_errors=True)
    print(f"\nselftest: {'PASS' if ok else 'FAIL'} ({len(bad) + 2} cases)")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    root = args[0] if args else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.exit(report(check(root), root))
