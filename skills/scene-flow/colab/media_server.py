# Text-to-image (Z-Image-Turbo) and text-to-video (Wan 2.1 T2V 1.3B) on a Colab GPU, through ComfyUI
# nodes called directly, after the Isi-dev Google-Colab_Notebooks recipes Z_image_turbo_for_T2I.ipynb
# and Wan2_1_1_3B_T2V_Free.ipynb. Same tunnel, token, and job polling as server.py.
#
# Manual use: upload this file to Colab and run in one cell:
#   !pip install -q fastapi uvicorn && python media_server.py [--models image|video|all]
# then copy the COLAB_URL and COLAB_TOKEN lines. The first run clones ComfyUI at COMFY_COMMIT and
# downloads about 30 GB of weights for "all". Enable "Omit code cell output when saving this notebook".
#
#   POST /image  {"prompt", "width"?, "height"?, "seed"?, "steps"?}                    -> {"job", "seed"}
#   POST /video  {"prompt", "negative_prompt"?, "width"?, "height"?, "frames"?, "fps"?,
#                 "seed"?, "steps"?, "cfg"?}                                           -> {"job", "seed"}
#   GET  /jobs/<job>  202 {"state"} while queued or running, 500 {"error"}, else image/png or video/mp4
import argparse
import gc
import hmac
import json
import os
import queue
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import uuid
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse


MAX_BODY_BYTES = 1024 * 1024
COMFY_DIR = Path("/content/ComfyUI")
COMFY_REPO = "https://github.com/comfyanonymous/ComfyUI.git"
COMFY_COMMIT = "4a4b3409792d499cc36626d76a24fe425f40b5e7"
MODELS = {
    "image": [
        ("diffusion_models", "z_image_turbo_bf16.safetensors",
         "https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/diffusion_models/z_image_turbo_bf16.safetensors"),
        ("text_encoders", "qwen_3_4b.safetensors",
         "https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/text_encoders/qwen_3_4b.safetensors"),
        ("vae", "ae.safetensors",
         "https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/vae/ae.safetensors"),
    ],
    "video": [
        ("diffusion_models", "wan2.1_t2v_1.3B_fp16.safetensors",
         "https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/diffusion_models/wan2.1_t2v_1.3B_fp16.safetensors"),
        ("text_encoders", "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
         "https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors"),
        ("vae", "wan_2.1_vae.safetensors",
         "https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/vae/wan_2.1_vae.safetensors"),
    ],
}
WAN_NEGATIVE = (
    "色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，"
    "多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，静止不动的画面，杂乱的背景，三条腿，背景人很多，倒着走"
)
# name: (type, default, min, max); a None default means required, "seed" defaults to a random value
IMAGE_PARAMS = {
    "prompt": (str, None, 1, 4000),
    "width": (int, 1024, 256, 2048),
    "height": (int, 1024, 256, 2048),
    "seed": (int, "random", 0, 2**32 - 1),
    "steps": (int, 8, 1, 50),
}
VIDEO_PARAMS = {
    "prompt": (str, None, 1, 4000),
    "negative_prompt": (str, WAN_NEGATIVE, 0, 4000),
    "width": (int, 832, 256, 1280),
    "height": (int, 480, 256, 1280),
    "frames": (int, 33, 5, 129),
    "fps": (int, 16, 1, 60),
    "seed": (int, "random", 0, 2**32 - 1),
    "steps": (int, 30, 1, 100),
    "cfg": (float, 3.0, 1.0, 20.0),
}
TOKEN = None
SESSION_ID = uuid.uuid4().hex
LOADED_KINDS = []
MODEL_LOCK = threading.Lock()
_JOBS_LOCK = threading.Lock()
_JOBS = {}
STARTED = time.time()
_IN_FLIGHT = 0
_CLIENTS = {}  # X-Scene-Flow-Client id: time of its last request

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def _authorized(scope):
    expected = TOKEN
    if not expected:
        return False
    authorization = next(
        (value for name, value in scope.get("headers", []) if name.lower() == b"authorization"),
        b"",
    ).decode("latin-1")
    scheme, separator, credential = authorization.partition(" ")
    if not separator or scheme.lower() != "bearer":
        return False
    return hmac.compare_digest(credential.encode("utf-8"), expected.encode("utf-8"))


class AuthAndBodyLimitMiddleware:
    def __init__(self, app, max_bytes):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        if scope.get("path") != "/health" and not _authorized(scope):
            response = JSONResponse({"error": "unauthorized"}, status_code=401)
            await response(scope, receive, send)
            return

        if scope.get("method") not in {"POST", "PUT", "PATCH"}:
            await self.app(scope, receive, send)
            return

        messages = []
        size = 0
        while True:
            message = await receive()
            if message["type"] != "http.request":
                messages.append(message)
                break
            size += len(message.get("body", b""))
            if size > self.max_bytes:
                response = JSONResponse({"error": "too large"}, status_code=413)
                await response(scope, receive, send)
                return
            messages.append(message)
            if not message.get("more_body", False):
                break

        async def replay_receive():
            if messages:
                return messages.pop(0)
            return {"type": "http.request", "body": b"", "more_body": False}

        await self.app(scope, replay_receive, send)


class ActivityMiddleware:
    """Counts authorized requests in flight and when each client last called, for GET /activity."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        global _IN_FLIGHT
        if scope["type"] != "http" or scope.get("path") in {"/health", "/activity"}:
            await self.app(scope, receive, send)
            return
        client = dict(scope.get("headers", [])).get(b"x-scene-flow-client", b"unknown").decode("latin-1")[:64]
        _IN_FLIGHT += 1
        _CLIENTS[client] = time.time()
        try:
            await self.app(scope, receive, send)
        finally:
            _IN_FLIGHT -= 1
            _CLIENTS[client] = time.time()


app.add_middleware(ActivityMiddleware)  # inside the auth middleware, so it sees authorized requests only
app.add_middleware(AuthAndBodyLimitMiddleware, max_bytes=MAX_BODY_BYTES)


def _download(url, target):
    if target.is_file() and target.stat().st_size:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    print(f"downloading {target.name}", flush=True)
    if shutil.which("aria2c"):
        subprocess.run(["aria2c", "--console-log-level=error", "-c", "-x", "16", "-s", "16", "-k", "1M",
                        "-d", str(target.parent), "-o", target.name, url], check=True)
    else:
        partial = target.with_name(target.name + ".part")
        urllib.request.urlretrieve(url, partial)
        partial.rename(target)


def setup(kinds):
    if not (COMFY_DIR / "nodes.py").is_file():
        subprocess.run(["git", "clone", "-q", COMFY_REPO, str(COMFY_DIR)], check=True)
        subprocess.run(["git", "-C", str(COMFY_DIR), "checkout", "-q", COMFY_COMMIT], check=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(COMFY_DIR / "requirements.txt")],
                       check=True)
    for kind in kinds:
        for folder, name, url in MODELS[kind]:
            _download(url, COMFY_DIR / "models" / folder / name)
    sys.path.insert(0, str(COMFY_DIR))
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")


def _free_memory():
    import comfy.model_management

    comfy.model_management.unload_all_models()
    gc.collect()
    comfy.model_management.soft_empty_cache()


def _generate_image(params, output_path):
    import torch
    from comfy_extras.nodes_model_advanced import ModelSamplingAuraFlow
    from comfy_extras.nodes_sd3 import EmptySD3LatentImage
    from nodes import CLIPLoader, CLIPTextEncode, ConditioningZeroOut, KSampler, UNETLoader, VAEDecode, VAELoader
    from PIL import Image

    # T4 (sm_75) has no native bf16; the notebook loads the weights as fp8 there to avoid crashes
    weight_dtype = "fp8_e4m3fn" if torch.cuda.get_device_capability()[0] < 8 else "default"
    try:
        with torch.inference_mode():
            clip = CLIPLoader().load_clip("qwen_3_4b.safetensors", "lumina2", "default")[0]
            positive = CLIPTextEncode().encode(clip, params["prompt"])[0]
            del clip
            _free_memory()
            negative = ConditioningZeroOut().zero_out(positive)[0]
            latent = EmptySD3LatentImage.execute(width=params["width"], height=params["height"], batch_size=1)[0]
            model = UNETLoader().load_unet("z_image_turbo_bf16.safetensors", weight_dtype)[0]
            model = ModelSamplingAuraFlow().patch_aura(model, 3)[0]
            samples = KSampler().sample(model, params["seed"], params["steps"], 1.0, "res_multistep", "simple",
                                        positive, negative, latent)[0]
            del model
            _free_memory()
            vae = VAELoader().load_vae("ae.safetensors")[0]
            image = VAEDecode().decode(vae, samples)[0][0]
            del vae
            Image.fromarray((image.cpu().numpy() * 255).round().astype("uint8")).save(output_path)
    finally:
        _free_memory()


def _generate_video(params, output_path):
    import torch
    from comfy_extras.nodes_hunyuan import EmptyHunyuanLatentVideo
    from comfy_extras.nodes_model_advanced import ModelSamplingSD3
    from nodes import CLIPLoader, CLIPTextEncode, KSampler, UNETLoader, VAEDecode, VAELoader

    width, height = params["width"], params["height"]
    try:
        with torch.inference_mode():
            clip = CLIPLoader().load_clip("umt5_xxl_fp8_e4m3fn_scaled.safetensors", "wan", "default")[0]
            positive = CLIPTextEncode().encode(clip, params["prompt"])[0]
            negative = CLIPTextEncode().encode(clip, params["negative_prompt"])[0]
            del clip
            _free_memory()
            latent = EmptyHunyuanLatentVideo.execute(width=width, height=height, length=params["frames"],
                                                     batch_size=1)[0]
            model = UNETLoader().load_unet("wan2.1_t2v_1.3B_fp16.safetensors", "default")[0]
            model = ModelSamplingSD3().patch(model, 8)[0]
            samples = KSampler().sample(model, params["seed"], params["steps"], params["cfg"], "uni_pc", "simple",
                                        positive, negative, latent)[0]
            del model
            _free_memory()
            vae = VAELoader().load_vae("wan_2.1_vae.safetensors")[0]
            frames = VAEDecode().decode(vae, samples)[0]
            del vae
            pixels = (frames.cpu().numpy() * 255).round().astype("uint8")
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
             "-r", str(params["fps"]), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
             "-movflags", "+faststart", str(output_path)],
            input=pixels.tobytes(), check=True,
        )
    finally:
        _free_memory()


def _parse(payload, spec):
    if not isinstance(payload, dict):
        raise ValueError("invalid request")
    unknown = set(payload) - set(spec)
    if unknown:
        raise ValueError("unknown fields: " + ", ".join(sorted(unknown)))
    params = {}
    for name, (kind, default, low, high) in spec.items():
        value = payload.get(name, default)
        if value is None:
            raise ValueError(f"{name} is required")
        if value == "random":
            value = secrets.randbelow(high + 1)
        if kind is float and type(value) is int:
            value = float(value)
        if type(value) is not kind:
            raise ValueError(f"{name} must be {kind.__name__}")
        size = len(value.strip()) if kind is str else value
        if not low <= size <= high:
            raise ValueError(f"{name} must be in [{low}, {high}]" + (" characters" if kind is str else ""))
        params[name] = value.strip() if kind is str else value
    if params["width"] % 16 or params["height"] % 16:
        raise ValueError("width and height must be multiples of 16")
    if "frames" in params and (params["frames"] - 1) % 4:
        raise ValueError("frames must be 4n+1, such as 33 or 81")
    return params


def _run_job(job_id, generate, params, output_path):
    with MODEL_LOCK:
        with _JOBS_LOCK:
            _JOBS[job_id]["state"] = "running"
        try:
            generate(params, output_path)
            state, error = "done", None
        except Exception as exc:
            output_path.unlink(missing_ok=True)
            state, error = "error", str(exc) or type(exc).__name__
    with _JOBS_LOCK:
        _JOBS[job_id].update(state=state, error=error)


async def _submit(request, kind, spec, generate, suffix, media_type):
    if kind not in LOADED_KINDS:
        return JSONResponse({"error": f"{kind} models not loaded; start with --models {kind} or all"}, status_code=400)
    try:
        params = _parse(await request.json(), spec)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JSONResponse({"error": "invalid JSON"}, status_code=400)
    except ValueError as error:
        return JSONResponse({"error": str(error)}, status_code=400)
    job_id = uuid.uuid4().hex
    output_path = Path(tempfile.gettempdir()) / f"colab-{kind}-{job_id}{suffix}"
    with _JOBS_LOCK:
        _JOBS[job_id] = {"state": "queued", "error": None, "path": output_path, "media_type": media_type}
    try:
        threading.Thread(target=_run_job, args=(job_id, generate, params, output_path), daemon=True).start()
    except Exception:
        with _JOBS_LOCK:
            _JOBS.pop(job_id, None)
        return JSONResponse({"error": f"could not start {kind} job"}, status_code=500)
    return {"job": job_id, "seed": params["seed"]}


@app.get("/activity")
async def activity():
    with _JOBS_LOCK:
        jobs = sum(job["state"] in {"queued", "running"} for job in _JOBS.values())
    now = time.time()
    return {"active": _IN_FLIGHT + jobs, "uptime": round(now - STARTED),
            "clients": {client: round(now - seen) for client, seen in _CLIENTS.items()}}


@app.get("/health")
def health():
    return {"ok": True, "session": SESSION_ID, "models": LOADED_KINDS}


@app.post("/image")
async def submit_image(request: Request):
    return await _submit(request, "image", IMAGE_PARAMS, _generate_image, ".png", "image/png")


@app.post("/video")
async def submit_video(request: Request):
    return await _submit(request, "video", VIDEO_PARAMS, _generate_video, ".mp4", "video/mp4")


@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if job is None:
            return JSONResponse({"error": "unknown job"}, status_code=404)
        job = dict(job)
    if job["state"] in {"queued", "running"}:
        return JSONResponse({"state": job["state"]}, status_code=202)
    if job["state"] == "error":
        return JSONResponse({"error": job["error"]}, status_code=500)
    return FileResponse(job["path"], media_type=job["media_type"])


def _cloudflared_path():
    installed = shutil.which("cloudflared")
    if installed:
        return installed
    path = Path(tempfile.gettempdir()) / "cloudflared"
    if not path.is_file():
        urllib.request.urlretrieve(
            "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64",
            path,
        )
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return str(path)


def _start_cloudflared():
    process = subprocess.Popen(
        [_cloudflared_path(), "tunnel", "--url", "http://127.0.0.1:8000"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )
    url_ready = queue.Queue(maxsize=1)

    def drain_output():
        pattern = re.compile(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com")
        if process.stdout is None:
            return
        for line in process.stdout:
            match = pattern.search(line)
            if match:
                try:
                    url_ready.put_nowait(match.group(0))
                except queue.Full:
                    pass

    reader = threading.Thread(target=drain_output, daemon=True)
    reader.start()
    try:
        url = url_ready.get(timeout=90)
    except queue.Empty as error:
        _stop_cloudflared(process)
        raise RuntimeError("cloudflared did not provide a quick tunnel URL") from error
    return process, reader, url


def _stop_cloudflared(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main():
    global TOKEN, LOADED_KINDS
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", choices=["image", "video", "all"], default="all",
                        help="which weights to download and serve (default all)")
    parser.add_argument("--state", help="write the URL and token to this file (mode 0600) instead of printing the token")
    args = parser.parse_args()
    LOADED_KINDS = ["image", "video"] if args.models == "all" else [args.models]
    setup(LOADED_KINDS)
    TOKEN = secrets.token_urlsafe(32)
    process, _, url = _start_cloudflared()
    print(f"COLAB_URL={url}", flush=True)
    if args.state:
        with os.fdopen(os.open(args.state, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as state:
            json.dump({"url": url, "token": TOKEN}, state)
    else:
        print(f"COLAB_TOKEN={TOKEN}", flush=True)
    try:
        import uvicorn

        uvicorn.run(app, host="127.0.0.1", port=8000)
    finally:
        _stop_cloudflared(process)


if __name__ == "__main__":
    main()
