"""Shared base for explainer scenes: 3b1b-like palette, text helpers, and audio-synced segments."""
import subprocess

from manim import *

BG = "#0f1117"
MONO = "Menlo"
SANS = "Helvetica Neue"
SEGMENT_GAP = 0.7  # silence after each narration clip


def audio_seconds(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return float(out)


def label(text, size=28, color=WHITE, font=SANS, **kw):
    return Text(text, font=font, font_size=size, color=color, **kw)


def code(text, size=24, color=YELLOW):
    return Text(text, font=MONO, font_size=size, color=color)


class ExplainerScene(Scene):
    """Wrap each beat in `segment("id")` ... `finish_segment()` so animation waits for its narration."""

    def setup(self):
        self.camera.background_color = BG

    def segment(self, seg_id):
        path = f"audio/{seg_id}.mp3"
        self._segment = (self.renderer.time, audio_seconds(path) + SEGMENT_GAP)
        self.add_sound(path)

    def finish_segment(self):
        start, length = self._segment
        remaining = length - (self.renderer.time - start)
        if remaining > 0:
            self.wait(remaining)
