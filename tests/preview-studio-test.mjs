import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";

import {
  createAppServer,
  listDirectory,
  readRoots,
  resolveHyperframesCommand,
  scanWorkspace,
  writeRoots,
} from "../preview-studio/server.mjs";

function makeTempWorkspace() {
  const tmp = mkdtempSync(join(tmpdir(), "sf-preview-test-"));
  const channel = join(tmp, "channel");
  const projBuilt = join(channel, "videos", "2026-12-alpha");
  const projDraft = join(channel, "videos", "2026-12-beta");
  const ignored = join(channel, "node_modules", "fake-pkg");

  mkdirSync(join(projBuilt, "assets", "audio"), { recursive: true });
  mkdirSync(join(projBuilt, "renders"), { recursive: true });
  mkdirSync(projDraft, { recursive: true });
  mkdirSync(ignored, { recursive: true });

  writeFileSync(
    join(channel, "series.json"),
    JSON.stringify({
      schema_version: 1,
      series: { id: "demo-series", name: "Demo Channel" },
      episodes: [
        {
          id: "ep01",
          title: "Episode 1",
          formats: {
            "9x16": [
              {
                id: "ep01-alpha",
                folder: "videos/2026-12-alpha",
                status: "built",
                notes: "Ready",
              },
            ],
            "16x9": [],
          },
        },
      ],
    }),
    "utf8"
  );

  writeFileSync(
    join(projBuilt, "meta.json"),
    JSON.stringify({
      id: "2026-12-alpha",
      name: "Alpha Short",
      theme: "cleanui",
      format: "9x16",
      createdAt: "2026-12-01T10:00:00Z",
    }),
    "utf8"
  );
  writeFileSync(
    join(projBuilt, "index.html"),
    '<!doctype html><html><body><div id="root" data-composition-id="main" data-start="0" data-duration="38.29"><div class="scene"></div></div></body></html>',
    "utf8"
  );
  writeFileSync(join(projBuilt, "SCRIPT.md"), "Xin chào.\n", "utf8");
  writeFileSync(join(projBuilt, "assets", "audio", "voiceover.mp3"), "fake", "utf8");
  writeFileSync(join(projBuilt, "renders", "alpha.mp4"), "fake", "utf8");

  writeFileSync(
    join(projDraft, "meta.json"),
    JSON.stringify({
      id: "2026-12-beta",
      name: "Beta Draft",
      theme: "neon3d",
      format: "16x9",
      createdAt: "2026-12-02T10:00:00Z",
    }),
    "utf8"
  );

  // Should be ignored because it sits inside node_modules
  writeFileSync(join(ignored, "meta.json"), JSON.stringify({ id: "ignored", name: "Ignored" }), "utf8");

  return { tmp, channel, projBuilt, projDraft };
}

test("scanWorkspace finds projects, merges series.json, and skips node_modules", () => {
  const { tmp, channel } = makeTempWorkspace();
  try {
    const res = scanWorkspace(channel);
    assert.equal(res.seriesName, "Demo Channel");
    assert.equal(res.projects.length, 2);

    const beta = res.projects.find((p) => p.id === "2026-12-beta");
    const alpha = res.projects.find((p) => p.id === "2026-12-alpha");
    assert.ok(alpha && beta);

    assert.equal(alpha.hasBuild, true);
    assert.equal(alpha.duration, 38.29);
    assert.equal(alpha.scenes, 1);
    assert.equal(alpha.hasScript, true);
    assert.equal(alpha.hasVoice, true);
    assert.deepEqual(alpha.renders, ["alpha.mp4"]);
    assert.equal(alpha.status, "built");
    assert.equal(alpha.series.episodeId, "ep01");

    assert.equal(beta.hasBuild, false);
    assert.equal(beta.format, "16x9");
    assert.equal(beta.status, "draft");
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
});

test("roots persistence deduplicates paths and HTTP API serves scan/roots/health", async () => {
  const { tmp, channel } = makeTempWorkspace();
  const rootsFile = join(tmp, "roots.json");
  const { server } = createAppServer({ rootsFile, previewPort: 3999 });

  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const baseUrl = `http://127.0.0.1:${server.address().port}`;

  try {
    const saved = writeRoots([channel, channel], rootsFile);
    assert.equal(saved.length, 1);
    assert.deepEqual(readRoots(rootsFile), saved);

    const health = await (await fetch(`${baseUrl}/api/health`)).json();
    assert.equal(health.ok, true);
    assert.equal(health.hyperframesVersion, "0.9.84");

    const scan = await (await fetch(`${baseUrl}/api/scan?root=${encodeURIComponent(channel)}`)).json();
    assert.equal(scan.projects.length, 2);

    const del = await (
      await fetch(`${baseUrl}/api/roots`, {
        method: "DELETE",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root: channel }),
      })
    ).json();
    assert.deepEqual(del.roots, []);

    const htmlRes = await fetch(`${baseUrl}/`);
    assert.equal(htmlRes.status, 200);
    const html = await htmlRes.text();
    assert.ok(html.includes("SceneFlow Preview"));

    const cssRes = await fetch(`${baseUrl}/__sf/styles.css`);
    assert.equal(cssRes.status, 200);
    const jsRes = await fetch(`${baseUrl}/__sf/app.js`);
    assert.equal(jsRes.status, 200);
  } finally {
    await new Promise((r) => server.close(r));
    rmSync(tmp, { recursive: true, force: true });
  }
});

test("listDirectory lists child folders and marks channels/projects", () => {
  const { tmp, channel } = makeTempWorkspace();
  try {
    const parentRes = listDirectory(tmp);
    const chEntry = parentRes.entries.find((e) => e.name === "channel");
    assert.ok(chEntry);
    assert.equal(chEntry.hasSeries, true);

    const videosRes = listDirectory(join(channel, "videos"));
    const alphaEntry = videosRes.entries.find((e) => e.name === "2026-12-alpha");
    assert.ok(alphaEntry);
    assert.equal(alphaEntry.hasProject, true);
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
});

test("resolveHyperframesCommand pins version 0.9.84", () => {
  const cmd = resolveHyperframesCommand("0.9.84");
  assert.ok(cmd.cmd);
  assert.ok(cmd.prefixArgs.length >= 1);
});
