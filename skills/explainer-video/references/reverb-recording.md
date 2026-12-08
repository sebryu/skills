# Record a Reverb voice reference

Start with `$explainer-video help me record my Reverb voice`. Choose the language you’ll narrate in and record two separate takes of one short passage. For different narration languages, record a reference in each one.

1. Use a quiet room and keep your microphone at a steady distance. On a Mac, open QuickTime Player and choose **File → New Audio Recording**, select your microphone, and set **Quality** to **Maximum**. [Apple’s QuickTime recording instructions](https://support.apple.com/guide/quicktime-player/record-audio-qtpf25d6f827/mac)
2. Read in the voice you’d use to explain something to a friend. Aim for about 6–9 seconds of clear speech. For English, try “First, we’ll look at what changed. Then I’ll show you how it works with a simple example.” For Polish, try “Najpierw zobaczymy, co się zmieniło. Potem pokażę ci na prostym przykładzie, jak to działa.”
3. Listen to both takes and pick the one with the clearest words, steady level, and natural pace. Trim long silence at the beginning and end, leaving the first and last sounds intact. The usable clip should be at most 10 seconds, with one speaker and no music, echo, or distorted peaks. Re-record if the clip sounds clipped or distant.
4. Save the trimmed audio locally. If you make a transcript, write the exact words you actually said in a UTF-8 `.txt` file with the same name as the audio. Keep the transcript and trim aligned.

## Prepare and try the reference

Reverb in this skill runs on Apple silicon. It uses an existing MLX Audio environment with its models cached under `REVERB_HOME/cache`. When setting it up on a new Mac with `uv` and `ffmpeg` available, create it once:

```sh
export REVERB_HOME="${REVERB_HOME:-$HOME/.local/share/reverb-tts}"
mkdir -p "$REVERB_HOME"
uv venv --python 3.12 "$REVERB_HOME/.venv"
uv pip install --python "$REVERB_HOME/.venv/bin/python" 'mlx-audio==0.6.7'
HF_HOME="$REVERB_HOME/cache" "$REVERB_HOME/.venv/bin/hf" download nativ-community/Reverb-TTS-bf16
HF_HOME="$REVERB_HOME/cache" "$REVERB_HOME/.venv/bin/hf" download mlx-community/whisper-large-v3-turbo-asr-fp16
```

The one-time downloads contain the public models. Narration and reference transcription run locally. [MLX Audio’s Reverb documentation](https://github.com/Neywa-Labs/mlx-audio/blob/main/mlx_audio/tts/models/reverb/README.md)

To prepare a WAV for auditioning, supply paths to the trimmed source and to a new output file. The conversion keeps the speech timing and leaves an existing output alone.

```sh
ffmpeg -n -i "/path/to/trimmed-recording.aif" -map 0:a:0 -ac 1 -ar 24000 \
  -c:a pcm_s24le "/path/to/reference-en.wav"
```

Generate a short sample using a sentence you did not read in the reference. Use the normal explainer TTS command with `--provider reverb --language en --reference "/path/to/reference-en.wav"`. Listen for likeness, complete words, and natural phrasing. When the result sounds right, put the WAV and its optional matching transcript in the private `references/` folder under the active Reverb home. Use the filename `reference-en.wav` for English or `reference-pl.wav` for Polish. Share the skill folder separately from the local runtime and recordings.
