#!/usr/bin/env python3
"""Manage unified series.json (roadmap, multi-format episodes, status, summaries, context slices).

Usage:
  python scripts/series.py init [channel_dir] --name "Series Title" [--theme cleanui] [--format 9x16]
  python scripts/series.py add-episode --id ep01 --title "IAM" [--phase "Phase 1"] [--tasks "2.1"] [--upsert]
  python scripts/series.py add-video --episode ep01 --format 9x16 --id ep01-1 --part 1 --slug ep01-1-iam --title "..." [--upsert]
  python scripts/series.py status [--format 9x16|16x9]
  python scripts/series.py next [--format 9x16|16x9] [--limit 5]
  python scripts/series.py context <target> [--prev 2] [--json]
  python scripts/series.py spawn <target> [--voice FILE] [--date YYYY-MM] [--skill DIR]
  python scripts/series.py set <target> [--status S] [--summary TEXT] [--continuity TEXT] [--concepts "a;b"] ...
  python scripts/series.py validate [--fix]
  python scripts/series.py render-md [-o SERIES.md]
"""
import argparse
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

SCHEMA_VERSION = 1
VALID_FORMATS = ("9x16", "16x9")
VALID_STATUSES = ("planned", "scripted", "voiced", "built", "rendered", "published", "done")
DONE_STATUSES = {"rendered", "published", "done"}


def utc_date():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")


def utc_month():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m")


def slugify(text):
    s = unicodedata.normalize("NFD", (text or "").replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "series"


def find_series_file(start_dir=None):
    cur = os.path.abspath(start_dir or os.getcwd())
    for _ in range(4):
        candidate = os.path.join(cur, "series.json")
        if os.path.isfile(candidate):
            return candidate
        parent = os.path.dirname(cur)
        if not parent or parent == cur:
            break
        cur = parent
    return None


def resolve_series_path(file_arg):
    if file_arg:
        p = os.path.abspath(file_arg)
        if os.path.isdir(p):
            p = os.path.join(p, "series.json")
        return p
    found = find_series_file()
    if not found:
        sys.exit("series.json not found in current folder or parent folders (pass --file or run init)")
    return found


def load_series(path):
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    return data


def compute_episode_status(ep):
    videos = []
    formats = ep.get("formats") or {}
    for fmt in VALID_FORMATS:
        videos.extend(formats.get(fmt) or [])
    if not videos or all((v.get("status") or "planned") == "planned" for v in videos):
        return "planned"
    if all((v.get("status") or "planned") in DONE_STATUSES for v in videos):
        return "done"
    return "in_progress"


def recompute_all_statuses(data):
    changed = 0
    for ep in data.get("episodes") or []:
        want = compute_episode_status(ep)
        if ep.get("overall_status") != want:
            ep["overall_status"] = want
            changed += 1
    return changed


def save_series(path, data):
    recompute_all_statuses(data)
    if isinstance(data.get("series"), dict):
        data["series"]["updated"] = utc_date()
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def iter_videos(data):
    """Yield (ep_index, episode, format_name, vid_index, video) in series order."""
    for ep_idx, ep in enumerate(data.get("episodes") or []):
        formats = ep.get("formats") or {}
        for fmt in VALID_FORMATS:
            for vid_idx, vid in enumerate(formats.get(fmt) or []):
                yield ep_idx, ep, fmt, vid_idx, vid


def resolve_video(data, target, channel_dir):
    cwd = os.path.abspath(os.getcwd())
    candidates = []
    if target == ".":
        try:
            rel_cwd = os.path.relpath(cwd, channel_dir).replace("\\", "/").strip("./")
        except ValueError:
            rel_cwd = ""
        meta_id = ""
        meta_path = os.path.join(cwd, "meta.json")
        if os.path.isfile(meta_path):
            try:
                meta_id = json.load(open(meta_path, encoding="utf-8")).get("id") or ""
            except (OSError, ValueError):
                meta_id = ""
        base_cwd = os.path.basename(cwd)
        for _, ep, fmt, _, vid in iter_videos(data):
            v_folder = (vid.get("folder") or "").replace("\\", "/").strip("./")
            if rel_cwd and v_folder and v_folder == rel_cwd:
                return ep, fmt, vid
            if meta_id and (vid.get("id") == meta_id or vid.get("slug") == meta_id or os.path.basename(v_folder) == meta_id):
                candidates.append((ep, fmt, vid))
            elif base_cwd and (vid.get("slug") == base_cwd or os.path.basename(v_folder) == base_cwd):
                candidates.append((ep, fmt, vid))
    else:
        for _, ep, fmt, _, vid in iter_videos(data):
            if vid.get("id") == target:
                return ep, fmt, vid
        for _, ep, fmt, _, vid in iter_videos(data):
            v_folder = (vid.get("folder") or "").replace("\\", "/")
            if vid.get("slug") == target or (v_folder and os.path.basename(v_folder) == target):
                candidates.append((ep, fmt, vid))
    if len(candidates) == 1:
        return candidates[0]
    if len(candidates) > 1:
        ids = ", ".join(c[2].get("id", "?") for c in candidates)
        sys.exit(f"ambiguous target {target!r}; matches multiple videos: {ids} (pass exact video id)")
    return None


def parse_list_arg(raw):
    if raw is None:
        return None
    parts = [p.strip() for p in re.split(r"[;\n]+", raw)]
    return [p for p in parts if p]


def resolve_skill_dir(explicit=None):
    if explicit:
        p = os.path.abspath(explicit)
        if os.path.isfile(os.path.join(p, "scripts", "new-project.py")):
            return p
        sys.exit(f"--skill directory has no scripts/new-project.py: {p}")

    env_file = os.path.join(os.path.expanduser("~"), ".config", "scene-flow", ".env")
    if os.path.isfile(env_file):
        try:
            for line in open(env_file, encoding="utf-8"):
                cleaned = re.sub(r"^\s*export\s+", "", line.strip())
                m = re.match(r"^SCENE_FLOW_SKILL\s*=\s*(.+)$", cleaned)
                if m:
                    cand = m.group(1).strip().strip("\"'")
                    if os.path.isfile(os.path.join(cand, "scripts", "new-project.py")):
                        return cand
        except OSError:
            pass

    sibling_skill = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.isfile(os.path.join(sibling_skill, "scripts", "new-project.py")):
        return sibling_skill

    agy_skill = os.path.join(os.path.expanduser("~"), ".gemini", "config", "plugins", "scene-flow", "skills", "scene-flow")
    if os.path.isfile(os.path.join(agy_skill, "scripts", "new-project.py")):
        return agy_skill

    cache_pattern = os.path.join(os.path.expanduser("~"), ".claude", "plugins", "cache", "scene-flow", "scene-flow", "*", "skills", "scene-flow")
    matches = sorted(glob.glob(cache_pattern))
    for cand in reversed(matches):
        if os.path.isfile(os.path.join(cand, "scripts", "new-project.py")):
            return cand

    sys.exit("scene-flow skill not found; pass --skill or set SCENE_FLOW_SKILL in ~/.config/scene-flow/.env")


def cmd_init(args):
    target_dir = os.path.abspath(args.channel_dir or os.getcwd())
    path = os.path.abspath(args.file) if args.file else os.path.join(target_dir, "series.json")
    if os.path.isfile(path) and not args.force:
        sys.exit(f"{path} already exists (pass --force to overwrite)")
    data = {
        "schema_version": SCHEMA_VERSION,
        "series": {
            "id": args.id or slugify(args.name),
            "name": args.name,
            "niche": args.niche,
            "audience": args.audience,
            "default_theme": args.theme,
            "default_format": args.format,
            "voice": args.voice,
            "updated": utc_date(),
        },
        "episodes": [],
    }
    save_series(path, data)
    print(f"wrote: {path}")


def cmd_add_episode(args):
    path = resolve_series_path(args.file)
    data = load_series(path)
    tasks = parse_list_arg(args.tasks.replace(",", ";")) if args.tasks else []
    existing = next((e for e in data.setdefault("episodes", []) if e.get("id") == args.id), None)
    if existing:
        if not args.upsert:
            sys.exit(f"episode {args.id!r} already exists (pass --upsert to update)")
        existing["title"] = args.title
        if args.phase is not None:
            existing["phase"] = args.phase
        if args.tasks is not None:
            existing["tasks"] = tasks
        action = "updated"
    else:
        data["episodes"].append({
            "id": args.id,
            "phase": args.phase or "",
            "title": args.title,
            "overall_status": "planned",
            "tasks": tasks,
            "formats": {"9x16": [], "16x9": []},
        })
        action = "added"
    save_series(path, data)
    print(f"{action} episode: {args.id}")


def cmd_add_video(args):
    path = resolve_series_path(args.file)
    data = load_series(path)
    ep = next((e for e in data.get("episodes") or [] if e.get("id") == args.episode), None)
    if not ep:
        sys.exit(f"episode not found: {args.episode!r}")
    formats = ep.setdefault("formats", {"9x16": [], "16x9": []})
    arr = formats.setdefault(args.format, [])

    # Ensure ID uniqueness across the entire series
    for _, o_ep, _, _, o_vid in iter_videos(data):
        if o_vid.get("id") == args.id and not (o_ep is ep and any(v is o_vid for v in arr)):
            sys.exit(f"video id {args.id!r} already exists in episode {o_ep.get('id')!r}")

    existing = next((v for v in arr if v.get("id") == args.id), None)
    if existing:
        if not args.upsert:
            sys.exit(f"video {args.id!r} already exists (pass --upsert to update)")
        existing["slug"] = args.slug
        existing["title"] = args.title
        if args.part is not None:
            existing["part"] = args.part
        if args.theme is not None:
            existing["theme"] = args.theme
        if args.brief is not None:
            existing["brief"] = args.brief
        if args.status is not None:
            existing["status"] = args.status
        existing["updated"] = utc_date()
        action = "updated"
    else:
        arr.append({
            "id": args.id,
            "part": args.part,
            "slug": args.slug,
            "title": args.title,
            "theme": args.theme or data.get("series", {}).get("default_theme", ""),
            "status": args.status or "planned",
            "folder": "",
            "render": "",
            "brief": args.brief or "",
            "summary": "",
            "continuity": "",
            "concepts": [],
            "assets": [],
            "notes": "",
            "updated": utc_date(),
        })
        action = "added"
    save_series(path, data)
    print(f"{action} video: {args.id} ({args.format}, episode={args.episode}, overall_status={ep['overall_status']})")


def _fmt_progress(ep, fmt):
    vids = (ep.get("formats") or {}).get(fmt) or []
    if not vids:
        return "-"
    done = sum(1 for v in vids if (v.get("status") or "planned") in DONE_STATUSES)
    return f"{done}/{len(vids)}"


def cmd_status(args):
    path = resolve_series_path(args.file)
    data = load_series(path)
    s = data.get("series") or {}
    eps = data.get("episodes") or []
    print(f"Series: {s.get('name', s.get('id', 'series'))} ({len(eps)} episodes)")
    print(f"{'Episode':<8} {'Status':<12} {'9x16':<8} {'16x9':<8} Title")
    print("-" * 76)
    tot = {fmt: [0, 0] for fmt in VALID_FORMATS}
    for ep in eps:
        for fmt in VALID_FORMATS:
            vids = (ep.get("formats") or {}).get(fmt) or []
            tot[fmt][0] += sum(1 for v in vids if (v.get("status") or "planned") in DONE_STATUSES)
            tot[fmt][1] += len(vids)
        if args.format and not ((ep.get("formats") or {}).get(args.format)):
            continue
        print(f"{ep.get('id','?'):<8} {ep.get('overall_status','planned'):<12} {_fmt_progress(ep,'9x16'):<8} {_fmt_progress(ep,'16x9'):<8} {ep.get('title','')}")
    print("-" * 76)
    print(f"Total videos done: 9x16 {tot['9x16'][0]}/{tot['9x16'][1]} | 16x9 {tot['16x9'][0]}/{tot['16x9'][1]}")


def cmd_next(args):
    path = resolve_series_path(args.file)
    data = load_series(path)
    out = []
    for _, ep, fmt, _, vid in iter_videos(data):
        if args.format and fmt != args.format:
            continue
        if (vid.get("status") or "planned") in DONE_STATUSES:
            continue
        out.append((ep, fmt, vid))
        if len(out) >= args.limit:
            break
    if not out:
        print("All matching videos are done.")
        return
    for ep, fmt, vid in out:
        part_s = f" part={vid['part']}" if vid.get("part") is not None else ""
        print(f"[{vid.get('id')}] ({fmt}{part_s}) {vid.get('title')} | status={vid.get('status','planned')} | ep={ep.get('id')} | slug={vid.get('slug')}")
        if vid.get("folder"):
            print(f"  folder: {vid['folder']}")
        if vid.get("brief"):
            print(f"  brief:  {vid['brief']}")


def cmd_context(args):
    path = resolve_series_path(args.file)
    channel_dir = os.path.dirname(path)
    data = load_series(path)
    resolved = resolve_video(data, args.target, channel_dir)
    if not resolved:
        sys.exit(f"video not found for target {args.target!r}")
    target_ep, target_fmt, target_vid = resolved

    linear = list(iter_videos(data))
    pos = next(i for i, item in enumerate(linear) if item[4] is target_vid)
    prev_items = linear[max(0, pos - args.prev):pos]

    covered = []
    seen = set()
    for _, _, _, _, vid in linear[:pos]:
        for c in vid.get("concepts") or []:
            key = c.strip()
            if key and key not in seen:
                seen.add(key)
                covered.append(key)

    other_fmt = "16x9" if target_fmt == "9x16" else "9x16"
    siblings = [
        {"id": v.get("id"), "status": v.get("status"), "summary": v.get("summary") or ""}
        for v in ((target_ep.get("formats") or {}).get(other_fmt) or [])
    ]

    payload = {
        "series": {
            "id": data.get("series", {}).get("id"),
            "name": data.get("series", {}).get("name"),
            "audience": data.get("series", {}).get("audience"),
            "default_theme": data.get("series", {}).get("default_theme"),
            "voice": data.get("series", {}).get("voice"),
        },
        "episode": {
            "id": target_ep.get("id"),
            "phase": target_ep.get("phase"),
            "title": target_ep.get("title"),
            "overall_status": target_ep.get("overall_status"),
            "tasks": target_ep.get("tasks") or [],
            "sibling_other_format": {other_fmt: siblings} if siblings else {},
        },
        "target": dict(target_vid, format=target_fmt),
        "previous_videos": [
            {
                "id": v.get("id"),
                "format": f,
                "title": v.get("title"),
                "status": v.get("status"),
                "summary": v.get("summary") or "",
                "continuity": v.get("continuity") or "",
            }
            for _, _, f, _, v in prev_items
        ],
        "covered_concepts": covered,
    }

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    s = payload["series"]
    e = payload["episode"]
    v = payload["target"]
    print(f"SERIES: {s.get('name')} | audience: {s.get('audience')} | default_theme: {s.get('default_theme')} | voice: {s.get('voice')}")
    print(f"EPISODE: {e['id']} ({e['overall_status']}) — {e['title']} [{e['phase']}] tasks={','.join(e['tasks'])}")
    if siblings:
        sib_str = "; ".join(f"{x['id']}({x['status']})" for x in siblings)
        print(f"SIBLINGS ({other_fmt}): {sib_str}")
    part_s = f" part={v.get('part')}" if v.get("part") is not None else ""
    print(f"TARGET: {v.get('id')} ({target_fmt}{part_s}) | slug={v.get('slug')} | theme={v.get('theme') or s.get('default_theme')} | status={v.get('status')}")
    print(f"TITLE: {v.get('title')}")
    if v.get("folder"):
        print(f"FOLDER: {v['folder']}")
    if v.get("brief"):
        print(f"BRIEF: {v['brief']}")
    if v.get("summary"):
        print(f"SUMMARY: {v['summary']}")
    if v.get("continuity"):
        print(f"CONTINUITY: {v['continuity']}")
    if prev_items:
        print("PREVIOUS:")
        for pv in payload["previous_videos"]:
            line = f"  - {pv['id']} [{pv['status']}]: {pv['title']}"
            if pv["summary"]:
                line += f" | {pv['summary']}"
            print(line)
            if pv["continuity"]:
                print(f"    -> {pv['continuity']}")
    if covered:
        print("COVERED CONCEPTS:")
        for c in covered:
            print(f"  - {c}")


def apply_channel_branding(channel_dir, dest_dir):
    logos_src = os.path.join(channel_dir, "brand", "logos")
    logos_dst = os.path.join(dest_dir, "assets", "logos")
    if os.path.isdir(logos_src) and os.listdir(logos_src):
        os.makedirs(logos_dst, exist_ok=True)
        for name in os.listdir(logos_src):
            src = os.path.join(logos_src, name)
            dst = os.path.join(logos_dst, name)
            if os.path.isdir(src):
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(src, dst)

    brand_file = os.path.join(channel_dir, "brand", "brand.json")
    build_py = os.path.join(dest_dir, "scripts", "build.py")
    if os.path.isfile(brand_file) and os.path.isfile(build_py):
        brand = json.load(open(brand_file, encoding="utf-8-sig"))
        values = {
            "BRAND_NAME": brand.get("name"),
            "SLOGAN": brand.get("slogan"),
            "BRAND_LOGO": brand.get("logo") and ("assets/logos/" + brand["logo"]),
        }
        src = open(build_py, encoding="utf-8").read()
        for key, value in values.items():
            if value:
                src = re.sub(
                    r"^%s = .*$" % key,
                    lambda m, k=key, v=value: "%s = %s" % (k, json.dumps(v, ensure_ascii=False)),
                    src,
                    count=1,
                    flags=re.M,
                )
        with open(build_py, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)


def cmd_spawn(args):
    path = resolve_series_path(args.file)
    channel_dir = os.path.dirname(path)
    data = load_series(path)
    resolved = resolve_video(data, args.target, channel_dir)
    if not resolved:
        sys.exit(f"video not found: {args.target!r}")
    ep, fmt, vid = resolved
    theme = args.theme or vid.get("theme") or data.get("series", {}).get("default_theme") or ""
    if not theme:
        sys.exit(f"video {vid.get('id')!r} has no theme and series.default_theme is empty (pass --theme)")

    skill = resolve_skill_dir(args.skill)
    date_prefix = args.date or utc_month()
    rel_folder = f"videos/{date_prefix}-{vid['slug']}"
    dest = os.path.join(channel_dir, "videos", f"{date_prefix}-{vid['slug']}")
    if os.path.exists(dest) and not args.force:
        sys.exit(f"{dest} already exists (pass --force to overwrite)")

    cmd = [
        sys.executable,
        os.path.join(skill, "scripts", "new-project.py"),
        dest,
        "--name",
        vid["title"],
        "--theme",
        theme,
        "--format",
        fmt,
    ]
    if args.voice:
        cmd.extend(["--voice", os.path.abspath(args.voice)])
    if args.force:
        cmd.append("--force")
    if args.claude_shim:
        cmd.append("--claude-shim")
    subprocess.run(cmd, check=True)
    apply_channel_branding(channel_dir, dest)

    vid["folder"] = rel_folder
    vid["theme"] = theme
    vid["updated"] = utc_date()
    save_series(path, data)
    print(f"spawned: {dest} (recorded folder={rel_folder}, episode={ep.get('id')})")


def cmd_set(args):
    path = resolve_series_path(args.file)
    channel_dir = os.path.dirname(path)
    data = load_series(path)
    resolved = resolve_video(data, args.target, channel_dir)
    if not resolved:
        if args.if_exists:
            return
        sys.exit(f"video not found: {args.target!r}")
    ep, _, vid = resolved

    if args.status is not None:
        vid["status"] = args.status
    if args.title is not None:
        vid["title"] = args.title
    if args.theme is not None:
        vid["theme"] = args.theme
    if args.folder is not None:
        f_arg = args.folder
        if os.path.isabs(f_arg):
            try:
                f_arg = os.path.relpath(f_arg, channel_dir)
            except ValueError:
                pass
        vid["folder"] = f_arg.replace("\\", "/")
    if args.render is not None:
        r_arg = args.render
        if os.path.isabs(r_arg):
            try:
                r_arg = os.path.relpath(r_arg, channel_dir)
            except ValueError:
                pass
        vid["render"] = r_arg.replace("\\", "/")
    if args.brief is not None:
        vid["brief"] = args.brief.strip()
    if args.summary is not None:
        vid["summary"] = args.summary.strip()
    if args.continuity is not None:
        vid["continuity"] = args.continuity.strip()
    if args.concepts is not None:
        vid["concepts"] = parse_list_arg(args.concepts)
    if args.assets is not None:
        vid["assets"] = parse_list_arg(args.assets)
    if args.notes is not None:
        vid["notes"] = args.notes.strip()

    vid["updated"] = utc_date()
    save_series(path, data)
    print(f"updated: {vid.get('id')} (status={vid.get('status')}, episode={ep.get('id')}={ep.get('overall_status')})")


def cmd_validate(args):
    path = resolve_series_path(args.file)
    channel_dir = os.path.dirname(path)
    data = load_series(path)
    errors = []
    warnings = []
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}, got {data.get('schema_version')!r}")

    seen_ids = {}
    vid_count = 0
    for _, ep, fmt, _, vid in iter_videos(data):
        vid_count += 1
        vid_id = vid.get("id")
        if not vid_id:
            errors.append(f"missing video id in episode {ep.get('id')!r} ({fmt})")
        elif vid_id in seen_ids:
            errors.append(f"duplicate video id {vid_id!r} in {seen_ids[vid_id]} and {ep.get('id')!r}")
        else:
            seen_ids[vid_id] = ep.get("id")
        st = vid.get("status")
        if st not in VALID_STATUSES:
            errors.append(f"invalid status {st!r} on video {vid_id!r}")
        folder = vid.get("folder") or ""
        if folder and not os.path.isdir(os.path.join(channel_dir, folder)):
            warnings.append(f"missing folder for {vid_id}: {folder}")

    stale = 0
    for ep in data.get("episodes") or []:
        want = compute_episode_status(ep)
        if ep.get("overall_status") != want:
            stale += 1
            if not args.fix:
                warnings.append(f"stale overall_status on {ep.get('id')}: {ep.get('overall_status')!r} != {want!r}")

    if args.fix and stale and not errors:
        save_series(path, data)
        print(f"fixed {stale} stale overall_status values")

    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)

    print(f"validated: {len(data.get('episodes') or [])} episodes, {vid_count} videos ({len(errors)} errors, {len(warnings)} warnings)")
    if errors:
        sys.exit(1)


def cmd_render_md(args):
    path = resolve_series_path(args.file)
    channel_dir = os.path.dirname(path)
    data = load_series(path)
    recompute_all_statuses(data)
    s = data.get("series") or {}
    eps = data.get("episodes") or []
    out_path = os.path.abspath(args.output) if args.output else os.path.join(channel_dir, "SERIES.md")

    lines = [
        "<!-- AUTO-GENERATED FROM series.json — DO NOT EDIT BY HAND -->",
        f"# {s.get('name') or s.get('id') or 'Series Overview'}",
        "",
        f"- **ID:** `{s.get('id', '')}` | **Default format:** `{s.get('default_format', '9x16')}` | **Theme:** `{s.get('default_theme', '')}` | **Voice:** `{s.get('voice', '')}`",
    ]
    if s.get("audience"):
        lines.append(f"- **Audience:** {s['audience']}")
    if s.get("niche"):
        lines.append(f"- **Niche:** {s['niche']}")
    lines.extend([
        f"- **Updated:** {utc_date()} | **Source:** `series.json` (`python scripts/series.py render-md`)",
        "",
        "## Episode Progress",
        "",
        "| Episode | Phase | Title | Overall | 9x16 | 16x9 |",
        "|---|---|---|---|---|---|",
    ])

    active_digests = []
    for ep in eps:
        lines.append(
            f"| `{ep.get('id','')}` | {ep.get('phase','')} | {ep.get('title','')} "
            f"| `{ep.get('overall_status','planned')}` | {_fmt_progress(ep,'9x16')} | {_fmt_progress(ep,'16x9')} |"
        )
        for fmt in VALID_FORMATS:
            for vid in (ep.get("formats") or {}).get(fmt) or []:
                if (vid.get("status") or "planned") != "planned" or vid.get("summary") or vid.get("continuity") or vid.get("concepts"):
                    active_digests.append((ep, fmt, vid))

    lines.extend(["", "## Completed & Active Videos", ""])
    if not active_digests:
        lines.append("_No active or completed videos recorded yet._")
    else:
        for ep, fmt, vid in active_digests:
            part_s = f", part {vid['part']}" if vid.get("part") is not None else ""
            lines.append(f"### `{vid.get('id')}` (`{fmt}`{part_s}) — {vid.get('title')} (`{vid.get('status')}`)")
            if vid.get("folder"):
                lines.append(f"- **Folder:** `{vid['folder']}`" + (f" | **Render:** `{vid['render']}`" if vid.get("render") else ""))
            if vid.get("summary"):
                lines.append(f"- **Summary:** {vid['summary']}")
            if vid.get("continuity"):
                lines.append(f"- **Continuity:** {vid['continuity']}")
            if vid.get("concepts"):
                lines.append("- **Concepts:** " + "; ".join(vid["concepts"]))
            lines.append("")

    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines).rstrip() + "\n")
    print(f"rendered: {out_path} ({len(eps)} episodes, {len(active_digests)} active/completed videos)")


def cmd_relink_skills(args):
    if args.file:
        channel_dir = os.path.dirname(resolve_series_path(args.file))
    else:
        found = find_series_file()
        if found:
            channel_dir = os.path.dirname(found)
        elif os.path.isdir(os.path.join(os.getcwd(), "videos")):
            channel_dir = os.path.abspath(os.getcwd())
        else:
            sys.exit("series.json or videos/ folder not found (pass --file or run from channel root)")

    videos_dir = os.path.join(channel_dir, "videos")
    if not os.path.isdir(videos_dir):
        sys.exit(f"no videos/ folder found under {channel_dir}")

    skill = resolve_skill_dir(args.skill)
    skills_root = os.path.dirname(skill)
    count = 0
    for entry in sorted(os.listdir(videos_dir)):
        proj = os.path.join(videos_dir, entry)
        if not os.path.isdir(proj):
            continue
        if os.path.isfile(os.path.join(proj, "meta.json")) or os.path.isdir(os.path.join(proj, "scripts")):
            with open(os.path.join(proj, ".skills-dir"), "w", encoding="utf-8", newline="\n") as f:
                f.write(skills_root + "\n")
            count += 1
    print(f"relinked {count} project(s) -> {skills_root}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Unified series.json manager for scene-flow.")
    ap.add_argument("--file", default=None, help="Path to series.json (auto-discovers upward by default)")
    sub_common = argparse.ArgumentParser(add_help=False)
    sub_common.add_argument("--file", dest="sub_file", default=None, help="Path to series.json")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", parents=[sub_common], help="Create a starter series.json")
    p_init.add_argument("channel_dir", nargs="?", default=None)
    p_init.add_argument("--id", default=None)
    p_init.add_argument("--name", required=True)
    p_init.add_argument("--niche", default="")
    p_init.add_argument("--audience", default="")
    p_init.add_argument("--theme", default="")
    p_init.add_argument("--format", choices=VALID_FORMATS, default="9x16")
    p_init.add_argument("--voice", default="")
    p_init.add_argument("--force", action="store_true")

    p_ep = sub.add_parser("add-episode", parents=[sub_common], help="Add or update an episode in series.json")
    p_ep.add_argument("--id", required=True)
    p_ep.add_argument("--title", required=True)
    p_ep.add_argument("--phase", default=None)
    p_ep.add_argument("--tasks", default=None)
    p_ep.add_argument("--upsert", action="store_true")

    p_vid = sub.add_parser("add-video", parents=[sub_common], help="Add or update a video inside an episode format")
    p_vid.add_argument("--episode", required=True)
    p_vid.add_argument("--format", choices=VALID_FORMATS, required=True)
    p_vid.add_argument("--id", required=True)
    p_vid.add_argument("--slug", required=True)
    p_vid.add_argument("--title", required=True)
    p_vid.add_argument("--part", type=int, default=None)
    p_vid.add_argument("--theme", default=None)
    p_vid.add_argument("--brief", default=None)
    p_vid.add_argument("--status", choices=VALID_STATUSES, default=None)
    p_vid.add_argument("--upsert", action="store_true")

    p_st = sub.add_parser("status", parents=[sub_common], help="Show compact episode and format progress")
    p_st.add_argument("--format", choices=VALID_FORMATS, default=None)

    p_nx = sub.add_parser("next", parents=[sub_common], help="List next unfinished videos")
    p_nx.add_argument("--format", choices=VALID_FORMATS, default=None)
    p_nx.add_argument("--limit", type=int, default=5)

    p_ctx = sub.add_parser("context", parents=[sub_common], help="Print minimal context slice for one video")
    p_ctx.add_argument("target", nargs="?", default=".")
    p_ctx.add_argument("--prev", type=int, default=2)
    p_ctx.add_argument("--json", action="store_true")

    p_sp = sub.add_parser("spawn", parents=[sub_common], help="Create a video project folder from a series.json entry")
    p_sp.add_argument("target")
    p_sp.add_argument("--voice", default=None)
    p_sp.add_argument("--theme", default=None)
    p_sp.add_argument("--date", default=None)
    p_sp.add_argument("--skill", default=None)
    p_sp.add_argument("--force", action="store_true")
    p_sp.add_argument("--claude-shim", action="store_true")

    p_set = sub.add_parser("set", parents=[sub_common], help="Update video status, folder, summary, continuity, or concepts")
    p_set.add_argument("target", nargs="?", default=".")
    p_set.add_argument("--status", choices=VALID_STATUSES, default=None)
    p_set.add_argument("--title", default=None)
    p_set.add_argument("--theme", default=None)
    p_set.add_argument("--folder", default=None)
    p_set.add_argument("--render", default=None)
    p_set.add_argument("--brief", default=None)
    p_set.add_argument("--summary", default=None)
    p_set.add_argument("--continuity", default=None)
    p_set.add_argument("--concepts", default=None)
    p_set.add_argument("--assets", default=None)
    p_set.add_argument("--notes", default=None)
    p_set.add_argument("--if-exists", action="store_true")

    p_val = sub.add_parser("validate", parents=[sub_common], help="Validate series.json schema, IDs, statuses, and folders")
    p_val.add_argument("--fix", action="store_true")

    p_md = sub.add_parser("render-md", parents=[sub_common], help="Generate read-only SERIES.md summary from series.json")
    p_md.add_argument("-o", "--output", default=None)

    p_rel = sub.add_parser("relink-skills", parents=[sub_common], help="Rewrite videos/*/.skills-dir to this machine's plugin path")
    p_rel.add_argument("--skill", default=None)

    args = ap.parse_args(argv)
    if not args.file and getattr(args, "sub_file", None):
        args.file = args.sub_file
    if args.cmd == "init":
        cmd_init(args)
    elif args.cmd == "add-episode":
        cmd_add_episode(args)
    elif args.cmd == "add-video":
        cmd_add_video(args)
    elif args.cmd == "status":
        cmd_status(args)
    elif args.cmd == "next":
        cmd_next(args)
    elif args.cmd == "context":
        cmd_context(args)
    elif args.cmd == "spawn":
        cmd_spawn(args)
    elif args.cmd == "set":
        cmd_set(args)
    elif args.cmd == "validate":
        cmd_validate(args)
    elif args.cmd == "render-md":
        cmd_render_md(args)
    elif args.cmd == "relink-skills":
        cmd_relink_skills(args)


if __name__ == "__main__":
    main()
