#!/usr/bin/env python3
"""Manage per-episode CHECKPOINT.md files and sync them into channel SERIES.md.

Usage:
  python scripts/checkpoint.py init <project_dir> [--force] [--no-sync]
  python scripts/checkpoint.py set <project_dir> [--status S] [--title T] [--next-episode N]
      [--summary TEXT] [--continuity TEXT] [--concepts TEXT] [--assets TEXT] [--notes TEXT] [--no-sync]
  python scripts/checkpoint.py sync [channel_dir]
  python scripts/checkpoint.py show [channel_dir]
"""
import argparse
import datetime
import json
import os
import re
import sys

VALID_STATUSES = ("planned", "scripted", "voiced", "built", "rendered", "published", "done")
FM_KEYS = ("slug", "title", "status", "theme", "format", "updated", "next_episode")
SECTIONS = [
    ("Summary", "<!-- 2-4 sentences: what this episode covers or teaches -->"),
    ("Continuity", "<!-- Connection from the previous episode and the handoff/hook into the next episode -->"),
    ("Concepts & Terms Covered", "<!-- Bullet list of key concepts, rules, exam traps, or vocabulary introduced so later episodes do not repeat or contradict them -->"),
    ("Reusable Assets", "<!-- Shared 3D models, UI components, diagrams, or glossary items added to channel library/ -->"),
    ("Production Notes", "<!-- Voice provider/voice, duration, alignment score, preview/render status, open blockers -->"),
]
DIGEST_SECTIONS = ("Summary", "Continuity", "Concepts & Terms Covered", "Reusable Assets")
START_MARKER = "<!-- CHECKPOINT:START -->"
END_MARKER = "<!-- CHECKPOINT:END -->"


def utc_date():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")


def find_channel_root(start_dir):
    cur = os.path.abspath(start_dir)
    for _ in range(4):
        has_videos = os.path.isdir(os.path.join(cur, "videos"))
        has_marker = (
            os.path.isfile(os.path.join(cur, "brand", "brand.json"))
            or os.path.isfile(os.path.join(cur, "SERIES.md"))
        )
        if has_videos and has_marker:
            return cur
        parent = os.path.dirname(cur)
        if not parent or parent == cur:
            break
        cur = parent
    return None


def _unquote(val):
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
        if val[0] == '"':
            try:
                return json.loads(val)
            except ValueError:
                return val[1:-1]
        return val[1:-1]
    return val


def _format_fm_value(val):
    s = "" if val is None else str(val).strip()
    if not s:
        return '""'
    if any(ch in s for ch in (":", "#", '"', "'", "\n")) or s[0] in "-?:,[]{}&*!|>%@`":
        return json.dumps(s, ensure_ascii=False)
    return s


def read_meta(project_dir):
    meta_path = os.path.join(project_dir, "meta.json")
    if not os.path.isfile(meta_path):
        return {}
    try:
        with open(meta_path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def parse_checkpoint(text):
    fm = {}
    body = text
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", text, re.S)
    if m:
        raw_fm, body = m.group(1), m.group(2)
        for line in raw_fm.splitlines():
            if ":" not in line or line.lstrip().startswith("#"):
                continue
            k, v = line.split(":", 1)
            fm[k.strip()] = _unquote(v)

    sections = {}
    current = None
    buf = []
    for line in body.splitlines():
        hm = re.match(r"^##\s+(.+?)\s*$", line)
        if hm:
            if current is not None:
                sections[current] = "\n".join(buf).strip()
            current = hm.group(1)
            buf = []
        elif current is not None:
            buf.append(line)
    if current is not None:
        sections[current] = "\n".join(buf).strip()
    return fm, sections


def render_checkpoint(fm, sections):
    lines = ["---"]
    ordered = list(FM_KEYS) + [k for k in fm if k not in FM_KEYS]
    for k in ordered:
        lines.append(f"{k}: {_format_fm_value(fm.get(k, ''))}")
    lines.extend(["---", "", "# Episode Checkpoint", ""])
    known_names = [name for name, _ in SECTIONS]
    for name, placeholder in SECTIONS:
        content = (sections.get(name) or "").strip() or placeholder
        lines.extend([f"## {name}", content, ""])
    for name, content in sections.items():
        if name not in known_names and content.strip():
            lines.extend([f"## {name}", content.strip(), ""])
    return "\n".join(lines).rstrip() + "\n"


def strip_comments(text):
    cleaned = re.sub(r"<!--.*?-->", "", text or "", flags=re.S)
    return cleaned.strip()


def init_checkpoint(project_dir, force=False, sync_channel=True):
    project_dir = os.path.abspath(project_dir)
    ckpt_path = os.path.join(project_dir, "CHECKPOINT.md")
    meta = read_meta(project_dir)
    fm = {
        "slug": meta.get("id") or os.path.basename(project_dir),
        "title": meta.get("name") or os.path.basename(project_dir),
        "status": "planned",
        "theme": meta.get("theme") or "",
        "format": meta.get("format") or "9x16",
        "updated": utc_date(),
        "next_episode": "",
    }
    sections = {name: placeholder for name, placeholder in SECTIONS}

    if os.path.isfile(ckpt_path) and not force:
        existing_fm, _ = parse_checkpoint(open(ckpt_path, encoding="utf-8").read())
        if existing_fm.get("slug") != "my-video":
            print(f"exists: {ckpt_path}")
            if sync_channel:
                root = find_channel_root(project_dir)
                if root:
                    sync_series(root)
            return ckpt_path

    os.makedirs(project_dir, exist_ok=True)
    with open(ckpt_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(render_checkpoint(fm, sections))
    print(f"wrote: {ckpt_path}")
    if sync_channel:
        root = find_channel_root(project_dir)
        if root:
            sync_series(root)
    return ckpt_path


def set_checkpoint(project_dir, args):
    project_dir = os.path.abspath(project_dir)
    ckpt_path = os.path.join(project_dir, "CHECKPOINT.md")
    if not os.path.isfile(ckpt_path):
        init_checkpoint(project_dir, force=False, sync_channel=False)
    fm, sections = parse_checkpoint(open(ckpt_path, encoding="utf-8").read())
    meta = read_meta(project_dir)
    fm.setdefault("slug", meta.get("id") or os.path.basename(project_dir))
    fm.setdefault("title", meta.get("name") or os.path.basename(project_dir))
    fm.setdefault("theme", meta.get("theme") or "")
    fm.setdefault("format", meta.get("format") or "9x16")

    if args.status:
        fm["status"] = args.status
    if args.title is not None:
        fm["title"] = args.title
    if args.next_episode is not None:
        fm["next_episode"] = args.next_episode
    fm["updated"] = utc_date()

    updates = {
        "Summary": args.summary,
        "Continuity": args.continuity,
        "Concepts & Terms Covered": args.concepts,
        "Reusable Assets": args.assets,
        "Production Notes": args.notes,
    }
    for sec_name, val in updates.items():
        if val is not None:
            sections[sec_name] = val.strip()

    with open(ckpt_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(render_checkpoint(fm, sections))
    print(f"updated: {ckpt_path} (status={fm.get('status', 'planned')})")
    if not args.no_sync:
        root = find_channel_root(project_dir)
        if root:
            sync_series(root)


def _cell(val):
    return str(val or "-").replace("|", "\\|").replace("\n", " ").strip() or "-"


def sync_series(channel_dir):
    channel_dir = os.path.abspath(channel_dir)
    videos_dir = os.path.join(channel_dir, "videos")
    if not os.path.isdir(videos_dir):
        sys.exit(f"no videos/ folder found under {channel_dir}")

    episodes = []
    for entry in sorted(os.listdir(videos_dir)):
        ep_dir = os.path.join(videos_dir, entry)
        if not os.path.isdir(ep_dir):
            continue
        ckpt_path = os.path.join(ep_dir, "CHECKPOINT.md")
        meta = read_meta(ep_dir)
        if os.path.isfile(ckpt_path):
            fm, sections = parse_checkpoint(open(ckpt_path, encoding="utf-8").read())
            episodes.append({
                "folder": entry,
                "title": fm.get("title") or meta.get("name") or entry,
                "status": fm.get("status") or "planned",
                "theme": fm.get("theme") or meta.get("theme") or "-",
                "updated": fm.get("updated") or "-",
                "next_episode": fm.get("next_episode") or "-",
                "sections": {k: strip_comments(sections.get(k, "")) for k in DIGEST_SECTIONS},
            })
        else:
            episodes.append({
                "folder": entry,
                "title": meta.get("name") or entry,
                "status": "in-progress (no CHECKPOINT.md)",
                "theme": meta.get("theme") or "-",
                "updated": (meta.get("createdAt") or "")[:10] or "-",
                "next_episode": "-",
                "sections": {},
            })

    block_lines = [
        START_MARKER,
        f"_Last synced: {utc_date()} | Episodes: {len(episodes)}_",
        "",
        "## Episode Index",
        "",
        "| Folder | Title | Status | Theme | Updated | Next Handoff |",
        "|---|---|---|---|---|---|",
    ]
    if episodes:
        for ep in episodes:
            block_lines.append(
                f"| `{_cell(ep['folder'])}` | {_cell(ep['title'])} | `{_cell(ep['status'])}` "
                f"| `{_cell(ep['theme'])}` | {_cell(ep['updated'])} | {_cell(ep['next_episode'])} |"
            )
    else:
        block_lines.append("| _none yet_ | - | - | - | - | - |")

    block_lines.extend(["", "## Episode Digests", ""])
    if episodes:
        for ep in episodes:
            block_lines.append(f"### `{ep['folder']}` — {ep['title']} (`{ep['status']}`)")
            has_content = False
            for sec_name in DIGEST_SECTIONS:
                content = ep["sections"].get(sec_name, "").strip()
                if content:
                    has_content = True
                    block_lines.append(f"**{sec_name}:**")
                    block_lines.append(content)
                    block_lines.append("")
            if not has_content:
                block_lines.append("_No checkpoint notes recorded yet._")
                block_lines.append("")
    else:
        block_lines.append("_No episodes created yet._")
        block_lines.append("")

    block_lines.append(END_MARKER)
    block = "\n".join(block_lines) + "\n"

    series_path = os.path.join(channel_dir, "SERIES.md")
    default_header = (
        "# Series Checkpoint\n\n"
        "Summary of episodes in this channel/course. Read this file (and `ROADMAP.md` if present) "
        "when starting a new episode so you do not need to re-read old episode folders under `videos/`.\n"
        "Manual notes placed above the `CHECKPOINT:START` marker are preserved across syncs.\n\n"
    )
    if os.path.isfile(series_path):
        old = open(series_path, encoding="utf-8").read()
        sm = re.search(r"^" + re.escape(START_MARKER) + r"[ \t]*$", old, re.M)
        em = re.search(r"^" + re.escape(END_MARKER) + r"[ \t]*$", old, re.M)
        if sm and em and em.start() >= sm.start():
            before = old[:sm.start()].rstrip() + "\n\n" if old[:sm.start()].strip() else default_header
            after = old[em.end():].lstrip("\r\n")
            content = before + block + (("\n" + after) if after else "")
        else:
            content = old.rstrip() + "\n\n" + block
    else:
        content = default_header + block

    with open(series_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print(f"synced: {series_path} ({len(episodes)} episodes)")
    return series_path


def show_series(channel_dir):
    series_path = os.path.join(os.path.abspath(channel_dir), "SERIES.md")
    if not os.path.isfile(series_path):
        sync_series(channel_dir)
    sys.stdout.write(open(series_path, encoding="utf-8").read())


def resolve_channel_arg(path_arg):
    target = os.path.abspath(path_arg or os.getcwd())
    root = find_channel_root(target)
    return root or target


def main(argv=None):
    ap = argparse.ArgumentParser(description="Manage episode CHECKPOINT.md and channel SERIES.md.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Create CHECKPOINT.md in a project folder")
    p_init.add_argument("project_dir", nargs="?", default=".")
    p_init.add_argument("--force", action="store_true")
    p_init.add_argument("--no-sync", action="store_true")

    p_set = sub.add_parser("set", help="Update CHECKPOINT.md fields and sections")
    p_set.add_argument("project_dir", nargs="?", default=".")
    p_set.add_argument("--status", choices=VALID_STATUSES)
    p_set.add_argument("--title", default=None)
    p_set.add_argument("--next-episode", default=None)
    p_set.add_argument("--summary", default=None)
    p_set.add_argument("--continuity", default=None)
    p_set.add_argument("--concepts", default=None)
    p_set.add_argument("--assets", default=None)
    p_set.add_argument("--notes", default=None)
    p_set.add_argument("--no-sync", action="store_true")

    p_sync = sub.add_parser("sync", help="Rebuild SERIES.md from videos/*/CHECKPOINT.md")
    p_sync.add_argument("channel_dir", nargs="?", default=None)

    p_show = sub.add_parser("show", help="Print SERIES.md")
    p_show.add_argument("channel_dir", nargs="?", default=None)

    args = ap.parse_args(argv)
    if args.cmd == "init":
        init_checkpoint(args.project_dir, force=args.force, sync_channel=not args.no_sync)
    elif args.cmd == "set":
        set_checkpoint(args.project_dir, args)
    elif args.cmd == "sync":
        sync_series(resolve_channel_arg(args.channel_dir))
    elif args.cmd == "show":
        show_series(resolve_channel_arg(args.channel_dir))


if __name__ == "__main__":
    main()
