# Text-to-image and text-to-video on the Colab media server, colab/media_server.py.
#
#   python scripts/gen-media.py image "<prompt>" -o research/gen/<name>.png [--width 1024 --height 1536]
#   python scripts/gen-media.py video "<prompt>" -o assets/video/<scene>.mp4 [--width 480 --height 832 --frames 81]
#
# Start the server first with python "<skill>/scripts/colab-session.py" up --server media. Unset options
# take the server defaults; width and height must be multiples of 16. Prints the file and the seed; record
# both with the prompt in assets/SOURCES.md. The token is never printed.
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import colab

POLL_SECONDS = 5
TIMEOUT = {"image": 900, "video": 3600}

parser = argparse.ArgumentParser(description="Generate an image or a video clip on the Colab media server.")
parser.add_argument("kind", choices=["image", "video"])
parser.add_argument("prompt")
parser.add_argument("-o", "--out", required=True, help="output .png or .mp4")
for name, kind in (("width", int), ("height", int), ("seed", int), ("steps", int)):
    parser.add_argument("--" + name, type=kind)
parser.add_argument("--frames", type=int, help="video only")
parser.add_argument("--fps", type=int, help="video only")
parser.add_argument("--cfg", type=float, help="video only")
parser.add_argument("--negative", dest="negative_prompt", help="video only; replaces the default negative prompt")
args = parser.parse_args()

params = {k: v for k, v in vars(args).items() if k not in ("kind", "out") and v is not None}
if args.kind == "image" and set(params) - {"prompt", "width", "height", "seed", "steps"}:
    sys.exit("--frames, --fps, --cfg and --negative apply to video only")

try:
    job_id, seed = colab.submit_media(args.kind, params)
except colab.ColabHttpError as e:
    sys.exit("%s request rejected: %s" % (args.kind, e))
print("job %s, seed %s" % (job_id, seed), flush=True)

deadline = time.time() + TIMEOUT[args.kind]
transient = 0
while True:
    if time.time() > deadline:
        sys.exit("no %s after %d s; the job may still finish on the server" % (args.kind, TIMEOUT[args.kind]))
    time.sleep(POLL_SECONDS)
    try:
        status, data = colab.get_job(job_id)
    except colab.ColabTransientError:
        transient += 1
        if transient >= 5:
            sys.exit("Could not connect to Colab: the Colab session probably ended or the URL changed.")
        continue
    except colab.ColabHttpError as e:
        sys.exit("job %s failed: %s" % (job_id, e))
    transient = 0
    if status == 500:
        sys.exit("%s generation failed: %s" % (args.kind, data.get("error", "unknown error")))
    if status == 200:
        break

os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
with open(args.out, "wb") as f:
    f.write(data)
print("wrote %s (seed %s)" % (args.out, seed))
