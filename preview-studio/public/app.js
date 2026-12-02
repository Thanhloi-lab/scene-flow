const el = (id) => document.getElementById(id);

const state = {
  roots: [],
  activeRoot: "",
  projects: [],
  seriesName: null,
  filter: "all",
  search: "",
  preview: { state: "idle", projectDir: null, studioUrl: null, logs: [] },
};

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderSavedRoots() {
  const box = el("savedRoots");
  if (!state.roots.length) {
    box.innerHTML = "";
    return;
  }
  box.innerHTML = state.roots
    .map((r) => {
      const short = r.split(/[\\/]/).filter(Boolean).slice(-2).join("\\") || r;
      const active = r === state.activeRoot ? "active" : "";
      return `
        <div class="root-chip ${active}" data-root="${escapeHtml(r)}" title="${escapeHtml(r)}">
          <span class="label">${escapeHtml(short)}</span>
          <button class="del" data-del="${escapeHtml(r)}" title="Gỡ khỏi danh sách" type="button">×</button>
        </div>`;
    })
    .join("");
}

function filteredProjects() {
  const q = state.search.trim().toLowerCase();
  return state.projects.filter((p) => {
    if (state.filter === "built" && !p.hasBuild) return false;
    if (state.filter === "9x16" && p.format !== "9x16") return false;
    if (state.filter === "16x9" && p.format !== "16x9") return false;
    if (!q) return true;
    return [p.name, p.id, p.relPath, p.theme, p.status]
      .filter(Boolean)
      .some((v) => String(v).toLowerCase().includes(q));
  });
}

function renderProjects() {
  const box = el("projectList");
  const list = filteredProjects();
  if (!state.projects.length) {
    box.innerHTML = state.activeRoot
      ? `<div class="empty-hint">Không tìm thấy project nào trong <code>${escapeHtml(state.activeRoot)}</code>.</div>`
      : `<div class="empty-hint">Chọn hoặc nhập thư mục gốc rồi bấm <strong>Scan</strong> để liệt kê toàn bộ video project.</div>`;
    return;
  }
  if (!list.length) {
    box.innerHTML = `<div class="empty-hint">Không có project nào khớp bộ lọc hiện tại.</div>`;
    return;
  }

  box.innerHTML = list
    .map((p) => {
      const isRunning = state.preview.state === "running" && state.preview.projectDir === p.dir;
      const dur = p.duration ? `${p.duration.toFixed(1)}s` : "";
      const buildBadge = p.hasBuild
        ? `<span class="badge built">Build OK${dur ? " · " + dur : ""}</span>`
        : `<span class="badge nobuild">Chưa build index.html</span>`;
      const statusBadge = p.status ? `<span class="badge">${escapeHtml(p.status)}</span>` : "";
      return `
        <article class="pcard ${isRunning ? "active" : ""}">
          <div class="pcard-top">
            <div>
              <div class="pcard-name">${escapeHtml(p.name)}</div>
              <div class="pcard-rel">${escapeHtml(p.relPath)}</div>
            </div>
          </div>
          <div class="badges">
            <span class="badge theme">${escapeHtml(p.theme)}</span>
            <span class="badge fmt">${escapeHtml(p.format)}</span>
            ${statusBadge}
            ${buildBadge}
          </div>
          <div class="pcard-actions">
            <button class="btn ${isRunning ? "btn-ghost" : "btn-primary"} btn-sm btn-preview"
                    data-preview="${escapeHtml(p.dir)}"
                    ${!p.hasBuild ? 'title="Cần chạy make.sh tạo index.html trước khi preview"' : ""}
                    type="button">
              ${isRunning ? "✓ Đang Preview" : "▶ Preview"}
            </button>
            <button class="btn btn-ghost btn-sm" data-opendir="${escapeHtml(p.dir)}" title="Mở thư mục" type="button">📁</button>
          </div>
        </article>`;
    })
    .join("");
}

function renderPreviewStage(reloadIframe = false) {
  const pv = state.preview;
  const dot = el("statusDot");
  dot.className = `status-dot ${pv.state}`;

  const running = pv.state === "running" && pv.studioUrl;
  const starting = pv.state === "starting";

  el("openTabBtn").disabled = !running;
  el("reloadBtn").disabled = !running;
  el("openDirBtn").disabled = !pv.projectDir;
  el("stopBtn").disabled = !(running || starting);

  if (running) {
    const embedUrl = `/__studio#project/${encodeURIComponent(pv.projectName)}`;
    el("activeTitle").textContent = `${pv.projectName} (:${pv.port})`;
    el("activeSub").textContent = `${pv.projectDir} — ${pv.studioUrl}`;
    el("emptyStage").classList.add("hidden");
    el("loadingOverlay").classList.add("hidden");
    const frame = el("studioFrame");
    frame.classList.remove("hidden");
    if (reloadIframe || frame.dataset.loadedUrl !== embedUrl) {
      frame.dataset.loadedUrl = embedUrl;
      frame.src = embedUrl;
    }
  } else if (starting) {
    el("activeTitle").textContent = `Đang mở ${pv.projectName || ""}...`;
    el("activeSub").textContent = pv.projectDir || "";
    el("emptyStage").classList.add("hidden");
    el("loadingOverlay").classList.remove("hidden");
    el("loadingText").textContent = `Đang khởi động HyperFrames Studio cho ${pv.projectName} trên port ${pv.port}...`;
  } else if (pv.state === "error") {
    el("activeTitle").textContent = `Lỗi khởi động Preview`;
    el("activeSub").textContent = pv.error || "Xem Log để biết chi tiết";
    el("loadingOverlay").classList.add("hidden");
    el("studioFrame").classList.add("hidden");
    el("emptyStage").classList.remove("hidden");
  } else {
    el("activeTitle").textContent = "Chưa chọn project";
    el("activeSub").textContent = "Chọn một project ở danh sách bên trái để chạy HyperFrames Studio (:3002)";
    el("loadingOverlay").classList.add("hidden");
    const frame = el("studioFrame");
    frame.classList.add("hidden");
    frame.src = "about:blank";
    frame.dataset.loadedUrl = "";
    el("emptyStage").classList.remove("hidden");
  }

  el("logContent").textContent = (pv.logs || []).join("\n");
}

async function scanRoot(root) {
  if (!root || !root.trim()) return;
  el("scanBtn").disabled = true;
  el("scanMeta").textContent = "Đang scan...";
  try {
    const data = await api(`/api/scan?root=${encodeURIComponent(root.trim())}`);
    state.activeRoot = data.root;
    state.roots = data.roots || state.roots;
    state.projects = data.projects || [];
    state.seriesName = data.seriesName || null;
    el("rootInput").value = data.root;
    el("scanMeta").textContent = `${state.projects.length} project${state.seriesName ? " · " + state.seriesName : ""}`;
    renderSavedRoots();
    renderProjects();
  } catch (err) {
    el("scanMeta").textContent = err.message;
    alert(err.message);
  } finally {
    el("scanBtn").disabled = false;
  }
}

async function startPreview(projectDir) {
  const prevState = state.preview;
  state.preview = {
    ...prevState,
    state: "starting",
    projectDir,
    projectName: projectDir.split(/[\\/]/).filter(Boolean).pop(),
    port: 3002,
  };
  renderPreviewStage();
  renderProjects();

  try {
    const status = await api("/api/preview/start", {
      method: "POST",
      body: JSON.stringify({ projectDir }),
    });
    state.preview = status;
    renderPreviewStage(true);
    renderProjects();
  } catch (err) {
    state.preview = await api("/api/preview/status").catch(() => ({
      state: "error",
      error: err.message,
      logs: [],
    }));
    if (state.preview.state !== "error") {
      state.preview.state = "error";
      state.preview.error = err.message;
    }
    renderPreviewStage();
    renderProjects();
    el("logDrawer").classList.remove("hidden");
  }
}

async function stopPreview() {
  el("stopBtn").disabled = true;
  state.preview = await api("/api/preview/stop", { method: "POST" });
  renderPreviewStage();
  renderProjects();
}

async function init() {
  const [rootsData, statusData] = await Promise.all([
    api("/api/roots"),
    api("/api/preview/status"),
  ]);
  state.roots = rootsData.roots || [];
  state.preview = statusData;
  renderSavedRoots();
  renderPreviewStage();

  if (state.roots.length) {
    await scanRoot(state.roots[0]);
  }

  setInterval(async () => {
    try {
      const s = await api("/api/preview/status");
      const changed = s.state !== state.preview.state || s.studioUrl !== state.preview.studioUrl || (s.logs?.length !== state.preview.logs?.length);
      state.preview = s;
      if (changed) {
        renderPreviewStage(false);
        renderProjects();
      }
    } catch {}
  }, 3000);
}

// Event bindings
el("scanBtn").addEventListener("click", () => scanRoot(el("rootInput").value));
el("rootInput").addEventListener("keydown", (e) => {
  if (e.key === "Enter") scanRoot(el("rootInput").value);
});

const folderBrowser = { currentDir: "", parentDir: null };

async function loadFolderDir(dir) {
  const entriesBox = el("folderEntries");
  entriesBox.innerHTML = `<div class="empty-hint">Đang đọc thư mục...</div>`;
  try {
    const data = await api(`/api/fs/list?dir=${encodeURIComponent(dir || "")}`);
    folderBrowser.currentDir = data.dir;
    folderBrowser.parentDir = data.parent;
    el("modalPathInput").value = data.dir;
    el("modalCurrentLabel").textContent = data.dir;
    el("upDirBtn").disabled = !data.parent;

    el("drivePills").innerHTML = (data.drives || [])
      .map((d) => {
        const active = data.dir.toUpperCase().startsWith(d.toUpperCase()) ? "active" : "";
        return `<button class="drive-pill ${active}" data-drive="${escapeHtml(d)}" type="button">${escapeHtml(d)}</button>`;
      })
      .join("");

    if (!data.entries.length) {
      entriesBox.innerHTML = `<div class="empty-hint">Thư mục này không có thư mục con nào. Bạn có thể bấm <strong>Chọn thư mục này &amp; Scan</strong> ngay.</div>`;
      return;
    }

    entriesBox.innerHTML = data.entries
      .map((e) => {
        const tags = [
          e.hasSeries ? `<span class="badge built">Kênh (series.json)</span>` : "",
          e.hasProject ? `<span class="badge theme">Project</span>` : "",
        ].join("");
        return `
          <div class="folder-row" data-path="${escapeHtml(e.path)}" title="${escapeHtml(e.path)}">
            <div class="folder-row-left">
              <span>📁</span>
              <span class="folder-name">${escapeHtml(e.name)}</span>
            </div>
            <div class="folder-tags">${tags}</div>
          </div>`;
      })
      .join("");
  } catch (err) {
    entriesBox.innerHTML = `<div class="empty-hint">${escapeHtml(err.message)}</div>`;
  }
}

function closeFolderModal() {
  el("folderModal").classList.add("hidden");
}

el("browseBtn").addEventListener("click", async () => {
  el("folderModal").classList.remove("hidden");
  await loadFolderDir(el("rootInput").value.trim() || state.activeRoot || "");
});

el("closeFolderModalBtn").addEventListener("click", closeFolderModal);
el("cancelFolderBtn").addEventListener("click", closeFolderModal);
el("folderModal").addEventListener("click", (e) => {
  if (e.target === el("folderModal")) closeFolderModal();
});
el("upDirBtn").addEventListener("click", () => {
  if (folderBrowser.parentDir) loadFolderDir(folderBrowser.parentDir);
});
el("goDirBtn").addEventListener("click", () => loadFolderDir(el("modalPathInput").value));
el("modalPathInput").addEventListener("keydown", (e) => {
  if (e.key === "Enter") loadFolderDir(el("modalPathInput").value);
});
el("drivePills").addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-drive]");
  if (btn) loadFolderDir(btn.dataset.drive);
});
el("folderEntries").addEventListener("click", (e) => {
  const row = e.target.closest(".folder-row[data-path]");
  if (row) loadFolderDir(row.dataset.path);
});
el("selectFolderBtn").addEventListener("click", async () => {
  const chosen = folderBrowser.currentDir;
  closeFolderModal();
  if (chosen) await scanRoot(chosen);
});

el("savedRoots").addEventListener("click", async (e) => {
  const delBtn = e.target.closest("button[data-del]");
  if (delBtn) {
    e.stopPropagation();
    const res = await api("/api/roots", {
      method: "DELETE",
      body: JSON.stringify({ root: delBtn.dataset.del }),
    });
    state.roots = res.roots || [];
    renderSavedRoots();
    return;
  }
  const chip = e.target.closest(".root-chip[data-root]");
  if (chip) await scanRoot(chip.dataset.root);
});

el("searchInput").addEventListener("input", (e) => {
  state.search = e.target.value;
  renderProjects();
});

el("filterPills").addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-filter]");
  if (!btn) return;
  state.filter = btn.dataset.filter;
  el("filterPills").querySelectorAll(".pill").forEach((p) => p.classList.toggle("active", p === btn));
  renderProjects();
});

el("projectList").addEventListener("click", async (e) => {
  const pvBtn = e.target.closest("button[data-preview]");
  if (pvBtn) {
    await startPreview(pvBtn.dataset.preview);
    return;
  }
  const dirBtn = e.target.closest("button[data-opendir]");
  if (dirBtn) {
    await api("/api/open-folder", {
      method: "POST",
      body: JSON.stringify({ dir: dirBtn.dataset.opendir }),
    }).catch((err) => alert(err.message));
  }
});

el("openTabBtn").addEventListener("click", () => {
  if (state.preview.studioUrl) window.open(state.preview.studioUrl, "_blank", "noopener");
});

el("reloadBtn").addEventListener("click", () => {
  renderPreviewStage(true);
});

el("openDirBtn").addEventListener("click", () => {
  if (state.preview.projectDir) {
    api("/api/open-folder", {
      method: "POST",
      body: JSON.stringify({ dir: state.preview.projectDir }),
    }).catch((err) => alert(err.message));
  }
});

el("stopBtn").addEventListener("click", stopPreview);
el("toggleLogBtn").addEventListener("click", () => el("logDrawer").classList.toggle("hidden"));
el("closeLogBtn").addEventListener("click", () => el("logDrawer").classList.add("hidden"));

init();
