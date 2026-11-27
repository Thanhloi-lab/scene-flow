"""SceneFlow Pipeline Launcher - Standalone Windows Tkinter GUI."""

from __future__ import annotations

import os
import queue
import shutil
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

if sys.platform == "win32":
    import winreg
else:  # pragma: no cover - non-Windows fallback for static inspection
    winreg = None

DEFAULT_SKILL_DIR = Path(r"D:\SceneFlow\skills\scene-flow")
DEFAULT_VIENEU_PYTHON = Path(r"D:\VieNeu-TTS\.venv\Scripts\python.exe")
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def resolve_python_exe() -> str:
    """Return a console python.exe path suitable for capturing stdout/stderr."""
    current = Path(sys.executable)
    if current.name.lower() == "pythonw.exe":
        sibling = current.with_name("python.exe")
        if sibling.exists():
            return str(sibling)
    if current.exists() and current.name.lower() != "pythonw.exe":
        return str(current)
    found = shutil.which("python")
    return found or sys.executable


def _read_registry_path(root: int, subkey: str) -> str:
    """Read and expand a Path value from the Windows Registry."""
    if winreg is None:
        return ""
    try:
        with winreg.OpenKey(root, subkey) as key:
            value, reg_type = winreg.QueryValueEx(key, "Path")
            if not isinstance(value, str):
                return ""
            if reg_type == winreg.REG_EXPAND_SZ:
                return winreg.ExpandEnvironmentStrings(value)
            return os.path.expandvars(value)
    except OSError:
        return ""


def build_subprocess_env(python_exe: str | None = None) -> dict[str, str]:
    """Build subprocess environment with refreshed Registry PATH and UTF-8 encoding."""
    env = os.environ.copy()
    py_dir = str(Path(python_exe or resolve_python_exe()).parent)

    candidates: list[str] = [
        r"C:\Program Files\Git\bin",
        r"C:\Program Files\Git\cmd",
        py_dir,
    ]

    if winreg is not None:
        hklm_path = _read_registry_path(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
        )
        hkcu_path = _read_registry_path(winreg.HKEY_CURRENT_USER, r"Environment")
        for segment in (hklm_path, hkcu_path):
            if segment:
                candidates.extend(segment.split(os.pathsep))

    existing_path = env.get("PATH", "")
    if existing_path:
        candidates.extend(existing_path.split(os.pathsep))

    seen: set[str] = set()
    merged: list[str] = []
    for item in candidates:
        cleaned = item.strip().strip('"')
        if not cleaned:
            continue
        norm = os.path.normcase(os.path.normpath(cleaned))
        if norm not in seen:
            seen.add(norm)
            merged.append(cleaned)

    env["PATH"] = os.pathsep.join(merged)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def resolve_git_bash(env_path: str | None = None) -> str | None:
    """Locate Git Bash on Windows, avoiding WSL system32 bash unless no alternative exists."""
    preferred = [
        Path(r"C:\Program Files\Git\bin\bash.exe"),
        Path(r"C:\Program Files\Git\usr\bin\bash.exe"),
        Path(r"C:\Program Files (x86)\Git\bin\bash.exe"),
    ]
    for path in preferred:
        if path.is_file():
            return str(path)

    found = shutil.which("bash", path=env_path)
    if found:
        lower = found.lower()
        if "system32\\bash.exe" not in lower and "windowsapps\\bash.exe" not in lower:
            return found

    if env_path:
        for directory in env_path.split(os.pathsep):
            candidate = Path(directory.strip('"')) / "bash.exe"
            if candidate.is_file():
                lower = str(candidate).lower()
                if "system32\\bash.exe" not in lower and "windowsapps\\bash.exe" not in lower:
                    return str(candidate)

    return found


def resolve_command_executable(cmd_name: str, env: dict[str, str]) -> str:
    """Resolve an executable or .cmd wrapper on Windows using the refreshed PATH."""
    if os.path.sep in cmd_name or (os.path.altsep and os.path.altsep in cmd_name):
        return cmd_name
    found = shutil.which(cmd_name, path=env.get("PATH"))
    return found or cmd_name


def quote_arg(value: str) -> str:
    """Format an argument cleanly for command preview display."""
    if not value:
        return '""'
    if any(ch in value for ch in (' ', '\t', '"')):
        return f'"{value}"'
    return value


@dataclass
class CommandPlan:
    """Validated execution plan for a single command or a sequential batch."""

    commands: list[list[str]]
    cwd: Path
    display_commands: list[str]


@dataclass
class StepSpec:
    """Definition of a single pipeline action shown in the left pane."""

    step_id: str
    group: str
    title: str
    description: str
    preview_fn: Callable[[dict[str, str]], str]
    plan_fn: Callable[[dict[str, str]], CommandPlan | None]


class SceneFlowLauncherApp:
    """Main Tkinter application window for SceneFlow pipeline execution."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("SceneFlow Pipeline Launcher")
        self.root.geometry("1380x840")
        self.root.minsize(1040, 640)

        self._queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._worker_thread: threading.Thread | None = None
        self._active_proc: subprocess.Popen[bytes] | None = None
        self._proc_lock = threading.Lock()
        self._is_running = False
        self._stop_requested = False

        self._run_buttons: list[ttk.Button] = []
        self._preview_vars: dict[str, tk.StringVar] = {}
        self._steps: list[StepSpec] = []
        self._left_canvas: tk.Canvas | None = None

        self._init_variables()
        self._init_styles()
        self._build_ui()
        self._bind_traces()
        self.refresh_previews()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(60, self._poll_queue)

    def _init_variables(self) -> None:
        default_vieneu = (
            str(DEFAULT_VIENEU_PYTHON)
            if DEFAULT_VIENEU_PYTHON.exists()
            else resolve_python_exe()
        )
        default_skill = str(DEFAULT_SKILL_DIR) if DEFAULT_SKILL_DIR.exists() else str(Path.cwd())

        self.var_project = tk.StringVar(value="")
        self.var_skill = tk.StringVar(value=default_skill)
        self.var_vieneu_python = tk.StringVar(value=default_vieneu)
        self.var_name = tk.StringVar(value="Video mới")
        self.var_theme = tk.StringVar(value="neon3d")
        self.var_format = tk.StringVar(value="9x16")
        self.var_voice = tk.StringVar(value="Hải Đăng")
        self.var_audio = tk.StringVar(value="")
        self.var_asr_model = tk.StringVar(value="small")
        self.var_snapshot_times = tk.StringVar(value="0.6,4.5,9.9")
        self.var_mp4 = tk.StringVar(value="output")
        self.var_status = tk.StringVar(value="Sẵn sàng.")

    def _init_styles(self) -> None:
        style = ttk.Style(self.root)
        for theme_name in ("vista", "clam", "default"):
            if theme_name in style.theme_names():
                style.theme_use(theme_name)
                break

        style.configure("Group.TLabelframe.Label", font=("Segoe UI", 10, "bold"), foreground="#0f4c81")
        style.configure("StepTitle.TLabel", font=("Segoe UI", 9, "bold"))
        style.configure("StepDesc.TLabel", font=("Segoe UI", 8), foreground="#555555")
        style.configure("Run.TButton", font=("Segoe UI", 9, "bold"))
        style.configure("Status.TLabel", font=("Segoe UI", 9))

    def _build_ui(self) -> None:
        main_frame = ttk.Frame(self.root, padding=8)
        main_frame.pack(fill=tk.BOTH, expand=True)

        self._build_config_bar(main_frame)

        paned = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, pady=(8, 0))

        left_container = ttk.Frame(paned, padding=(0, 0, 4, 0))
        right_container = ttk.Frame(paned, padding=(4, 0, 0, 0))
        paned.add(left_container, weight=11)
        paned.add(right_container, weight=10)

        self._build_steps_pane(left_container)
        self._build_console_pane(right_container)

    def _build_config_bar(self, parent: ttk.Frame) -> None:
        cfg_frame = ttk.LabelFrame(parent, text="Cấu hình & Tham số Pipeline", padding=8)
        cfg_frame.pack(fill=tk.X)

        # Row 0-2: directory & executable pickers
        path_rows = [
            ("Thư mục Project:", self.var_project, self._browse_project_dir, "Chọn thư mục"),
            ("Thư mục Skill:", self.var_skill, self._browse_skill_dir, "Chọn thư mục"),
            ("Python (VieNeu local):", self.var_vieneu_python, self._browse_vieneu_python, "Chọn file"),
        ]
        for row_idx, (label_text, var, cmd, btn_text) in enumerate(path_rows):
            ttk.Label(cfg_frame, text=label_text, width=20, anchor="w").grid(
                row=row_idx, column=0, sticky="w", padx=(0, 6), pady=2
            )
            entry = ttk.Entry(cfg_frame, textvariable=var)
            entry.grid(row=row_idx, column=1, columnspan=7, sticky="ew", padx=(0, 6), pady=2)
            ttk.Button(cfg_frame, text=btn_text, command=cmd, width=13).grid(
                row=row_idx, column=8, sticky="e", pady=2
            )

        # Row 3: Quick parameters part 1
        ttk.Label(cfg_frame, text="Tên video:", width=20, anchor="w").grid(
            row=3, column=0, sticky="w", padx=(0, 6), pady=(6, 2)
        )
        ttk.Entry(cfg_frame, textvariable=self.var_name, width=22).grid(
            row=3, column=1, sticky="ew", padx=(0, 10), pady=(6, 2)
        )

        ttk.Label(cfg_frame, text="Theme:").grid(row=3, column=2, sticky="w", padx=(0, 4), pady=(6, 2))
        ttk.Combobox(
            cfg_frame,
            textvariable=self.var_theme,
            values=("neon3d", "toon3d", "cleanui", "stickman", "clips"),
            state="readonly",
            width=11,
        ).grid(row=3, column=3, sticky="w", padx=(0, 10), pady=(6, 2))

        ttk.Label(cfg_frame, text="Format:").grid(row=3, column=4, sticky="w", padx=(0, 4), pady=(6, 2))
        ttk.Combobox(
            cfg_frame,
            textvariable=self.var_format,
            values=("9x16", "16x9"),
            state="readonly",
            width=8,
        ).grid(row=3, column=5, sticky="w", padx=(0, 10), pady=(6, 2))

        ttk.Label(cfg_frame, text="Giọng TTS:").grid(row=3, column=6, sticky="w", padx=(0, 4), pady=(6, 2))
        ttk.Entry(cfg_frame, textvariable=self.var_voice, width=16).grid(
            row=3, column=7, columnspan=2, sticky="ew", pady=(6, 2)
        )

        # Row 4: Quick parameters part 2
        ttk.Label(cfg_frame, text="File Audio / Ref:", width=20, anchor="w").grid(
            row=4, column=0, sticky="w", padx=(0, 6), pady=2
        )
        ttk.Entry(cfg_frame, textvariable=self.var_audio).grid(
            row=4, column=1, columnspan=2, sticky="ew", padx=(0, 6), pady=2
        )
        ttk.Button(cfg_frame, text="Chọn Audio", command=self._browse_audio_file, width=11).grid(
            row=4, column=3, sticky="w", padx=(0, 10), pady=2
        )

        ttk.Label(cfg_frame, text="ASR Model:").grid(row=4, column=4, sticky="w", padx=(0, 4), pady=2)
        ttk.Combobox(
            cfg_frame,
            textvariable=self.var_asr_model,
            values=("small", "medium", "large-v3"),
            state="readonly",
            width=10,
        ).grid(row=4, column=5, sticky="w", padx=(0, 10), pady=2)

        ttk.Label(cfg_frame, text="Snapshot times:").grid(row=4, column=6, sticky="w", padx=(0, 4), pady=2)
        ttk.Entry(cfg_frame, textvariable=self.var_snapshot_times, width=14).grid(
            row=4, column=7, sticky="ew", padx=(0, 8), pady=2
        )

        mp4_box = ttk.Frame(cfg_frame)
        mp4_box.grid(row=4, column=8, sticky="ew", pady=2)
        ttk.Label(mp4_box, text="MP4:").pack(side=tk.LEFT, padx=(0, 4))
        ttk.Entry(mp4_box, textvariable=self.var_mp4, width=12).pack(side=tk.LEFT, fill=tk.X, expand=True)

        cfg_frame.columnconfigure(1, weight=3)
        cfg_frame.columnconfigure(7, weight=1)
        cfg_frame.columnconfigure(8, weight=1)

    def _build_steps_pane(self, parent: ttk.Frame) -> None:
        header = ttk.Label(parent, text="Quy trình chính (Main Flow)", font=("Segoe UI", 10, "bold"))
        header.pack(anchor="w", pady=(0, 4))

        scroll_wrap = ttk.Frame(parent)
        scroll_wrap.pack(fill=tk.BOTH, expand=True)

        canvas = tk.Canvas(scroll_wrap, highlightthickness=0, borderwidth=0)
        scrollbar = ttk.Scrollbar(scroll_wrap, orient=tk.VERTICAL, command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._left_canvas = canvas

        inner_frame = ttk.Frame(canvas, padding=(2, 2, 6, 8))
        window_id = canvas.create_window((0, 0), window=inner_frame, anchor="nw")

        inner_frame.bind(
            "<Configure>",
            lambda _e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(window_id, width=event.width),
        )

        canvas.bind("<Enter>", lambda _e: self._bind_mousewheel(canvas))
        canvas.bind("<Leave>", lambda _e: self._unbind_mousewheel(canvas))

        self._steps = self._create_step_specs()
        grouped: dict[str, list[StepSpec]] = {}
        for step in self._steps:
            grouped.setdefault(step.group, []).append(step)

        for group_name, steps in grouped.items():
            group_box = ttk.LabelFrame(inner_frame, text=group_name, style="Group.TLabelframe", padding=6)
            group_box.pack(fill=tk.X, expand=True, pady=(0, 8))

            for idx, step in enumerate(steps):
                row_frame = ttk.Frame(group_box, padding=(4, 4))
                row_frame.pack(fill=tk.X, expand=True)
                row_frame.columnconfigure(0, weight=1)

                ttk.Label(row_frame, text=step.title, style="StepTitle.TLabel").grid(
                    row=0, column=0, sticky="w"
                )
                ttk.Label(row_frame, text=step.description, style="StepDesc.TLabel").grid(
                    row=1, column=0, sticky="w", pady=(0, 3)
                )

                preview_var = tk.StringVar(value="")
                self._preview_vars[step.step_id] = preview_var
                preview_entry = tk.Entry(
                    row_frame,
                    textvariable=preview_var,
                    state="readonly",
                    font=("Consolas", 9),
                    readonlybackground="#f3f5f8",
                    fg="#1f2937",
                    relief=tk.FLAT,
                    highlightthickness=1,
                    highlightbackground="#d1d5db",
                )
                preview_entry.grid(row=2, column=0, sticky="ew", padx=(0, 8))

                run_btn = ttk.Button(
                    row_frame,
                    text="▶ Chạy",
                    style="Run.TButton",
                    width=10,
                    command=lambda s=step: self._on_run_step(s),
                )
                run_btn.grid(row=0, column=1, rowspan=3, sticky="ns")
                self._run_buttons.append(run_btn)

                if idx < len(steps) - 1:
                    ttk.Separator(group_box, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(4, 2))

    def _build_console_pane(self, parent: ttk.Frame) -> None:
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill=tk.X, pady=(0, 4))

        ttk.Label(toolbar, text="Output Console", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT)

        self.btn_copy = ttk.Button(toolbar, text="📋 Copy Log", command=self._copy_log)
        self.btn_copy.pack(side=tk.RIGHT, padx=(4, 0))

        self.btn_clear = ttk.Button(toolbar, text="🗑 Clear Log", command=self._clear_log)
        self.btn_clear.pack(side=tk.RIGHT, padx=(4, 0))

        self.btn_stop = ttk.Button(toolbar, text="⏹ Dừng", command=self._stop_running, state=tk.DISABLED)
        self.btn_stop.pack(side=tk.RIGHT, padx=(4, 0))

        self.console = scrolledtext.ScrolledText(
            parent,
            wrap=tk.WORD,
            font=("Consolas", 10),
            bg="#111827",
            fg="#e5e7eb",
            insertbackground="#e5e7eb",
            selectbackground="#374151",
            relief=tk.FLAT,
            padx=8,
            pady=8,
            state=tk.DISABLED,
        )
        self.console.pack(fill=tk.BOTH, expand=True)
        self.console.tag_configure("info", foreground="#93c5fd")
        self.console.tag_configure("cmd", foreground="#fcd34d")
        self.console.tag_configure("success", foreground="#6ee7b7")
        self.console.tag_configure("error", foreground="#fca5a5")

        status_bar = ttk.Frame(parent, padding=(2, 4, 2, 0))
        status_bar.pack(fill=tk.X)
        ttk.Label(status_bar, textvariable=self.var_status, style="Status.TLabel", anchor="w").pack(
            fill=tk.X
        )

    def _bind_mousewheel(self, canvas: tk.Canvas) -> None:
        canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_mousewheel(self, canvas: tk.Canvas) -> None:
        canvas.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event: tk.Event) -> None:
        if self._left_canvas is not None:
            delta = int(-1 * (event.delta / 120)) if event.delta else 0
            if delta:
                self._left_canvas.yview_scroll(delta, "units")

    def _bind_traces(self) -> None:
        tracked = (
            self.var_project,
            self.var_skill,
            self.var_vieneu_python,
            self.var_name,
            self.var_theme,
            self.var_format,
            self.var_voice,
            self.var_audio,
            self.var_asr_model,
            self.var_snapshot_times,
            self.var_mp4,
        )
        for var in tracked:
            var.trace_add("write", lambda *_args: self.refresh_previews())

    def _params(self) -> dict[str, str]:
        mp4_name = self.var_mp4.get().strip() or "output"
        if mp4_name.lower().endswith(".mp4"):
            mp4_name = mp4_name[:-4] or "output"
        return {
            "project": self.var_project.get().strip(),
            "skill": self.var_skill.get().strip(),
            "vieneu_python": self.var_vieneu_python.get().strip() or resolve_python_exe(),
            "name": self.var_name.get().strip() or "Video mới",
            "theme": self.var_theme.get().strip() or "neon3d",
            "format": self.var_format.get().strip() or "9x16",
            "voice": self.var_voice.get().strip() or "Hải Đăng",
            "audio": self.var_audio.get().strip(),
            "asr_model": self.var_asr_model.get().strip() or "small",
            "snapshot_times": self.var_snapshot_times.get().strip() or "0.6,4.5,9.9",
            "mp4": mp4_name,
        }

    def refresh_previews(self) -> None:
        params = self._params()
        for step in self._steps:
            var = self._preview_vars.get(step.step_id)
            if var is not None:
                var.set(step.preview_fn(params))

    def _browse_project_dir(self) -> None:
        initial = self.var_project.get().strip() or r"D:\SceneFlow"
        chosen = filedialog.askdirectory(title="Chọn thư mục Project", initialdir=initial if Path(initial).exists() else None)
        if chosen:
            self.var_project.set(str(Path(chosen)))

    def _browse_skill_dir(self) -> None:
        initial = self.var_skill.get().strip() or str(DEFAULT_SKILL_DIR)
        chosen = filedialog.askdirectory(title="Chọn thư mục Skill", initialdir=initial if Path(initial).exists() else None)
        if chosen:
            self.var_skill.set(str(Path(chosen)))

    def _browse_vieneu_python(self) -> None:
        current = self.var_vieneu_python.get().strip()
        initial_dir = str(Path(current).parent) if current and Path(current).parent.exists() else None
        chosen = filedialog.askopenfilename(
            title="Chọn python.exe cho VieNeu local",
            initialdir=initial_dir,
            filetypes=[("Python Executable", "python*.exe"), ("All Files", "*.*")],
        )
        if chosen:
            self.var_vieneu_python.set(str(Path(chosen)))

    def _browse_audio_file(self) -> None:
        current = self.var_audio.get().strip()
        initial_dir = (
            str(Path(current).parent)
            if current and Path(current).parent.exists()
            else (self.var_project.get().strip() or None)
        )
        chosen = filedialog.askopenfilename(
            title="Chọn File Audio / Ref (.wav / .mp3)",
            initialdir=initial_dir if initial_dir and Path(initial_dir).exists() else None,
            filetypes=[("Audio Files", "*.wav *.mp3"), ("WAV Files", "*.wav"), ("MP3 Files", "*.mp3"), ("All Files", "*.*")],
        )
        if chosen:
            self.var_audio.set(str(Path(chosen)))

    # --- Validation helpers ---

    def _require_project_dir(self, params: dict[str, str]) -> Path | None:
        raw = params["project"]
        if not raw:
            messagebox.showwarning("Thiếu thư mục Project", "Vui lòng chọn 'Thư mục Project' trước khi chạy lệnh này.")
            return None
        path = Path(raw)
        if not path.is_dir():
            messagebox.showwarning(
                "Thư mục Project không tồn tại",
                f"Thư mục Project không tồn tại:\n{path}\n\nHãy chọn thư mục hợp lệ hoặc chạy 'Tạo project mới'.",
            )
            return None
        return path

    def _require_skill_dir(self, params: dict[str, str]) -> Path | None:
        raw = params["skill"]
        if not raw:
            messagebox.showwarning("Thiếu thư mục Skill", "Vui lòng chọn 'Thư mục Skill' trước khi chạy lệnh này.")
            return None
        path = Path(raw)
        if not path.is_dir():
            messagebox.showwarning("Thư mục Skill không tồn tại", f"Thư mục Skill không tồn tại:\n{path}")
            return None
        return path

    def _require_vieneu_python(self, params: dict[str, str]) -> str | None:
        py = params["vieneu_python"]
        if not py or not Path(py).is_file():
            messagebox.showwarning(
                "Thiếu Python VieNeu local",
                f"Không tìm thấy Python executable tại:\n{py or '(trống)'}",
            )
            return None
        return py

    def _optional_cwd(self, params: dict[str, str]) -> Path | None:
        if params["project"] and Path(params["project"]).is_dir():
            return Path(params["project"])
        if params["skill"] and Path(params["skill"]).is_dir():
            return Path(params["skill"])
        messagebox.showwarning(
            "Thiếu thư mục làm việc",
            "Vui lòng chọn 'Thư mục Project' hoặc 'Thư mục Skill' hợp lệ.",
        )
        return None

    # --- Step builders ---

    def _create_step_specs(self) -> list[StepSpec]:
        py = resolve_python_exe()

        def script_path(params: dict[str, str], rel: str) -> str:
            return str(Path(params["skill"]) / "scripts" / rel)

        def make_project_script_step(
            step_id: str,
            group: str,
            title: str,
            desc: str,
            args: list[str],
        ) -> StepSpec:
            preview_cmd = "python " + " ".join(quote_arg(a) for a in args)

            def plan_fn(p: dict[str, str]) -> CommandPlan | None:
                proj = self._require_project_dir(p)
                if proj is None:
                    return None
                return CommandPlan(
                    commands=[[py, *args]],
                    cwd=proj,
                    display_commands=[preview_cmd],
                )

            return StepSpec(step_id, group, title, desc, lambda _p: preview_cmd, plan_fn)

        steps: list[StepSpec] = []

        # 0. Môi trường
        steps.append(
            StepSpec(
                step_id="env_doctor",
                group="0. Môi trường",
                title="HyperFrames Doctor",
                description="Kiểm tra Node, Chromium, FFmpeg và môi trường HyperFrames",
                preview_fn=lambda _p: "npx --yes hyperframes@0.9.84 doctor",
                plan_fn=lambda p: (
                    CommandPlan(
                        commands=[["npx", "--yes", "hyperframes@0.9.84", "doctor"]],
                        cwd=cwd,
                        display_commands=["npx --yes hyperframes@0.9.84 doctor"],
                    )
                    if (cwd := self._optional_cwd(p)) is not None
                    else None
                ),
            )
        )

        steps.append(
            StepSpec(
                step_id="env_gpu",
                group="0. Môi trường",
                title="Kiểm tra GPU / Speech",
                description="Kiểm tra CUDA, GPU và thư viện nhận dạng/đọc tiếng nói",
                preview_fn=lambda p: f'python "{script_path(p, "gpu-check.py")}"',
                plan_fn=lambda p: (
                    CommandPlan(
                        commands=[[py, str(skill / "scripts" / "gpu-check.py")]],
                        cwd=Path(p["project"]) if p["project"] and Path(p["project"]).is_dir() else skill,
                        display_commands=[f'python "{skill / "scripts" / "gpu-check.py"}"'],
                    )
                    if (skill := self._require_skill_dir(p)) is not None
                    else None
                ),
            )
        )

        # 1. Kịch bản & Tạo Project
        steps.append(
            StepSpec(
                step_id="script_check",
                group="1. Kịch bản & Tạo Project",
                title="Kiểm tra SCRIPT.md",
                description="Kiểm tra cấu trúc câu thoại trong SCRIPT.md của project",
                preview_fn=lambda p: f'python "{script_path(p, "scriptmd.py")}" SCRIPT.md',
                plan_fn=lambda p: self._plan_skill_script_in_project(p, "scriptmd.py", ["SCRIPT.md"]),
            )
        )

        def new_proj_preview(p: dict[str, str]) -> str:
            proj_display = p["project"] or "<project>"
            cmd = (
                f'python "{script_path(p, "new-project.py")}" '
                f'"{proj_display}" --name "{p["name"]}" --theme {p["theme"]} --format {p["format"]}'
            )
            if p["audio"]:
                cmd += f' --voice "{p["audio"]}"'
            return cmd

        def new_proj_plan(p: dict[str, str]) -> CommandPlan | None:
            skill = self._require_skill_dir(p)
            if skill is None:
                return None
            if not p["project"]:
                messagebox.showwarning(
                    "Thiếu thư mục Project",
                    "Vui lòng nhập hoặc chọn đường dẫn 'Thư mục Project' cần tạo.",
                )
                return None
            cmd = [
                py,
                str(skill / "scripts" / "new-project.py"),
                p["project"],
                "--name",
                p["name"],
                "--theme",
                p["theme"],
                "--format",
                p["format"],
            ]
            if p["audio"]:
                cmd.extend(["--voice", p["audio"]])
            return CommandPlan(
                commands=[cmd],
                cwd=skill,
                display_commands=[new_proj_preview(p)],
            )

        steps.append(
            StepSpec(
                step_id="new_project",
                group="1. Kịch bản & Tạo Project",
                title="Tạo project mới",
                description="Khởi tạo project mới theo Theme và Format đã chọn",
                preview_fn=new_proj_preview,
                plan_fn=new_proj_plan,
            )
        )

        # 2. Giọng đọc (TTS)
        def vieneu_list_preview(p: dict[str, str]) -> str:
            return f'"{p["vieneu_python"]}" scripts/tts.py --provider local --list'

        def vieneu_list_plan(p: dict[str, str]) -> CommandPlan | None:
            proj = self._require_project_dir(p)
            vpy = self._require_vieneu_python(p) if proj is not None else None
            if proj is None or vpy is None:
                return None
            return CommandPlan(
                commands=[[vpy, "scripts/tts.py", "--provider", "local", "--list"]],
                cwd=proj,
                display_commands=[vieneu_list_preview(p)],
            )

        steps.append(
            StepSpec(
                step_id="tts_vieneu_list",
                group="2. Giọng đọc (TTS)",
                title="Liệt kê giọng VieNeu local",
                description="Xem danh sách giọng có sẵn trong VieNeu-TTS local",
                preview_fn=vieneu_list_preview,
                plan_fn=vieneu_list_plan,
            )
        )

        def vieneu_local_preview(p: dict[str, str]) -> str:
            base = f'"{p["vieneu_python"]}" scripts/tts.py --provider local'
            if p["audio"]:
                return f'{base} --ref "{p["audio"]}"'
            return f'{base} --voice "{p["voice"]}"'

        def vieneu_local_plan(p: dict[str, str]) -> CommandPlan | None:
            proj = self._require_project_dir(p)
            vpy = self._require_vieneu_python(p) if proj is not None else None
            if proj is None or vpy is None:
                return None
            cmd = [vpy, "scripts/tts.py", "--provider", "local"]
            if p["audio"]:
                cmd.extend(["--ref", p["audio"]])
            else:
                cmd.extend(["--voice", p["voice"]])
            return CommandPlan(commands=[cmd], cwd=proj, display_commands=[vieneu_local_preview(p)])

        steps.append(
            StepSpec(
                step_id="tts_vieneu_local",
                group="2. Giọng đọc (TTS)",
                title="Tạo giọng VieNeu local",
                description="Tạo giọng đọc bằng VieNeu-TTS trên máy (ưu tiên File Audio/Ref nếu có)",
                preview_fn=vieneu_local_preview,
                plan_fn=vieneu_local_plan,
            )
        )

        steps.append(
            StepSpec(
                step_id="colab_up",
                group="2. Giọng đọc (TTS)",
                title="Bật Google Colab server",
                description="Khởi động server Colab phục vụ VieNeu-TTS và Whisper ASR",
                preview_fn=lambda p: f'python "{script_path(p, "colab-session.py")}" up',
                plan_fn=lambda p: self._plan_skill_script_optional_project(p, "colab-session.py", ["up"]),
            )
        )

        def colab_tts_preview(p: dict[str, str]) -> str:
            if p["audio"]:
                return f'python scripts/tts.py --ref "{p["audio"]}"'
            return f'python scripts/tts.py --voice "{p["voice"]}"'

        def colab_tts_plan(p: dict[str, str]) -> CommandPlan | None:
            proj = self._require_project_dir(p)
            if proj is None:
                return None
            cmd = [py, "scripts/tts.py"]
            if p["audio"]:
                cmd.extend(["--ref", p["audio"]])
            else:
                cmd.extend(["--voice", p["voice"]])
            return CommandPlan(commands=[cmd], cwd=proj, display_commands=[colab_tts_preview(p)])

        steps.append(
            StepSpec(
                step_id="tts_vieneu_colab",
                group="2. Giọng đọc (TTS)",
                title="Tạo giọng VieNeu Colab",
                description="Tạo giọng đọc qua server Google Colab",
                preview_fn=colab_tts_preview,
                plan_fn=colab_tts_plan,
            )
        )

        steps.append(
            make_project_script_step(
                "tts_vibi",
                "2. Giọng đọc (TTS)",
                "Tạo giọng Vibi",
                "Sinh voiceover bằng nhà cung cấp Vibi",
                ["scripts/tts.py", "--provider", "vibi"],
            )
        )
        steps.append(
            make_project_script_step(
                "tts_elevenlabs",
                "2. Giọng đọc (TTS)",
                "Tạo giọng ElevenLabs",
                "Sinh voiceover bằng ElevenLabs API",
                ["scripts/tts.py", "--provider", "elevenlabs"],
            )
        )
        steps.append(
            StepSpec(
                step_id="colab_down",
                group="2. Giọng đọc (TTS)",
                title="Tắt Google Colab server",
                description="Đóng phiên Google Colab sau khi tạo giọng / ASR xong",
                preview_fn=lambda p: f'python "{script_path(p, "colab-session.py")}" down',
                plan_fn=lambda p: self._plan_skill_script_optional_project(p, "colab-session.py", ["down"]),
            )
        )

        # 3. ASR & Căn khớp (Alignment)
        steps.append(
            StepSpec(
                step_id="asr_colab",
                group="3. ASR & Căn khớp (Alignment)",
                title="ASR trên Colab",
                description="Nhận dạng giọng nói lấy timestamp từng từ qua Colab",
                preview_fn=lambda p: f'python scripts/asr.py {p["asr_model"]}',
                plan_fn=lambda p: self._plan_project_py(p, ["scripts/asr.py", p["asr_model"]]),
            )
        )
        steps.append(
            StepSpec(
                step_id="asr_local",
                group="3. ASR & Căn khớp (Alignment)",
                title="ASR Local (whisper.cpp)",
                description="Chạy Whisper ASR cục bộ bằng whisper.cpp",
                preview_fn=lambda p: f'python scripts/asr.py {p["asr_model"]} --local',
                plan_fn=lambda p: self._plan_project_py(p, ["scripts/asr.py", p["asr_model"], "--local"]),
            )
        )

        align_scripts = [
            ("scripts/plan-beats.py", "Bước 1: plan-beats.py", "Phân chia nhịp (beats) từ SCRIPT.md"),
            ("scripts/align-asr.py", "Bước 2: align-asr.py", "Căn khớp lời thoại với kết quả ASR"),
            ("scripts/syl-times.py", "Bước 3: syl-times.py", "Tính mốc thời gian cho từng âm tiết"),
            ("scripts/fix-syl.py", "Bước 4: fix-syl.py", "Hiệu chỉnh các mốc âm tiết và từ"),
            ("scripts/silences.py", "Bước 5: silences.py", "Phát hiện và cân chỉnh khoảng lặng"),
        ]

        def align_all_plan(p: dict[str, str]) -> CommandPlan | None:
            proj = self._require_project_dir(p)
            if proj is None:
                return None
            return CommandPlan(
                commands=[[py, script] for script, _, _ in align_scripts],
                cwd=proj,
                display_commands=[f"python {script}" for script, _, _ in align_scripts],
            )

        steps.append(
            StepSpec(
                step_id="align_all",
                group="3. ASR & Căn khớp (Alignment)",
                title="Chạy toàn bộ Alignment (5 bước tuần tự)",
                description="Chạy lần lượt plan-beats -> align-asr -> syl-times -> fix-syl -> silences (dừng nếu lỗi)",
                preview_fn=lambda _p: " && ".join(f"python {s}" for s, _, _ in align_scripts),
                plan_fn=align_all_plan,
            )
        )

        for idx, (script_rel, title, desc) in enumerate(align_scripts, start=1):
            steps.append(
                make_project_script_step(
                    f"align_step_{idx}",
                    "3. ASR & Căn khớp (Alignment)",
                    title,
                    desc,
                    [script_rel],
                )
            )

        # 4. Media, Build & Preview
        steps.append(
            make_project_script_step(
                "make_media",
                "4. Media, Build & Preview",
                "Xử lý Media (cắt/làm mờ)",
                "Chạy scripts/make-media.py chuẩn bị ảnh/video nền",
                ["scripts/make-media.py"],
            )
        )

        def make_sh_preview(_p: dict[str, str]) -> str:
            bash_path = resolve_git_bash() or "bash"
            return f'{quote_arg(bash_path)} scripts/make.sh'

        def make_sh_plan(p: dict[str, str]) -> CommandPlan | None:
            proj = self._require_project_dir(p)
            if proj is None:
                return None
            env = build_subprocess_env(p["vieneu_python"])
            bash_path = resolve_git_bash(env.get("PATH"))
            if not bash_path or not Path(bash_path).exists():
                messagebox.showwarning(
                    "Không tìm thấy Git Bash",
                    "Không tìm thấy bash.exe (Git for Windows). Vui lòng cài Git for Windows hoặc thêm vào PATH.",
                )
                return None
            return CommandPlan(
                commands=[[bash_path, "scripts/make.sh"]],
                cwd=proj,
                display_commands=[f'{quote_arg(bash_path)} scripts/make.sh'],
            )

        steps.append(
            StepSpec(
                step_id="build_make_sh",
                group="4. Media, Build & Preview",
                title="Build video (make.sh)",
                description="Chạy scripts/make.sh bằng Git Bash để build timeline HTML",
                preview_fn=make_sh_preview,
                plan_fn=make_sh_plan,
            )
        )

        steps.append(
            StepSpec(
                step_id="npm_check",
                group="4. Media, Build & Preview",
                title="Kiểm tra cấu trúc",
                description="Chạy npm run check kiểm tra cấu trúc project",
                preview_fn=lambda _p: "npm run check",
                plan_fn=lambda p: (
                    CommandPlan(
                        commands=[["npm", "run", "check"]],
                        cwd=proj,
                        display_commands=["npm run check"],
                    )
                    if (proj := self._require_project_dir(p)) is not None
                    else None
                ),
            )
        )

        steps.append(
            make_project_script_step(
                "audit_sync",
                "4. Media, Build & Preview",
                "Kiểm tra đồng bộ",
                "Kiểm tra đồng bộ âm thanh và hình ảnh trong đoạn 0..120s",
                ["scripts/audit-sync.py", "0", "120"],
            )
        )

        steps.append(
            StepSpec(
                step_id="snapshot",
                group="4. Media, Build & Preview",
                title="Chụp Snapshot",
                description="Chụp ảnh khung hình kiểm tra bố cục vào snapshots/v1",
                preview_fn=lambda p: f'npx hyperframes snapshot --at {p["snapshot_times"]} --no-end -o snapshots/v1',
                plan_fn=lambda p: (
                    CommandPlan(
                        commands=[[
                            "npx",
                            "hyperframes",
                            "snapshot",
                            "--at",
                            p["snapshot_times"],
                            "--no-end",
                            "-o",
                            "snapshots/v1",
                        ]],
                        cwd=proj,
                        display_commands=[
                            f'npx hyperframes snapshot --at {p["snapshot_times"]} --no-end -o snapshots/v1'
                        ],
                    )
                    if (proj := self._require_project_dir(p)) is not None
                    else None
                ),
            )
        )

        steps.append(
            StepSpec(
                step_id="preview",
                group="4. Media, Build & Preview",
                title="Mở Preview",
                description="Khởi chạy trình xem trước HyperFrames ở chế độ nền",
                preview_fn=lambda _p: "npx hyperframes preview --background",
                plan_fn=lambda p: (
                    CommandPlan(
                        commands=[["npx", "hyperframes", "preview", "--background"]],
                        cwd=proj,
                        display_commands=["npx hyperframes preview --background"],
                    )
                    if (proj := self._require_project_dir(p)) is not None
                    else None
                ),
            )
        )

        # 5. Render & Postiz
        steps.append(
            StepSpec(
                step_id="render_mp4",
                group="5. Render & Postiz",
                title="Render MP4 (GPU)",
                description="Render video MP4 hoàn chỉnh bằng HyperFrames GPU",
                preview_fn=lambda p: (
                    f'npx --yes hyperframes@0.9.84 render --browser-gpu --player-ready-timeout 180000 -o renders/{p["mp4"]}.mp4'
                ),
                plan_fn=lambda p: (
                    CommandPlan(
                        commands=[[
                            "npx",
                            "--yes",
                            "hyperframes@0.9.84",
                            "render",
                            "--browser-gpu",
                            "--player-ready-timeout",
                            "180000",
                            "-o",
                            f'renders/{p["mp4"]}.mp4',
                        ]],
                        cwd=proj,
                        display_commands=[
                            f'npx --yes hyperframes@0.9.84 render --browser-gpu --player-ready-timeout 180000 -o renders/{p["mp4"]}.mp4'
                        ],
                    )
                    if (proj := self._require_project_dir(p)) is not None
                    else None
                ),
            )
        )

        steps.append(
            make_project_script_step(
                "postiz_channels",
                "5. Render & Postiz",
                "Xem kênh Postiz",
                "Liệt kê các kênh mạng xã hội đã kết nối với Postiz",
                ["scripts/postiz.py", "channels"],
            )
        )

        steps.append(
            StepSpec(
                step_id="postiz_dry_run",
                group="5. Render & Postiz",
                title="Postiz Dry-run",
                description="Kiểm tra dữ liệu đăng bài lên Postiz (chạy thử)",
                preview_fn=lambda p: f'python scripts/postiz.py renders/{p["mp4"]}.mp4 --dry-run',
                plan_fn=lambda p: self._plan_project_py(
                    p, ["scripts/postiz.py", f'renders/{p["mp4"]}.mp4', "--dry-run"]
                ),
            )
        )

        steps.append(
            StepSpec(
                step_id="postiz_draft",
                group="5. Render & Postiz",
                title="Đẩy bản nháp Postiz",
                description="Tải video render lên Postiz dưới dạng bản nháp",
                preview_fn=lambda p: f'python scripts/postiz.py renders/{p["mp4"]}.mp4',
                plan_fn=lambda p: self._plan_project_py(
                    p, ["scripts/postiz.py", f'renders/{p["mp4"]}.mp4']
                ),
            )
        )

        return steps

    def _plan_project_py(self, params: dict[str, str], args: list[str]) -> CommandPlan | None:
        proj = self._require_project_dir(params)
        if proj is None:
            return None
        py = resolve_python_exe()
        return CommandPlan(
            commands=[[py, *args]],
            cwd=proj,
            display_commands=["python " + " ".join(quote_arg(a) for a in args)],
        )

    def _plan_skill_script_in_project(
        self, params: dict[str, str], script_name: str, extra_args: list[str]
    ) -> CommandPlan | None:
        skill = self._require_skill_dir(params)
        if skill is None:
            return None
        proj = self._require_project_dir(params)
        if proj is None:
            return None
        script_file = skill / "scripts" / script_name
        py = resolve_python_exe()
        return CommandPlan(
            commands=[[py, str(script_file), *extra_args]],
            cwd=proj,
            display_commands=[f'python "{script_file}" ' + " ".join(quote_arg(a) for a in extra_args)],
        )

    def _plan_skill_script_optional_project(
        self, params: dict[str, str], script_name: str, extra_args: list[str]
    ) -> CommandPlan | None:
        skill = self._require_skill_dir(params)
        if skill is None:
            return None
        cwd = Path(params["project"]) if params["project"] and Path(params["project"]).is_dir() else skill
        script_file = skill / "scripts" / script_name
        py = resolve_python_exe()
        return CommandPlan(
            commands=[[py, str(script_file), *extra_args]],
            cwd=cwd,
            display_commands=[f'python "{script_file}" ' + " ".join(quote_arg(a) for a in extra_args)],
        )

    # --- Execution & Console ---

    def _on_run_step(self, step: StepSpec) -> None:
        if self._is_running:
            messagebox.showwarning(
                "Đang có lệnh chạy",
                "Một lệnh khác đang thực thi. Vui lòng chờ hoàn tất hoặc bấm 'Dừng'.",
            )
            return

        params = self._params()
        plan = step.plan_fn(params)
        if plan is None:
            return

        self._clear_log()
        self._set_running_state(True, f"Đang chạy: {step.title}")
        self._append_log(f"=== {step.title} ===\n", "info")
        self._append_log(f"Thư mục làm việc: {plan.cwd}\n", "info")

        env = build_subprocess_env(params["vieneu_python"])
        self._stop_requested = False
        self._worker_thread = threading.Thread(
            target=self._run_plan_worker,
            args=(step.title, plan, env),
            daemon=True,
        )
        self._worker_thread.start()

    def _run_plan_worker(self, title: str, plan: CommandPlan, env: dict[str, str]) -> None:
        final_code = 0
        total = len(plan.commands)
        try:
            for idx, (raw_cmd, display_cmd) in enumerate(zip(plan.commands, plan.display_commands), start=1):
                if self._stop_requested:
                    final_code = -1
                    break

                prefix = f"[{idx}/{total}] " if total > 1 else ""
                self._queue.put(("log", (f"\n{prefix}$ {display_cmd}\n", "cmd")))
                self._queue.put(("status", f"Đang chạy {prefix}{display_cmd}"))

                resolved_cmd = [resolve_command_executable(raw_cmd[0], env), *raw_cmd[1:]]
                try:
                    proc = subprocess.Popen(
                        resolved_cmd,
                        cwd=str(plan.cwd),
                        env=env,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        creationflags=CREATE_NO_WINDOW if sys.platform == "win32" else 0,
                    )
                except OSError as exc:
                    self._queue.put(("log", (f"[LỖI KHỞI CHẠY] {exc}\n", "error")))
                    final_code = 1
                    break

                with self._proc_lock:
                    self._active_proc = proc

                if proc.stdout is not None:
                    while True:
                        chunk = proc.stdout.readline()
                        if not chunk:
                            break
                        text = chunk.decode("utf-8", errors="replace").replace("\r\n", "\n")
                        self._queue.put(("log", (text, None)))

                rc = proc.wait()
                with self._proc_lock:
                    self._active_proc = None

                if self._stop_requested:
                    self._queue.put(("log", ("\n[ĐÃ DỪNG BỞI NGƯỜI DÙNG]\n", "error")))
                    final_code = -1
                    break

                if rc != 0:
                    self._queue.put(("log", (f"\n[THẤT BẠI] Exit code: {rc}\n", "error")))
                    final_code = rc
                    break

            if final_code == 0 and not self._stop_requested:
                self._queue.put(("log", (f"\n[HOÀN TẤT] {title} (Exit code: 0)\n", "success")))
        except Exception as exc:  # pragma: no cover - defensive guard
            self._queue.put(("log", (f"\n[NGOẠI LỆ] {exc}\n", "error")))
            final_code = 1
        finally:
            with self._proc_lock:
                self._active_proc = None
            self._queue.put(("done", (title, final_code)))

    def _stop_running(self) -> None:
        if not self._is_running:
            return
        self._stop_requested = True
        self.var_status.set("Đang dừng tiến trình...")
        with self._proc_lock:
            proc = self._active_proc
        if proc is not None:
            self._kill_process_tree(proc)

    def _kill_process_tree(self, proc: subprocess.Popen[bytes]) -> None:
        if sys.platform == "win32":
            try:
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                    creationflags=CREATE_NO_WINDOW,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5,
                )
            except Exception:
                pass
        try:
            if proc.poll() is None:
                proc.kill()
        except Exception:
            pass

    def _poll_queue(self) -> None:
        try:
            while True:
                kind, payload = self._queue.get_nowait()
                if kind == "log":
                    text, tag = payload  # type: ignore[misc]
                    self._append_log(text, tag)
                elif kind == "status":
                    self.var_status.set(str(payload))
                elif kind == "done":
                    title, code = payload  # type: ignore[misc]
                    if code == 0:
                        status_msg = f"Hoàn tất: {title} | Exit code: 0"
                    elif code == -1:
                        status_msg = f"Đã dừng: {title}"
                    else:
                        status_msg = f"Lỗi: {title} | Exit code: {code}"
                    self._set_running_state(False, status_msg)
        except queue.Empty:
            pass
        self.root.after(60, self._poll_queue)

    def _set_running_state(self, running: bool, status_text: str) -> None:
        self._is_running = running
        self.var_status.set(status_text)
        btn_state = tk.DISABLED if running else tk.NORMAL
        for btn in self._run_buttons:
            btn.configure(state=btn_state)
        self.btn_stop.configure(state=tk.NORMAL if running else tk.DISABLED)

    def _append_log(self, text: str, tag: str | None = None) -> None:
        self.console.configure(state=tk.NORMAL)
        if tag:
            self.console.insert(tk.END, text, tag)
        else:
            self.console.insert(tk.END, text)
        self.console.see(tk.END)
        self.console.configure(state=tk.DISABLED)

    def _clear_log(self) -> None:
        self.console.configure(state=tk.NORMAL)
        self.console.delete("1.0", tk.END)
        self.console.configure(state=tk.DISABLED)

    def _copy_log(self) -> None:
        content = self.console.get("1.0", tk.END).rstrip("\n")
        self.root.clipboard_clear()
        self.root.clipboard_append(content)
        self.var_status.set("Đã copy toàn bộ log vào Clipboard.")

    def _on_close(self) -> None:
        if self._is_running:
            if not messagebox.askyesno(
                "Đang chạy lệnh",
                "Đang có lệnh chạy nền. Bạn có muốn dừng tiến trình và đóng ứng dụng không?",
            ):
                return
            self._stop_running()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    SceneFlowLauncherApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
