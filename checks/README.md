# Checks

Run before every push of this site:

    python3 checks/site_check.py

It reads every page and stops the push if it finds an IP address, a personal email, a chat or share link, a local disk path, a github.io link outside goodcup-ph, a page without the noindex tag, a Good Sans font rule without "GC Sans", a wordmark logo, curly quotes or long dashes in page copy, or a link to a missing file.

`python3 checks/site_check.py --selftest` proves every check can fail. `preflight.json` lists both commands so the push hook runs them by itself.
