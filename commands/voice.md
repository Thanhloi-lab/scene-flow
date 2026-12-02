---
description: Generate the voiceover with VieNeu-TTS on a local GPU or on Colab.
argument-hint: [--voice "<preset>" | --ref "<clip.wav>"]
disable-model-invocation: true
---

Generate the voiceover for the project in the working directory. Options: $ARGUMENTS

1. Load the `scene-flow` skill. `<skill>` below is its base directory. Follow its "Voice sources" section.
2. Confirm `SCRIPT.md` exists. Check `python scripts/settings.py VIENEU_PYTHON` (and `AGENTS.md`) for an external `VieNeu-TTS` `.venv` Python path (e.g. `C:\PersonalProject\VieNeu-TTS\.venv\Scripts\python.exe`), and run `python "<skill>/scripts/gpu-check.py"`. If `VIENEU_PYTHON` is set or `gpu-check.py` prints `recommendation: local`, suggest local VieNeu-TTS (note: `v3turbo` also runs locally on CPU via ONNX). Run `"<VIENEU_PYTHON>" scripts/tts.py --provider local $ARGUMENTS` (or `python scripts/tts.py --provider local $ARGUMENTS` if `vieneu` is in the active Python). If the author will align next, run `python scripts/asr.py small --local` when `whisper-cli` is available, or start a Colab session for ASR otherwise, and stop here.
3. Otherwise start a Colab session without asking again; choosing this provider already accepts the compute cost. Run:
   ```bash
   python "<skill>/scripts/colab-session.py" up
   python scripts/tts.py $ARGUMENTS
   ```
   With no options, run `python scripts/tts.py --list` first and let the author pick a voice.
4. If the author will align next, run ASR now with `python scripts/asr.py small` while the session is up.
5. Run `python "<skill>/scripts/colab-session.py" down` as soon as voice and ASR are done. Never print the Colab token.
