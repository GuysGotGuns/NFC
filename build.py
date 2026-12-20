"""Build the static NFC site using authenticated workflow inputs; standard library only."""
import html
import ipaddress
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

LINKEDIN = "https://www.linkedin.com/in/guy-oliver-a9664421/"
LABELS = {"CACI": "CACI business card", "D00mLink": "D00mLink personal profile",
          "LinkedIn": "LinkedIn profile", "Custom": "Custom website"}

def validate_url(value):
    value = value.strip()
    if not value or len(value) > 2048 or any(c.isspace() or ord(c) < 32 for c in value) or '\\' in value:
        raise ValueError("Supply a valid public HTTPS URL.")
    try:
        u = urlsplit(value)
        host = u.hostname
        if u.scheme != "https" or not host or u.username is not None or u.password is not None or u.port not in (None, 443):
            raise ValueError
        host = host.lower().rstrip(".")
        if not re.fullmatch(r"[a-z0-9.-]+", host) or "." not in host:
            raise ValueError
        if host.endswith((".local", ".localhost", ".internal", ".test", ".invalid")):
            raise ValueError
        try:
            ipaddress.ip_address(host)
        except ValueError:
            if not any(c.isalpha() for c in host.rsplit(".", 1)[-1]):
                raise ValueError
        else:
            raise ValueError
    except ValueError:
        raise ValueError("Use an HTTPS URL with a public domain, no credentials and no nonstandard port.") from None
    return value

STYLE = """
:root{color-scheme:dark;--bg:#091216;--panel:#142229;--line:#2b4148;--muted:#a4b7bd;--fg:#edf7f3;--accent:#76e3b2}
*{box-sizing:border-box}body{margin:0;min-height:100svh;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,sans-serif}
main{max-width:660px;margin:auto;padding:36px 20px 60px}header{display:flex;align-items:center;gap:12px;margin-bottom:36px}
.mark{width:42px;height:42px;display:grid;place-items:center;border-radius:14px;background:var(--accent);color:#09201b;font-weight:900;letter-spacing:-2px}
.brand{font-weight:800;letter-spacing:.02em}h1{font-size:clamp(29px,7vw,44px);line-height:1.13;letter-spacing:-.045em;margin:0 0 16px}h2{font-size:16px;margin:0 0 10px}
p{margin:0 0 16px;color:var(--muted)}.card{border:1px solid var(--line);background:var(--panel);border-radius:20px;padding:22px;margin:16px 0}
.eyebrow{color:var(--accent);font-size:12px;font-weight:750;letter-spacing:.12em;text-transform:uppercase}
.target{font-weight:750;font-size:21px;color:var(--fg);margin:6px 0}.url{overflow-wrap:anywhere;font:14px/1.5 system-ui,sans-serif;color:var(--muted);margin-bottom:20px}
a{color:var(--accent)}a.button{display:block;text-decoration:none;text-align:center;border:1px solid var(--line);padding:14px 18px;border-radius:12px;font-weight:750;margin-top:10px}
a.primary{background:var(--accent);color:#082018;border-color:var(--accent)}
a:focus-visible,button:focus-visible{outline:3px solid #fff;outline-offset:4px}
.list{list-style:none;padding:0;margin:0}.list li{display:flex;justify-content:space-between;gap:14px;border-bottom:1px solid var(--line);padding:12px 0}
.list li:last-child{border-bottom:0}.state{font-size:13px;color:var(--muted);text-align:right}.active{color:var(--accent);font-weight:750}
footer{font-size:13px;color:var(--muted);margin-top:30px}button{font:inherit;cursor:pointer;color:var(--accent);background:transparent;border:1px solid var(--line);border-radius:10px;padding:10px 14px;min-height:44px}
"""

def page(title, body):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer"><meta name="robots" content="noindex, nofollow">
<title>{html.escape(title)} | D00m NFC</title><link rel="stylesheet" href="style.css"></head>
<body><main><header><div class="mark" aria-hidden="true">N</div><div class="brand">D00m NFC</div></header>
{body}</main></body></html>"""

def build():
    mode = os.environ.get("DESTINATION", "LinkedIn")
    urls = {"CACI": os.environ.get("CACI_URL", ""), "D00mLink": os.environ.get("D00MLINK_URL", ""),
            "LinkedIn": LINKEDIN, "Custom": os.environ.get("CUSTOM_URL", "")}
    if mode not in LABELS:
        raise ValueError("Unknown destination.")
    url = validate_url(urls[mode])
    # Every visitor sees the selected URL; never read redirect destinations from requests.
    safe_url = html.escape(url, quote=True)
    name = html.escape(LABELS[mode])
    repo = os.environ.get("GITHUB_REPOSITORY", "GuysGotGuns/nfc")
    if not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("Invalid repository name.")
    owner, repo_name = repo.split("/")
    permanent = f"https://{owner.lower()}.github.io/{repo_name}/"
    if url.rstrip("/") in (permanent.rstrip("/"), (permanent + "admin.html").rstrip("/")):
        raise ValueError("Choose a destination other than this NFC site.")
    actions = f"https://github.com/{repo}/actions/workflows/switch.yml"
    settings = f"https://github.com/{repo}/settings/variables/actions"
    out = Path("public")
    out.mkdir(exist_ok=True)
    out.joinpath("style.css").write_text(STYLE, encoding="utf-8")
    out.joinpath("index.html").write_text(page("Connect", f"""
      <h1>Connect with Guy Oliver</h1>
      <p>You're opening the destination selected for my NFC implant.</p>
      <section class="card"><div class="eyebrow">Current destination</div>
      <div class="target">{name}</div><div class="url">{safe_url}</div>
      <a class="button primary" href="{safe_url}" rel="noreferrer noopener">Open website</a></section>
      <footer>Make sure you recognise the destination before opening it.</footer>
    """), encoding="utf-8")
    if mode in ("CACI", "D00mLink", "LinkedIn"):
        index = out / "index.html"
        content = index.read_text(encoding="utf-8")
        redirect = f'<meta http-equiv="refresh" content="0; url={safe_url}">'
        index.write_text(content.replace("</head>", redirect + "</head>", 1), encoding="utf-8")

    rows = "".join(f'<li><span>{html.escape(label)}</span><span class="state {"active" if key == mode else ""}">'
                   f'{"Selected" if key == mode else ("Ready" if key == "LinkedIn" or (key != "Custom" and urls[key]) else "Set when needed")}</span></li>'
                   for key, label in LABELS.items())
    out.joinpath("admin.html").write_text(page("Control panel", f"""
      <h1>NFC control panel</h1><p>Manage your permanent implant link through GitHub.</p>
      <section class="card"><div class="eyebrow">Published destination</div><div class="target">{name}</div>
      <div class="url">{safe_url}</div><a href="index.html" class="button">Test visitor page</a></section>
      <section class="card"><h2>Destinations</h2><ul class="list">{rows}</ul>
      <a class="button primary" href="{html.escape(actions)}">Change destination on GitHub</a>
      <a class="button" href="{html.escape(settings)}">Configure preset URLs</a>
      <p style="margin-top:16px;margin-bottom:0">Sign in to GitHub and choose Run workflow. Only accounts with repository write access can publish changes.</p></section>
      <section class="card"><h2>Permanent implant address</h2><div class="url">{html.escape(permanent)}</div>
      <button id="copy">Copy address</button><p id="status" role="status" style="margin-top:10px;margin-bottom:0"></p></section>
      <footer>Public read-only dashboard. No passwords, tokens or editing privileges are stored here.</footer>
      <script src="admin.js" defer></script>
    """), encoding="utf-8")
    out.joinpath("admin.js").write_text("""document.querySelector('#copy').addEventListener('click',async()=>{
const status=document.querySelector('#status');try{await navigator.clipboard.writeText(new URL('./',location.href).href);status.textContent='Address copied.'}
catch{status.textContent='Copy the address displayed above manually.'}});""", encoding="utf-8")
    print("Built NFC site successfully.")

if __name__ == "__main__":
    build()
