"""Generate and cache one MP3 per explainer narration segment."""

import argparse
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(os.environ.get("EXPLAINER_ROOT", Path.home() / "Work/explainer-videos"))
KOKORO_MODELS = Path(os.environ.get("KOKORO_MODELS", ROOT / ".models/kokoro"))
REVERB_HOME = Path(os.environ.get("REVERB_HOME", Path.home() / ".local/share/reverb-tts")).expanduser()
REVERB_MODEL = "nativ-community/Reverb-TTS-bf16"
REVERB_STEPS = 16
REVERB_EN_SEED = 137
WHISPER_MODEL = "mlx-community/whisper-large-v3-turbo-asr-fp16"


def kokoro_writer(voice, speed):
    import soundfile
    from kokoro_onnx import Kokoro

    model = Kokoro(
        str(KOKORO_MODELS / "kokoro-v1.0.onnx"),
        str(KOKORO_MODELS / "voices-v1.0.bin"),
    )

    def write_wav(text, path):
        samples, rate = model.create(text, voice=voice, speed=speed, lang="en-us")
        soundfile.write(path, samples, rate)

    return write_wav


def reverb_writer(reference, language, reference_language, transcript, seed):
    from mlx_audio.audio_io import write
    from mlx_audio.tts.utils import load as load_tts

    if transcript is None:
        from mlx_audio.stt.utils import load as load_stt

        result = load_stt(WHISPER_MODEL).generate(
            str(reference), language=reference_language, verbose=None
        )
        transcript = result.text.strip()
        if not transcript:
            raise ValueError("Whisper did not detect speech in the Reverb reference.")
    model = load_tts(REVERB_MODEL)

    def write_wav(text, path):
        if seed is not None:
            import mlx.core as mx

            mx.random.seed(seed)
        segment = next(
            model.generate(
                text,
                ref_audio=str(reference),
                ref_text=transcript,
                lang_code=language,
                num_steps=REVERB_STEPS,
            )
        )
        write(str(path), segment.audio, segment.sample_rate)

    return write_wav


def duration(path):
    return float(
        subprocess.check_output(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "csv=p=0", str(path),
            ],
        )
    )


def save_manifest(path, manifest, temporary_dir):
    staged_path = temporary_dir / "manifest.json"
    staged_path.write_text(json.dumps(manifest, indent=1))
    staged_path.replace(path)


def generate_audio(project, provider, voice, cache_key, make_writer):
    audio = project / "audio"
    audio.mkdir(exist_ok=True)
    manifest_path = audio / "manifest.json"
    total = 0.0
    write_wav = None

    # Serialize generation within a project so tracks and their cache agree.
    with (audio / ".narration.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
        segments = json.loads((project / "narration.json").read_text())
        with tempfile.TemporaryDirectory(dir=audio) as temporary:
            temporary_dir = Path(temporary)
            wav = temporary_dir / "segment.wav"
            staged_mp3 = temporary_dir / "segment.mp3"
            for seg_id, text in segments:
                digest = hashlib.sha256(f"{cache_key}|{text}".encode()).hexdigest()
                mp3 = audio / f"{seg_id}.mp3"
                if manifest.get(seg_id) == digest and mp3.is_file():
                    seconds = duration(mp3)
                    state = "cached"
                else:
                    if write_wav is None:
                        write_wav = make_writer()
                    write_wav(text, wav)
                    subprocess.run(
                        [
                            "ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(wav),
                            "-ar", "44100", "-b:a", "128k", str(staged_mp3),
                        ],
                        check=True,
                    )
                    seconds = duration(staged_mp3)
                    if seg_id in manifest:
                        # Invalidate the old digest before publishing different audio.
                        manifest.pop(seg_id)
                        save_manifest(manifest_path, manifest, temporary_dir)
                    staged_mp3.replace(mp3)
                    manifest[seg_id] = digest
                    save_manifest(manifest_path, manifest, temporary_dir)
                    state = "generated"
                total += seconds
                print(
                    f"segment={seg_id} seconds={seconds:.2f} state={state} "
                    f"engine={provider} voice={voice}",
                    flush=True,
                )
    print(f"total_seconds={total:.2f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--provider", choices=("kokoro", "reverb"), default="kokoro")
    parser.add_argument("--language", choices=("en", "pl"), help="Reverb narration language")
    parser.add_argument("--reference", type=Path, help="Override the saved Reverb voice excerpt")
    parser.add_argument("--seed", type=int, help="Reverb seed override (English default: 137)")
    args = parser.parse_args()

    if args.provider == "kokoro":
        if args.language or args.reference or args.seed is not None:
            parser.error("--language, --reference and --seed require --provider reverb")
        voice = os.environ.get("KOKORO_VOICE", "af_heart")
        speed = float(os.environ.get("KOKORO_SPEED", "1.0"))
        generate_audio(
            args.project, "kokoro", voice, f"kokoro|{voice}|{speed}",
            lambda: kokoro_writer(voice, speed),
        )
        return

    language = args.language or "en"
    seed = args.seed
    if seed is None and language == "en":
        seed = REVERB_EN_SEED
    if seed is not None and not 0 <= seed <= 2**32 - 1:
        parser.error("--seed must be between 0 and 4294967295.")

    filename = f"reference-{language}.wav"
    reference = args.reference or REVERB_HOME / "references" / filename
    reference = reference.expanduser()
    if not reference.is_file():
        parser.error(f"Reverb reference is missing at {reference}. See the recording guide or pass --reference.")

    transcript_path = reference.with_suffix(".txt")
    transcript = None
    if transcript_path.is_file() and transcript_path != reference:
        transcript = transcript_path.read_text(encoding="utf-8").strip()
        if not transcript:
            parser.error(f"Reverb reference transcript is empty at {transcript_path}.")

    python = REVERB_HOME / ".venv/bin/python"
    if not python.is_file() or not os.access(python, os.X_OK):
        parser.error("Reverb Python is missing. Set REVERB_HOME to the installed Reverb directory.")
    env = {**os.environ, "HF_HOME": str(REVERB_HOME / "cache"), "HF_HUB_OFFLINE": "1"}
    if Path(sys.prefix).resolve() != (REVERB_HOME / ".venv").resolve():
        os.execve(python, [str(python), str(Path(__file__).resolve()), *sys.argv[1:]], env)
    os.environ.update(env)

    reference_language = language if args.reference is None else None
    with reference.open("rb") as source:
        reference_digest = hashlib.file_digest(source, "sha256").hexdigest()
    cache_key = f"reverb|{REVERB_MODEL}|{WHISPER_MODEL}|{language}|{reference_language}|{reference_digest}"
    if transcript is not None:
        digest = hashlib.sha256(transcript.encode("utf-8")).hexdigest()
        cache_key += f"|transcript={digest}"
    if seed is not None:
        cache_key += f"|steps={REVERB_STEPS}|seed={seed}"
    generate_audio(
        args.project, "reverb", language, cache_key,
        lambda: reverb_writer(reference, language, reference_language, transcript, seed),
    )


if __name__ == "__main__":
    main()
