#!/usr/bin/env node
/**
 * Local Preview Studio server for scene-flow.
 *
 * Scans workspace/channel folders for HyperFrames / scene-flow projects, merges
 * series.json metadata, and manages a single active `hyperframes@0.9.84 preview`
 * server on port 3002 so users can switch and preview projects in one click.
 */
import { createServer, request as httpRequest } from "node:http";
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { basename, dirname, extname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const PUBLIC_DIR = join(HERE, "public");
const HYPERFRAMES_VERSION = "0.9.84";
const DEFAULT_APP_PORT = 4173;
const DEFAULT_PREVIEW_PORT = 3002;
const MAX_LOG_LINES = 150;

const SKIP_DIRS = new Set([
  "node_modules",
  ".git",
  ".hyperframes",
  "snapshots",
  "renders",
  "assets",
  "parts",
  "scripts",
  "research",
  ".venv",
  "__pycache__",
]);

const MIME_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".mjs": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ico": "image/x-icon",
};

/** Resolve the roots persistence JSON path (configurable for isolated tests). */
export function defaultRootsFile() {
  if (process.env.SCENE_FLOW_PREVIEW_ROOTS) {
    return resolve(process.env.SCENE_FLOW_PREVIEW_ROOTS);
  }
  return join(homedir(), ".config", "scene-flow", "preview-roots.json");
}

/** Read saved root directories from disk. */
export function readRoots(rootsFile = defaultRootsFile()) {
  try {
    const raw = JSON.parse(readFileSync(rootsFile, "utf8"));
    const list = Array.isArray(raw?.roots) ? raw.roots : [];
    return [...new Set(list.filter((p) => typeof p === "string" && p.trim()).map((p) => resolve(p)))];
  } catch {
    return [];
  }
}

/** Persist deduplicated root directories to disk. */
export function writeRoots(roots, rootsFile = defaultRootsFile()) {
  mkdirSync(dirname(rootsFile), { recursive: true });
  const clean = [...new Set(roots.filter((p) => typeof p === "string" && p.trim()).map((p) => resolve(p)))];
  writeFileSync(rootsFile, JSON.stringify({ roots: clean }, null, 2) + "\n", "utf8");
  return clean;
}

/** Safely read and parse a JSON file, returning null on missing/invalid input. */
function readJsonSafe(filePath) {
  try {
    return JSON.parse(readFileSync(filePath, "utf8"));
  } catch {
    return null;
  }
}

/** Normalize path separators for matching series.json relative folder entries. */
function normRel(p) {
  return p.replace(/\\/g, "/").replace(/^\.\/+/, "").replace(/\/+$/, "");
}

/** Build a lookup map of normalized relative folder -> series metadata from series.json. */
function loadSeriesIndex(rootDir) {
  const seriesPath = join(rootDir, "series.json");
  const data = readJsonSafe(seriesPath);
  if (!data || !Array.isArray(data.episodes)) return { seriesName: null, byFolder: new Map() };
  const byFolder = new Map();
  for (const ep of data.episodes) {
    const formats = ep?.formats || {};
    for (const fmt of Object.keys(formats)) {
      const items = Array.isArray(formats[fmt]) ? formats[fmt] : [];
      for (const v of items) {
        if (typeof v?.folder === "string" && v.folder.trim()) {
          byFolder.set(normRel(v.folder), {
            videoId: v.id || null,
            episodeId: ep.id || null,
            episodeTitle: ep.title || null,
            status: v.status || "planned",
            part: v.part ?? null,
            render: v.render || "",
            notes: v.notes || "",
            brief: v.brief || "",
            updated: v.updated || "",
          });
        }
      }
    }
  }
  return { seriesName: data?.series?.name || null, byFolder };
}

/** Extract composition duration (seconds) and scene count from built index.html if present. */
function inspectBuiltHtml(indexPath) {
  try {
    const html = readFileSync(indexPath, "utf8");
    const isComposition = html.includes("data-composition-id") || html.includes("data-start=");
    if (!isComposition) return { isComposition: false, duration: null, scenes: 0 };
    const durMatch = html.match(/id="root"[^>]*data-duration="([\d.]+)"/);
    const scenes = (html.match(/class="scene\b/g) || []).length;
    return {
      isComposition: true,
      duration: durMatch ? Number(durMatch[1]) : null,
      scenes,
    };
  } catch {
    return { isComposition: false, duration: null, scenes: 0 };
  }
}

/**
 * Recursively scan a root directory (up to maxDepth) for scene-flow / HyperFrames projects.
 * Detects directories carrying `meta.json` or a HyperFrames `index.html`.
 */
export function scanWorkspace(rootDir, maxDepth = 4) {
  const absRoot = resolve(rootDir);
  if (!existsSync(absRoot) || !statSync(absRoot).isDirectory()) {
    throw new Error(`Root folder not found: ${absRoot}`);
  }

  const { seriesName, byFolder } = loadSeriesIndex(absRoot);
  const projects = [];

  function walk(dir, depth) {
    const metaPath = join(dir, "meta.json");
    const indexPath = join(dir, "index.html");
    const meta = readJsonSafe(metaPath);
    const built = existsSync(indexPath) ? inspectBuiltHtml(indexPath) : { isComposition: false, duration: null, scenes: 0 };

    if (meta || built.isComposition) {
      const rel = normRel(relative(absRoot, dir) || ".");
      const seriesEntry = byFolder.get(rel) || null;
      const rendersDir = join(dir, "renders");
      let renders = [];
      try {
        renders = readdirSync(rendersDir).filter((f) => /\.(mp4|mov|webm)$/i.test(f));
      } catch {}

      projects.push({
        id: meta?.id || basename(dir),
        name: meta?.name || basename(dir),
        dir,
        relPath: rel,
        projectName: basename(dir),
        theme: meta?.theme || "custom",
        format: meta?.format || "9x16",
        createdAt: meta?.createdAt || null,
        hasBuild: built.isComposition,
        duration: built.duration,
        scenes: built.scenes,
        hasScript: existsSync(join(dir, "SCRIPT.md")),
        hasVoice: existsSync(join(dir, "assets", "audio", "voiceover.mp3")),
        renders,
        series: seriesEntry,
        status: seriesEntry?.status || (built.isComposition ? "built" : "draft"),
      });
      return; // Do not descend into sub-folders of an already matched project.
    }

    if (depth >= maxDepth) return;
    let entries = [];
    try {
      entries = readdirSync(dir, { withFileTypes: true });
    } catch {
      return;
    }
    for (const entry of entries) {
      if (!entry.isDirectory()) continue;
      if (entry.name.startsWith(".") || SKIP_DIRS.has(entry.name)) continue;
      walk(join(dir, entry.name), depth + 1);
    }
  }

  walk(absRoot, 0);
  projects.sort((a, b) => (b.createdAt || "").localeCompare(a.createdAt || "") || a.relPath.localeCompare(b.relPath));
  return { root: absRoot, seriesName, projects };
}

/** Locate the cached hyperframes@0.9.84 CLI entrypoint for fast startup, or fall back to npx. */
export function resolveHyperframesCommand(version = HYPERFRAMES_VERSION) {
  const localAppData = process.env.LOCALAPPDATA || join(homedir(), "AppData", "Local");
  const npxDirs = [
    join(localAppData, "npm-cache", "_npx"),
    join(homedir(), ".npm", "_npx"),
  ];
  for (const base of npxDirs) {
    if (!existsSync(base)) continue;
    let entries = [];
    try {
      entries = readdirSync(base, { withFileTypes: true });
    } catch {
      continue;
    }
    for (const e of entries) {
      if (!e.isDirectory()) continue;
      const pkgFile = join(base, e.name, "node_modules", "hyperframes", "package.json");
      const binFile = join(base, e.name, "node_modules", "hyperframes", "bin", "hyperframes.mjs");
      const pkg = readJsonSafe(pkgFile);
      if (pkg?.version === version && existsSync(binFile)) {
        return { cmd: process.execPath, prefixArgs: [binFile], usesNpx: false };
      }
    }
  }
  const npxCmd = process.platform === "win32" ? "npx.cmd" : "npx";
  return { cmd: npxCmd, prefixArgs: ["--yes", `hyperframes@${version}`], usesNpx: true };
}

/** Kill a child process tree reliably on Windows and POSIX. */
function killProcessTree(child) {
  return new Promise((resolveDone) => {
    if (!child || child.exitCode !== null || child.killed) {
      resolveDone();
      return;
    }
    const timer = setTimeout(resolveDone, 3500);
    child.once("close", () => {
      clearTimeout(timer);
      resolveDone();
    });
    if (process.platform === "win32" && child.pid) {
      const killer = spawn("taskkill", ["/PID", String(child.pid), "/T", "/F"], {
        stdio: "ignore",
        windowsHide: true,
      });
      killer.on("error", () => child.kill("SIGTERM"));
    } else {
      child.kill("SIGTERM");
    }
  });
}

/** Poll a local HTTP URL until it responds or timeout expires. */
async function waitForHttpReady(url, child, timeoutMs = 25000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (child.exitCode !== null) {
      throw new Error(`Preview exited early with code ${child.exitCode}`);
    }
    try {
      const res = await fetch(url, { signal: AbortSignal.timeout(1500) });
      if (res.ok) return true;
    } catch {}
    await new Promise((r) => setTimeout(r, 250));
  }
  throw new Error(`Timed out waiting for Studio server at ${url}`);
}

/** Manages the single active HyperFrames preview child process. */
export class PreviewManager {
  constructor(port = DEFAULT_PREVIEW_PORT) {
    this.defaultPort = port;
    this.child = null;
    this.state = "idle"; // idle | starting | running | error
    this.projectDir = null;
    this.projectName = null;
    this.port = port;
    this.serverUrl = null;
    this.studioUrl = null;
    this.error = null;
    this.startedAt = null;
    this.logs = [];
    this._lock = Promise.resolve();
  }

  _pushLog(stream, chunk) {
    const lines = String(chunk).split(/\r?\n/).filter((l) => l.trim());
    for (const line of lines) {
      this.logs.push(`[${stream}] ${line}`);
      if (this.logs.length > MAX_LOG_LINES) this.logs.shift();
    }
  }

  status() {
    return {
      state: this.state,
      projectDir: this.projectDir,
      projectName: this.projectName,
      port: this.port,
      serverUrl: this.serverUrl,
      studioUrl: this.studioUrl,
      pid: this.child?.pid || null,
      startedAt: this.startedAt,
      error: this.error,
      logs: this.logs.slice(-60),
    };
  }

  async stop() {
    const prev = this._lock;
    let release;
    this._lock = new Promise((r) => (release = r));
    await prev;
    try {
      await this._stopUnlocked();
      return this.status();
    } finally {
      release();
    }
  }

  async _stopUnlocked() {
    const child = this.child;
    this.child = null;
    if (child) {
      await killProcessTree(child);
    }
    this.state = "idle";
    this.serverUrl = null;
    this.studioUrl = null;
    this.startedAt = null;
  }

  async start(projectDir, requestedPort = this.defaultPort) {
    const prev = this._lock;
    let release;
    this._lock = new Promise((r) => (release = r));
    await prev;
    try {
      const absDir = resolve(projectDir);
      if (!existsSync(absDir) || !statSync(absDir).isDirectory()) {
        throw new Error(`Project folder does not exist: ${absDir}`);
      }
      await this._stopUnlocked();

      const port = Number(requestedPort) || this.defaultPort;
      const pName = basename(absDir);
      this.state = "starting";
      this.projectDir = absDir;
      this.projectName = pName;
      this.port = port;
      this.error = null;
      this.logs = [];

      const { cmd, prefixArgs, usesNpx } = resolveHyperframesCommand();
      const args = [
        ...prefixArgs,
        "preview",
        "--foreground",
        "--no-open",
        "--force-new",
        `--port=${port}`,
        "--json",
      ];

      this._pushLog("sys", `Starting preview for ${pName} (${absDir}) on port ${port}`);
      const child = spawn(cmd, args, {
        cwd: absDir,
        stdio: ["ignore", "pipe", "pipe"],
        windowsHide: true,
        shell: usesNpx && process.platform === "win32",
      });
      this.child = child;

      let readyPayload = null;
      let stdoutBuf = "";
      child.stdout.on("data", (d) => {
        const txt = String(d);
        this._pushLog("out", txt);
        stdoutBuf += txt;
        for (const line of stdoutBuf.split(/\r?\n/)) {
          const trimmed = line.trim();
          if (!trimmed.startsWith("{")) continue;
          try {
            const parsed = JSON.parse(trimmed);
            if (parsed.serverUrl || parsed.studioUrl || parsed.url || parsed.port) {
              readyPayload = parsed;
            }
          } catch {}
        }
      });
      child.stderr.on("data", (d) => this._pushLog("err", d));
      child.on("close", (code) => {
        if (this.child === child) {
          this.child = null;
          if (this.state === "running" || this.state === "starting") {
            this.state = code === 0 ? "idle" : "error";
            if (code !== 0) this.error = `Preview stopped with exit code ${code}`;
            this.serverUrl = null;
            this.studioUrl = null;
          }
        }
      });

      const deadline = Date.now() + 25000;
      while (Date.now() < deadline && !readyPayload) {
        if (child.exitCode !== null) {
          throw new Error(`Preview exited early (code ${child.exitCode}). Check logs.`);
        }
        await new Promise((r) => setTimeout(r, 200));
      }

      const activePort = Number(readyPayload?.port) || port;
      const serverUrl = readyPayload?.serverUrl || readyPayload?.url || `http://localhost:${activePort}`;
      const studioUrl = readyPayload?.studioUrl || `${serverUrl}/#project/${encodeURIComponent(pName)}`;

      await waitForHttpReady(`http://127.0.0.1:${activePort}/`, child, 10000);
      this.port = activePort;
      this.serverUrl = serverUrl;
      this.studioUrl = studioUrl;
      this.startedAt = new Date().toISOString();
      this.state = "running";
      return this.status();
    } catch (err) {
      await this._stopUnlocked();
      this.state = "error";
      this.error = err.message;
      throw err;
    } finally {
      release();
    }
  }
}

const SKIP_FS_NAMES = new Set([
  "$Recycle.Bin",
  "System Volume Information",
  "Recovery",
  "Config.Msi",
]);

/** List logical Windows drives (or '/' on POSIX) for the in-app folder browser. */
export function listDrives() {
  if (process.platform !== "win32") return ["/"];
  const drives = [];
  for (let code = 67; code <= 90; code++) {
    const drive = `${String.fromCharCode(code)}:\\`;
    try {
      if (existsSync(drive)) drives.push(drive);
    } catch {}
  }
  return drives.length ? drives : ["C:\\"];
}

/** List subdirectories of `dir` for the in-app folder picker, marking scene-flow channels/projects. */
export function listDirectory(dir) {
  const drives = listDrives();
  const target = dir && String(dir).trim() ? resolve(String(dir).trim()) : homedir();
  if (!existsSync(target) || !statSync(target).isDirectory()) {
    throw new Error(`Thư mục không tồn tại: ${target}`);
  }
  const parentDir = dirname(target);
  const parent = parentDir !== target ? parentDir : null;

  let rawEntries = [];
  try {
    rawEntries = readdirSync(target, { withFileTypes: true });
  } catch (err) {
    throw new Error(`Không đọc được thư mục ${target}: ${err.message}`);
  }

  const entries = [];
  for (const e of rawEntries) {
    if (!e.isDirectory()) continue;
    if (e.name.startsWith(".") || SKIP_FS_NAMES.has(e.name) || e.name === "node_modules") continue;
    const full = join(target, e.name);
    let hasSeries = false;
    let hasProject = false;
    try {
      hasSeries = existsSync(join(full, "series.json"));
      hasProject = existsSync(join(full, "meta.json")) || existsSync(join(full, "index.html"));
    } catch {}
    entries.push({ name: e.name, path: full, hasSeries, hasProject });
  }
  entries.sort((a, b) => Number(b.hasSeries || b.hasProject) - Number(a.hasSeries || a.hasProject) || a.name.localeCompare(b.name));

  return { dir: target, parent, drives, entries };
}

/** Open a native Windows folder selection dialog via PowerShell STA (with single-flight timeout). */
let activeBrowseChild = null;
function browseWindowsFolder(initialDir) {
  return new Promise((resolveDir, rejectDir) => {
    if (process.platform !== "win32") {
      rejectDir(new Error("Native folder dialog is only supported on Windows"));
      return;
    }
    if (activeBrowseChild && activeBrowseChild.exitCode === null) {
      killProcessTree(activeBrowseChild);
      activeBrowseChild = null;
    }
    const init = initialDir && existsSync(initialDir) ? initialDir : "";
    const script = [
      "Add-Type -AssemblyName System.Windows.Forms",
      "$d = New-Object System.Windows.Forms.FolderBrowserDialog",
      "$d.Description = 'Chon thu muc goc chua cac project scene-flow'",
      "$d.ShowNewFolderButton = $false",
      init ? `$d.SelectedPath = '${init.replace(/'/g, "''")}'` : "",
      "$res = $d.ShowDialog()",
      "if ($res -eq [System.Windows.Forms.DialogResult]::OK) { Write-Output $d.SelectedPath }",
    ].filter(Boolean).join("; ");

    const ps = spawn("powershell", ["-NoProfile", "-STA", "-Command", script], {
      stdio: ["ignore", "pipe", "pipe"],
      windowsHide: true,
    });
    activeBrowseChild = ps;
    const timeout = setTimeout(() => {
      if (ps.exitCode === null) killProcessTree(ps);
      rejectDir(new Error("Hộp thoại Windows phản hồi quá lâu"));
    }, 60000);

    let out = "";
    let err = "";
    ps.stdout.on("data", (d) => (out += d));
    ps.stderr.on("data", (d) => (err += d));
    ps.on("close", (code) => {
      clearTimeout(timeout);
      if (activeBrowseChild === ps) activeBrowseChild = null;
      if (code !== 0 && !out.trim()) {
        rejectDir(new Error(err.trim() || `Folder dialog failed (code ${code})`));
        return;
      }
      const chosen = out.trim();
      resolveDir(chosen || null);
    });
  });
}

function sendJson(res, status, data) {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
  });
  res.end(body);
}

async function readBodyJson(req) {
  const chunks = [];
  let total = 0;
  for await (const c of req) {
    total += c.length;
    if (total > 1024 * 1024) throw new Error("Request body too large");
    chunks.push(c);
  }
  const raw = Buffer.concat(chunks).toString("utf8").trim();
  return raw ? JSON.parse(raw) : {};
}

function proxyToStudio(req, res, previewState, overridePath = null) {
  if (previewState.state !== "running" || !previewState.port) {
    res.writeHead(503, { "Content-Type": "text/plain; charset=utf-8" });
    res.end("HyperFrames Studio is not running");
    return;
  }
  const targetPort = previewState.port;
  const targetPath = overridePath ?? (req.url || "/");
  const headers = { ...req.headers };
  headers.host = `127.0.0.1:${targetPort}`;
  if (headers.origin) headers.origin = `http://127.0.0.1:${targetPort}`;
  if (headers.referer) {
    try {
      const refUrl = new URL(headers.referer);
      headers.referer = `http://127.0.0.1:${targetPort}${refUrl.pathname}${refUrl.search}`;
    } catch {
      headers.referer = `http://127.0.0.1:${targetPort}/`;
    }
  }

  const upstream = httpRequest(
    { hostname: "127.0.0.1", port: targetPort, path: targetPath, method: req.method, headers },
    (upRes) => {
      const outHeaders = { ...upRes.headers };
      delete outHeaders["x-frame-options"];
      delete outHeaders["content-security-policy"];
      res.writeHead(upRes.statusCode || 200, outHeaders);
      upRes.pipe(res);
    }
  );
  upstream.on("error", (err) => {
    if (!res.headersSent) sendJson(res, 502, { error: `Studio proxy error: ${err.message}` });
    else res.end();
  });
  req.pipe(upstream);
}

/** Create the HTTP server (testable without side effects). */
export function createAppServer({ rootsFile = defaultRootsFile(), previewPort = DEFAULT_PREVIEW_PORT, publicDir = PUBLIC_DIR } = {}) {
  const preview = new PreviewManager(previewPort);

  const server = createServer(async (req, res) => {
    try {
      const urlObj = new URL(req.url || "/", "http://127.0.0.1");
      const pathname = urlObj.pathname;

      if (pathname === "/api/health" && req.method === "GET") {
        return sendJson(res, 200, { ok: true, hyperframesVersion: HYPERFRAMES_VERSION });
      }

      if (pathname === "/api/roots" && req.method === "GET") {
        return sendJson(res, 200, { roots: readRoots(rootsFile) });
      }

      if (pathname === "/api/roots" && req.method === "POST") {
        const body = await readBodyJson(req);
        const dir = resolve(String(body.root || ""));
        if (!existsSync(dir) || !statSync(dir).isDirectory()) {
          return sendJson(res, 400, { error: `Thư mục không tồn tại: ${dir}` });
        }
        const roots = writeRoots([dir, ...readRoots(rootsFile)], rootsFile);
        return sendJson(res, 200, { roots, added: dir });
      }

      if (pathname === "/api/roots" && req.method === "DELETE") {
        const body = await readBodyJson(req);
        const target = resolve(String(body.root || ""));
        const roots = writeRoots(readRoots(rootsFile).filter((r) => r !== target), rootsFile);
        return sendJson(res, 200, { roots });
      }

      if (pathname === "/api/fs/list" && req.method === "GET") {
        const dir = urlObj.searchParams.get("dir") || "";
        return sendJson(res, 200, listDirectory(dir));
      }

      if (pathname === "/api/browse-folder" && req.method === "POST") {
        const body = await readBodyJson(req);
        const chosen = await browseWindowsFolder(body.initialDir);
        if (!chosen) return sendJson(res, 200, { canceled: true, root: null });
        const roots = writeRoots([chosen, ...readRoots(rootsFile)], rootsFile);
        return sendJson(res, 200, { canceled: false, root: chosen, roots });
      }

      if (pathname === "/api/scan" && req.method === "GET") {
        const root = urlObj.searchParams.get("root");
        if (!root) return sendJson(res, 400, { error: "Missing ?root= parameter" });
        const result = scanWorkspace(root);
        const roots = writeRoots([result.root, ...readRoots(rootsFile)], rootsFile);
        return sendJson(res, 200, { ...result, roots });
      }

      if (pathname === "/api/preview/status" && req.method === "GET") {
        return sendJson(res, 200, preview.status());
      }

      if (pathname === "/api/preview/start" && req.method === "POST") {
        const body = await readBodyJson(req);
        if (!body.projectDir) return sendJson(res, 400, { error: "Missing projectDir" });
        const status = await preview.start(String(body.projectDir), body.port || previewPort);
        return sendJson(res, 200, status);
      }

      if (pathname === "/api/preview/stop" && req.method === "POST") {
        const status = await preview.stop();
        return sendJson(res, 200, status);
      }

      if (pathname === "/api/open-folder" && req.method === "POST") {
        const body = await readBodyJson(req);
        const dir = resolve(String(body.dir || ""));
        if (!existsSync(dir) || !statSync(dir).isDirectory()) {
          return sendJson(res, 400, { error: `Thư mục không tồn tại: ${dir}` });
        }
        if (process.platform === "win32") {
          spawn("explorer.exe", [dir], { detached: true, stdio: "ignore" }).unref();
        }
        return sendJson(res, 200, { ok: true, dir });
      }

      // Same-origin proxy entry for embedded HyperFrames Studio iframe (strips X-Frame-Options/CSP)
      if (pathname === "/__studio" || pathname === "/__studio/") {
        return proxyToStudio(req, res, preview.status(), "/");
      }

      // Serve Preview Studio UI files at / and /__sf/*
      if (req.method === "GET" && (pathname === "/" || pathname.startsWith("/__sf/"))) {
        const relPath = pathname === "/" ? "index.html" : pathname.slice("/__sf/".length);
        const target = resolve(publicDir, relPath);
        if (!target.startsWith(resolve(publicDir))) {
          res.writeHead(403);
          res.end("Forbidden");
          return;
        }
        if (existsSync(target) && statSync(target).isFile()) {
          res.writeHead(200, {
            "Content-Type": MIME_TYPES[extname(target)] || "application/octet-stream",
            "Cache-Control": "no-store",
          });
          res.end(readFileSync(target));
          return;
        }
      }

      // Forward Studio's own assets/APIs (/assets/*, /api/projects/*, /__hyperframes_config, etc.)
      if (preview.state === "running") {
        return proxyToStudio(req, res, preview.status());
      }

      res.writeHead(404);
      res.end("Not found");
    } catch (err) {
      if (!res.headersSent) sendJson(res, 500, { error: err.message });
    }
  });

  return { server, preview };
}

function parseCliArgs(argv) {
  let port = Number(process.env.PORT) || DEFAULT_APP_PORT;
  let previewPort = Number(process.env.PREVIEW_PORT) || DEFAULT_PREVIEW_PORT;
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--port" && argv[i + 1]) port = Number(argv[++i]) || port;
    else if (argv[i].startsWith("--port=")) port = Number(argv[i].split("=")[1]) || port;
    else if (argv[i] === "--preview-port" && argv[i + 1]) previewPort = Number(argv[++i]) || previewPort;
    else if (argv[i].startsWith("--preview-port=")) previewPort = Number(argv[i].split("=")[1]) || previewPort;
  }
  return { port, previewPort };
}

const isMain = process.argv[1] && resolve(process.argv[1]) === resolve(fileURLToPath(import.meta.url));
if (isMain) {
  const { port, previewPort } = parseCliArgs(process.argv.slice(2));
  const { server, preview } = createAppServer({ previewPort });

  const shutdown = async () => {
    await preview.stop();
    server.close(() => process.exit(0));
    setTimeout(() => process.exit(0), 2000).unref();
  };
  process.on("SIGINT", shutdown);
  process.on("SIGTERM", shutdown);

  server.listen(port, "127.0.0.1", () => {
    console.log(`SceneFlow Preview Studio running at http://127.0.0.1:${port}`);
    console.log(`Managed HyperFrames preview port: ${previewPort} (hyperframes@${HYPERFRAMES_VERSION})`);
  });
}
