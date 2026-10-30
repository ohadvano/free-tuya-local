"""Git merge driver that re-applies the fork's changes to upstream's version of a file.

Used by the upstream sync, which rebases the fork commit onto upstream: there %A
holds upstream's new version and %B the fork's version. The result is written
to %A. A non-zero exit leaves the file conflicted for manual resolution.

Usage: fork_merge.py {readme|manifest} %A %B
"""

import json
import re
import sys

FORK_NAME = "Free Tuya Local"
LINK_REWRITES = [
    ("github.com/make-all/tuya-local", "github.com/ohadvano/free-tuya-local"),
    (
        "owner=make-all&repository=tuya-local",
        "owner=ohadvano&repository=free-tuya-local",
    ),
]
README_BODY_START = "This is a Home Assistant integration"


def rewrite_links(text):
    for old, new in LINK_REWRITES:
        text = text.replace(old, new)
    return text


def body_start(text, label):
    match = re.search(rf"^{re.escape(README_BODY_START)}", text, re.MULTILINE)
    if not match:
        raise ValueError(f"{label} README has no line starting '{README_BODY_START}'")
    return match.start()


def merge_readme(upstream, fork):
    # The fork's own intro replaces upstream's; the rest follows upstream
    header = fork[: body_start(fork, "fork")]
    body = upstream[body_start(upstream, "upstream") :]
    body = rewrite_links(body)
    body = body.replace("compatible with Tuya Local.", f"compatible with {FORK_NAME}.")
    return header + body


def merge_manifest(upstream, fork):
    text, count = re.subn(
        r'("name":\s*)"[^"]*"', rf'\1"{FORK_NAME}"', upstream, count=1
    )
    if count != 1:
        raise ValueError("upstream manifest has no name")
    text = text.replace('"@make-all"', '"@ohadvano"')
    text = rewrite_links(text)
    json.loads(text)
    return text


MERGERS = {"readme": merge_readme, "manifest": merge_manifest}


def main(kind, current, other):
    with open(current, encoding="utf-8", newline="") as f:
        upstream = f.read()
    with open(other, encoding="utf-8", newline="") as f:
        fork = f.read()
    result = MERGERS[kind](upstream, fork)
    if "make-all" in result:
        raise ValueError("upstream added a make-all reference with no fork rewrite")
    with open(current, "w", encoding="utf-8", newline="") as f:
        f.write(result)


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except Exception as e:
        print(f"fork_merge: {e}", file=sys.stderr)
        sys.exit(1)
