---
name: explainer-video
description: Make a short 3Blue1Brown-style animated explainer video (Manim + local narration from Kokoro or a configured Reverb voice clone) of a concept, session, PR, or system. Use when asked for an "explainer video", "3b1b video", "animated explanation", "make a video explaining X", or "explain this so it's easy to digest" as a video. Also use when asked to record or set up a personal Reverb voice for explainer videos. Defaults to the explainer-videos folder under ~/Work.
---

# Explainer video

Use a local agent with shell access. First-run setup requires uv, FFmpeg, and internet access. Optional Reverb narration requires Apple silicon.

Every video lives in its own folder under **`~/Work/explainer-videos/<slug>/`** (override with `EXPLAINER_ROOT`). Never write projects anywhere else. Shared venvs live in the root: `.venv` (manim) and `.venv-tts` (Kokoro TTS, models in `.models/kokoro`).

```
~/Work/explainer-videos/<slug>/
  narration.json   # [[segment_id, text], ...] — the script, one entry per beat
  scene.py         # class Explainer(ExplainerScene)
  audio/*.mp3      # generated narration + manifest.json (cache)
  <slug>.mp4       # final video
  frames/grid.png  # 8-frame contact sheet for review
```

Set `S` to the absolute path of the `scripts/` directory next to this `SKILL.md`. Set `EXPLAINER_ROOT` to override the default output directory when needed.

For a recording-only request, start with [Record a voice reference](#record-a-voice-reference).

## Workflow

1. **Setup:** `bash "$S/setup.sh"` (creates root, both venvs and the Kokoro model files once; checks ffmpeg).
2. **Understand the concept from sources first.** Read the available source material for the request. Use the current conversation or authorized chat history for a session, the PR diff and relevant code for a PR, and the implementation or documentation for a system. The video must be correct; don't animate guesses.
3. **Scaffold:** `bash "$S/new_project.sh" <slug>` (kebab-case slug).
4. **Write `narration.json`.** Target length × ~2.5 words/s (60 s ≈ 140–150 words), 4–6 segments: hook / why the naive way fails / the idea step by step / caveat / takeaway. Plain spoken prose in the narration language: no code syntax, no braces, spell out symbols ("standard input", not "stdin"). One idea per sentence.
5. **Generate audio:** `"${EXPLAINER_ROOT:-$HOME/Work/explainer-videos}/.venv-tts/bin/python" "$S/tts.py" <dir>`. Free and offline. It prints per-segment seconds; only changed segments are regenerated. For Polish narration, use the saved Polish Reverb voice by default when configured. For English, use Kokoro `af_heart` unless the user asks for their cloned voice. Follow [Reverb narration](#reverb-narration) for the language flags. Kokoro supports `KOKORO_VOICE` and `KOKORO_SPEED` overrides.
6. **Write `scene.py`.** Start with `from explainer_base import *`, subclass `ExplainerScene`, class name must be `Explainer`. Wrap each beat in `self.segment("sN")` … `self.finish_segment()` — the base pads with waits so visuals never run ahead of or behind the voice. Budget animation `run_time`s inside each segment to roughly match when the narration mentions each thing.
7. **Render:** `bash "$S/render.sh" <dir> l` for a fast draft, `h` (1080p60) for the final.
8. **Open the contact sheet with an image viewer** (`frames/grid.png`). Fix every overlap, overflow, or clipped text, then re-render. Repeat until clean. Tell the user what you verified, including whether you reviewed audio playback.
9. **Deliver:** Share the final MP4 with its absolute path, running time, and main beats. Open it locally if the user asks.

## Reverb narration

For Polish narration with a saved reference, append `--provider reverb --language pl` to the step 5 command. For a request to use the user's cloned voice in English, append `--provider reverb --language en`. If a Polish reference is needed, follow the [recording guide](references/reverb-recording.md). The default voice reference is `references/reference-en.wav` or `references/reference-pl.wav` under the active Reverb home. New installations default to `~/.local/share/reverb-tts`. Set `REVERB_HOME` to reuse a different location or pass `--reference /absolute/path/to/clip.wav` to audition a different recording.

Reverb uses BF16 and 16 generation steps. English starts with seed 137 for repeatable first passes. Use `--seed` to audition another delivery in a separate one-segment project. Keep the selected seed with the audition and choose the final reading before timing the animation.

If the reference has an exact transcript in a matching `.txt` file, Reverb uses it directly. Otherwise, Whisper transcribes the reference locally in memory. The cache accounts for the reference, transcript, text, and seed. Check pronunciation and pacing in the per-segment MP3s.

### Record a voice reference

Invoke `$explainer-video help me record my Reverb voice` to get a passage and recording instructions. For this request, or when the user wants a cloned voice and has no reference yet, follow the [Reverb recording guide](references/reverb-recording.md). Use the narration language for the reference and store recordings outside the skill folder.

## Visual style (3b1b-like)

- Dark background (`BG`), colored strokes (BLUE, TEAL, GOLD, GREEN, RED), minimal text, motion that tells the story: things *move* between boxes, transform, get crossed out.
- Use `label()` / `code()` (Pango `Text`). **No `MathTex`/`Tex`** — LaTeX isn't installed. No emoji (Pango renders them poorly).
- Keep the frame within x∈[-7,7], y∈[-4,4]. Boxes ~5 wide; keep text in a box ≤ box width: monospace at size 16 ≈ 0.12 units/char.
- Reserve the bottom edge (`to_edge(DOWN, buff=0.35)`) for a step caption and swap it with `Transform`; reserve the top for a small title.
- Place labels with explicit `move_to(box.get_center() + offset)` rather than chained `next_to` near other content — chained `next_to` is what causes most overlaps.
- Clear the stage between acts with `FadeOut(Group(*self.mobjects))`.
- Never show real secrets, PII, or tokens on screen — use obvious dummies.
