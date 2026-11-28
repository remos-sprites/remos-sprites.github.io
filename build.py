#!/usr/bin/env python3
"""
Scans the folders inside "images" and writes manifest.json, the list the web page reads.

GitHub runs this automatically every time you upload something (see .github/workflows).
You only run it yourself to preview the site on your own computer:

    python3 build.py           -> updates manifest.json and adds new images to the top of images/cards.txt
    python3 build.py --serve   -> same, then opens a local preview at http://localhost:8000
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
IMAGES = os.path.join(ROOT, "images")
CARDS = os.path.join(IMAGES, "cards.txt")
EXTS = (".png", ".apng", ".gif", ".webp", ".avif", ".jpg", ".jpeg")


def upload_times():
    """When each file was first added to GitHub (git history). Empty if not in a git repo."""
    try:
        out = subprocess.run(["git", "log", "--diff-filter=A", "--name-only", "--format=@%at"],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except Exception:
        return {}
    times, cur = {}, None
    for line in out.splitlines():
        if line.startswith("@"):
            cur = int(line[1:])
        elif line.strip() and cur is not None and line not in times:   # newest commits come first
            times[line] = cur
    return times


def scan():
    times = upload_times()
    folders = {}
    for name in sorted(os.listdir(IMAGES)):
        path = os.path.join(IMAGES, name)
        if not os.path.isdir(path) or name.startswith((".", "_")):
            continue
        files = []
        for f in os.listdir(path):
            if not f.lower().endswith(EXTS) or f.startswith((".", "_")):
                continue
            rel = f"images/{name}/{f}"
            t = times.get(rel) or int(os.path.getmtime(os.path.join(path, f)))
            files.append({"f": f, "t": t})
        files.sort(key=lambda x: (-x["t"], x["f"].lower()))     # newest first
        folders[name] = files
    return folders


def add_missing_cards(folders):
    """Insert a ready-to-fill line at the top of cards.txt for every image that isn't listed yet."""
    lines = open(CARDS, encoding="utf-8").read().splitlines() if os.path.exists(CARDS) else []
    known = {l.split("=", 1)[0].strip().lower() for l in lines
             if l.strip() and not l.strip().startswith("#") and "=" in l}
    new = sorted(((x["t"], os.path.splitext(x["f"])[0]) for v in folders.values() for x in v
                  if os.path.splitext(x["f"])[0].lower() not in known), reverse=True)
    if not new:
        return
    head = 0                                     # keep the comment block at the top
    while head < len(lines) and (lines[head].strip().startswith("#") or not lines[head].strip()):
        head += 1
    insert = [f"{key} =  | Copyright © " for _, key in new] + [""]
    lines[head:head] = insert
    with open(CARDS, "w", encoding="utf-8") as f:
        f.write("\n".join(lines).rstrip("\n") + "\n")
    print(f"Added {len(new)} new image(s) to the top of images/cards.txt — add their titles and credits there.")


def main():
    folders = scan()
    with open(os.path.join(ROOT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(folders, f, indent=1, ensure_ascii=False)
    total = sum(len(v) for v in folders.values())
    print(f"manifest.json: {total} images in {len(folders)} folders ({', '.join(folders)})")
    if not os.environ.get("GITHUB_ACTIONS"):
        add_missing_cards(folders)

    if "--serve" in sys.argv:
        import http.server, socketserver, webbrowser
        os.chdir(ROOT)
        port = 8000
        with socketserver.TCPServer(("127.0.0.1", port), http.server.SimpleHTTPRequestHandler) as httpd:
            url = f"http://localhost:{port}/"
            print(f"Preview running at {url}  (Ctrl+C to stop)")
            webbrowser.open(url)
            httpd.serve_forever()


if __name__ == "__main__":
    main()
