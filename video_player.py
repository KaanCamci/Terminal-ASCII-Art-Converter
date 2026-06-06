"""
Video-to-ASCII playback engine.

Reads video files frame-by-frame via OpenCV and renders each frame as
ASCII art in the terminal.  Supports pause/resume, speed control, live
charset switching, background audio via ffplay, and dynamic terminal
resize detection.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time

import cv2
import numpy as np
from rich.console import Console

from converter import AsciiConverter

# Windows non-blocking keyboard input
try:
    import msvcrt

    def _get_key() -> str | None:
        """Return a key character if one is waiting, else None."""
        if msvcrt.kbhit():
            ch = msvcrt.getch()
            try:
                return ch.decode("utf-8", errors="ignore")
            except Exception:
                return None
        return None

except ImportError:
    # Fallback for non-Windows (best-effort)
    import select
    import tty
    import termios

    def _get_key() -> str | None:
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)
            rlist, _, _ = select.select([sys.stdin], [], [], 0)
            if rlist:
                return sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
        return None


# Character-set quick-switch mapping (keys 1-9)
_CHARSET_KEYS = [
    "classic", "minimal", "blocks", "dot_density",
    "braille_simple", "geometric", "stars", "dense", "latin_extended",
]


# ---------------------------------------------------------------------------
# Audio player (uses ffplay from FFmpeg)
# ---------------------------------------------------------------------------

class AudioPlayer:
    """Background audio player using ffplay (part of FFmpeg).

    If ffplay is not installed, all methods are safe no-ops and
    playback continues silently.
    """

    def __init__(self) -> None:
        self._process: subprocess.Popen | None = None
        self._ffplay = shutil.which("ffplay")
        self._muted = False
        self._video_path: str = ""

    @property
    def available(self) -> bool:
        return self._ffplay is not None

    @property
    def muted(self) -> bool:
        return self._muted

    def start(self, video_path: str, offset: float = 0.0) -> None:
        """Start playing the audio track of *video_path* from *offset* seconds."""
        self._video_path = video_path
        if not self.available or self._muted:
            return
        self.stop()
        try:
            cmd = [
                self._ffplay,
                "-nodisp",        # no video window
                "-autoexit",      # quit when done
                "-loglevel", "quiet",
                "-ss", f"{offset:.3f}",
                video_path,
            ]
            # CREATE_NO_WINDOW prevents a console flash on Windows
            kwargs = {}
            if sys.platform == "win32":
                kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            self._process = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                **kwargs,
            )
        except Exception:
            self._process = None

    def stop(self) -> None:
        """Terminate the audio process."""
        if self._process is not None:
            try:
                self._process.terminate()
                self._process.wait(timeout=1)
            except Exception:
                try:
                    self._process.kill()
                except Exception:
                    pass
            self._process = None

    def toggle_mute(self, current_offset: float = 0.0) -> None:
        """Toggle mute.  When un-muting, restart audio from *current_offset*."""
        self._muted = not self._muted
        if self._muted:
            self.stop()
        else:
            self.start(self._video_path, current_offset)


# ---------------------------------------------------------------------------
# Video player
# ---------------------------------------------------------------------------

class VideoPlayer:
    """Terminal-based ASCII video player.

    Parameters
    ----------
    width : int
        Target output width in columns.  If 0, auto-detect from
        terminal size (and re-detect on every frame).
    charset : str
        Initial character-set key.
    color_mode : str
        ``"none"``, ``"256"``, or ``"truecolor"``.
    invert : bool
        Invert brightness mapping.
    edge_detect : bool
        Enable Sobel edge-detection rendering.
    braille : bool
        Use Braille dot-matrix rendering.
    """

    def __init__(
        self,
        width: int = 80,
        charset: str = "universal",
        color_mode: str = "truecolor",
        invert: bool = False,
        edge_detect: bool = False,
        braille: bool = False,
        no_audio: bool = False,
    ):
        self.width = width
        self.charset = charset
        self.color_mode = color_mode
        self.invert = invert
        self.edge_detect = edge_detect
        self.braille = braille
        self.no_audio = no_audio
        self.console = Console()
        self._auto_width = (width == 0)

    def _effective_width(self) -> int:
        """Return the width to use, auto-detecting from terminal if needed."""
        if self._auto_width:
            cols, _ = shutil.get_terminal_size((80, 24))
            return max(cols - 2, 20)  # small margin
        return self.width

    def play(self, path: str) -> None:
        """Open *path* and play it as ASCII art in the terminal."""
        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            self.console.print(f"[bold red]Error:[/] Could not open '{path}'")
            return

        fps = cap.get(cv2.CAP_PROP_FPS) or 24
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        delay = 1.0 / fps

        current_width = self._effective_width()
        converter = AsciiConverter(
            width=current_width,
            charset=self.charset,
            color_mode=self.color_mode,
            invert=self.invert,
            edge_detect=self.edge_detect,
            braille=self.braille,
        )

        audio = AudioPlayer()
        if self.no_audio:
            audio._muted = True
        paused = False
        frame_idx = 0
        speed_mult = 1.0
        last_resize_check = 0.0

        # Prepare terminal
        sys.stdout.write("\033[?25l")   # hide cursor
        sys.stdout.write("\033[2J")     # clear screen
        sys.stdout.flush()

        # Start audio
        audio.start(path, offset=0.0)

        try:
            self._show_hud(fps, frame_idx, total_frames, speed_mult,
                           paused, audio)

            while True:
                # --- handle keyboard input ---
                key = _get_key()
                if key is not None:
                    kl = key.lower()
                    if kl == "q":
                        break
                    elif kl == " ":
                        paused = not paused
                        if paused:
                            audio.stop()
                        else:
                            offset = frame_idx / fps / speed_mult
                            audio.start(path, offset=offset)
                    elif kl == "+" or kl == "=":
                        speed_mult = min(speed_mult + 0.25, 4.0)
                    elif kl == "-":
                        speed_mult = max(speed_mult - 0.25, 0.25)
                    elif kl == "m":
                        offset = frame_idx / fps
                        audio.toggle_mute(current_offset=offset)
                    elif kl in "123456789":
                        idx = int(kl) - 1
                        if idx < len(_CHARSET_KEYS):
                            converter.charset = _CHARSET_KEYS[idx]

                if paused:
                    self._show_hud(fps, frame_idx, total_frames,
                                   speed_mult, paused, audio)
                    time.sleep(0.05)
                    continue

                # --- dynamic terminal resize (check every 0.5s) ---
                now = time.perf_counter()
                if now - last_resize_check > 0.5:
                    new_width = self._effective_width()
                    if new_width != current_width:
                        current_width = new_width
                        converter.width = current_width
                        sys.stdout.write("\033[2J")  # clear on resize
                    last_resize_check = now

                # --- read & render frame ---
                ret, frame = cap.read()
                if not ret:
                    break

                t0 = time.perf_counter()

                ascii_frame = converter.convert_frame(frame)

                # Move cursor home (no clear -> no flicker)
                sys.stdout.write("\033[H")
                sys.stdout.write(ascii_frame)
                # Clear any leftover lines from a previous larger frame
                sys.stdout.write("\033[J")
                sys.stdout.flush()

                frame_idx += 1
                self._show_hud(fps, frame_idx, total_frames,
                               speed_mult, paused, audio)

                # --- frame pacing ---
                elapsed = time.perf_counter() - t0
                target = delay / speed_mult
                if elapsed < target:
                    time.sleep(target - elapsed)

        except KeyboardInterrupt:
            pass
        finally:
            audio.stop()
            cap.release()
            sys.stdout.write("\033[?25h")  # show cursor
            sys.stdout.write("\033[0m")
            sys.stdout.flush()
            self.console.print()
            self.console.print("[dim]Playback ended.[/]")

    # ---- HUD overlay ----

    def _show_hud(
        self, fps: float, frame: int, total: int,
        speed: float, paused: bool, audio: AudioPlayer,
    ) -> None:
        """Write a compact status bar at the bottom of the terminal."""
        status = "\u23f8 PAUSED" if paused else "\u25b6 PLAYING"
        pct = (frame / total * 100) if total > 0 else 0
        bar_w = 20
        filled = int(bar_w * pct / 100)
        bar = "\u2501" * filled + "\u254c" * (bar_w - filled)

        if audio.available:
            audio_icon = "\U0001f507" if audio.muted else "\U0001f50a"
        else:
            audio_icon = "\U0001f507 (no ffplay)"

        info = (
            f"\033[0m\033[2m"
            f"  {status}  \u2502  "
            f"Frame {frame}/{total}  \u2502  "
            f"[{bar}] {pct:5.1f}%  \u2502  "
            f"Speed \u00d7{speed:.2f}  \u2502  "
            f"{audio_icon}  \u2502  "
            f"FPS {fps:.0f}  \u2502  "
            f"[Q]uit [Space]Pause [M]ute [+/-]Speed [1-9]Charset"
            f"\033[0m"
        )
        sys.stdout.write(f"\n{info}")
        sys.stdout.flush()
