# ASCII Art Converter

A feature-rich terminal application that transforms images and videos into stunning ASCII art. Supports 16 character sets from multiple alphabets, true-color rendering, Braille ultra-HD mode, and Sobel edge detection.

---

## Features

| Feature | Description |
|---|---|
| **16 Character Sets** | Classic ASCII, Unicode blocks, Braille dots, geometric shapes, Cyrillic, Greek, Katakana, math symbols, stars, and more |
| **True Color** | 24-bit RGB foreground coloring for photo-realistic ASCII art |
| **ANSI 256 Color** | Broad terminal compatibility with 256-color palette |
| **Braille Ultra HD** | 2×4 dot-matrix rendering — 8× the resolution of standard character mapping |
| **Edge Detection** | Sobel filter produces a pencil-sketch / outline effect |
| **Video + Audio** | Real-time ASCII video with synchronized audio playback (via FFmpeg) |
| **Dynamic Resize** | Terminal resize detection — video output adapts live |
| **Export** | Save as `.txt`, `.html` (colored with dynamic font-size), or `.png` (rendered image) |
| **Smart File Picker** | Native OS dialog (tkinter) with Rich terminal file browser fallback |
| **Interactive UI** | Rich-powered menus, panels, and animated banner |

---

## Requirements

- **Python** 3.10+
- **Windows Terminal**, **iTerm2**, **Kitty**, or any terminal with Unicode and true-color support

## Installation

```bash
# Clone or download the project
cd ascii

# Install dependencies
pip install -r requirements.txt
```

### Dependencies

| Package | Purpose | Required? |
|---|---|---|
| [Pillow](https://python-pillow.org/) | Image loading and processing | ✅ Yes |
| [opencv-python](https://opencv.org/) | Video frame extraction | ✅ Yes |
| [Rich](https://rich.readthedocs.io/) | Terminal UI components | ✅ Yes |
| [NumPy](https://numpy.org/) | Array operations and edge detection | ✅ Yes |
| [FFmpeg](https://ffmpeg.org/) | Audio playback during video (ffplay) | ⬜ Optional |

### Audio Playback (optional)

To hear audio during video playback, install **FFmpeg** (which includes `ffplay`):

- **Windows**: Download from [ffmpeg.org](https://ffmpeg.org/download.html) and add to PATH, or `winget install FFmpeg`
- **macOS**: `brew install ffmpeg`
- **Linux**: `sudo apt install ffmpeg` or equivalent

If FFmpeg is not installed, video playback works normally but without sound.

### Linux Note

> The interactive file picker uses `tkinter` for a native OS dialog. On many Linux distributions, `tkinter` is not installed by default. If it's missing, the app falls back to a fully-featured Rich terminal file browser — no functionality is lost. To install tkinter:
> ```bash
> # Debian/Ubuntu
> sudo apt install python3-tk
> # Fedora
> sudo dnf install python3-tkinter
> # Arch
> sudo pacman -S tk
> ```

---

## Usage

### Interactive Mode

Launch the full interactive UI with menus, settings, and previews:

```bash
python main.py
```

You'll be greeted with an animated banner and a main menu where you can:
1. Convert images with a file picker
2. Play videos as live ASCII art
3. Preview all 16 character sets
4. Adjust settings (width, charset, color mode, etc.)

### CLI Mode

Convert directly from the command line:

```bash
# Basic image conversion
python main.py --file photo.jpg

# Custom width and charset
python main.py --file photo.jpg --width 120 --charset blocks

# Braille ultra-HD with true color
python main.py --file photo.jpg --braille --color truecolor

# Edge detection (sketch effect)
python main.py --file photo.jpg --edge --charset dense

# Play a video (with audio if FFmpeg is installed)
python main.py --file video.mp4 --width 80 --color truecolor

# Play video without audio
python main.py --file video.mp4 --no-audio

# Save output to file
python main.py --file photo.jpg --output result.html
```

### CLI Arguments

| Argument | Short | Default | Description |
|---|---|---|---|
| `--file` | `-f` | — | Path to image or video file |
| `--width` | `-w` | `100` | Output width in terminal columns |
| `--charset` | `-c` | `classic` | Character set key (see list below) |
| `--color` | — | `truecolor` | Color mode: `none`, `256`, `truecolor` |
| `--invert` | — | off | Invert brightness mapping |
| `--edge` | — | off | Apply Sobel edge detection |
| `--braille` | — | off | Braille dot-matrix rendering |
| `--output` | `-o` | — | Save to file (`.txt`, `.html`, `.png`) — images only |
| `--no-audio` | — | off | Disable audio during video playback |

---

## Character Sets

| Key | Name | Preview | Levels |
|---|---|---|---|
| `classic` | Classic ASCII | ` .,:;i1tfLCG08@` | 15 |
| `minimal` | Minimal | ` .:░▒▓█` | 7 |
| `dot_density` | Dot Density | ` ·∘∙•◦●◉◎⬤` | 10 |
| `blocks` | Block Elements | ` ░▒▓█` | 5 |
| `braille_simple` | Braille Gradient | ` ⠁⠃⠇⡇⣇⣧⣷⣿` | 9 |
| `geometric` | Geometric | ` ·◇◆◈□■△▲▽▼●` | 12 |
| `latin_extended` | Latin Extended | ` ·¸¡ıłŋœðþÞŒŊ` | 13 |
| `cyrillic` | Cyrillic Mix | ` ·гтпбвдкзжфщш` | 13 |
| `greek` | Greek Mix | ` ·ιτεοαηθφψωΩ` | 12 |
| `katakana` | Japanese Vibes | ` ｡ｺﾉﾅﾒﾈﾑﾐﾎﾞ` | 11 |
| `math_symbols` | Math Symbols | ` ∅∴∵∂∆∇∈∋∑∏∐` | 12 |
| `stars` | Stars & Sparks | ` ∙✧✦☆★✶✷✸✹✺✻` | 12 |
| `arrows` | Arrows & Pointers | ` ·›»▸▹►▻▶➤➜➡` | 12 |
| `currency` | Currency | ` ·¢€£¥₹₽₿₩₪₫` | 12 |
| `box_drawing` | Box Drawing | ` ·╌─┄╍━┅┉╋╬╪` | 12 |
| `dense` | Dense Extended | 70 chars | 70 |

---

## Edge Detection

Edge detection uses a **Sobel filter** to find boundaries between regions of different brightness in an image. Instead of rendering the full tonal range, it highlights contours and outlines — producing an effect similar to a pencil sketch or technical drawing.

This works especially well with:
- Portraits (outlines of facial features)
- Architecture (building edges and lines)
- Objects with clear silhouettes

Combine with the `dense` charset for the most detailed edge rendering.

---

## Braille Ultra HD

Standard ASCII art maps **1 pixel → 1 character**. Braille mode maps a **2×4 pixel block → 1 Unicode Braille character**, encoding 8 brightness samples per character cell. This yields approximately **8× the effective resolution**.

Each Braille character (U+2800–U+28FF) contains up to 8 dots in a 2-column × 4-row grid:

```
⠁ ⠂ ⠄ ⡀    ⠈ ⠐ ⠠ ⢀    ⣿ = all 8 dots
```

Best results with `--color truecolor` on a dark terminal background.

---

## Video Controls

During video playback, use these keyboard controls:

| Key | Action |
|---|---|
| `Space` | Pause / Resume (audio syncs automatically) |
| `Q` | Quit playback |
| `M` | Mute / Unmute audio |
| `+` / `=` | Increase speed (up to 4×) |
| `-` | Decrease speed (down to 0.25×) |
| `1`–`9` | Switch character set live |

A status bar at the bottom shows the current frame, progress, speed, FPS, and audio status (🔊/🔇).

The terminal can be resized during playback — the video output automatically adapts to the new window size.

---

## Export Formats

| Format | Description |
|---|---|
| `.txt` | Plain-text ASCII art (no color codes) |
| `.html` | Colored HTML with inline CSS — viewable in any browser |
| `.png` | Rendered image using a monospace font |

---

## Project Structure

```
ascii/
├── main.py            # Entry point (CLI + interactive)
├── converter.py       # Core image-to-ASCII engine
├── video_player.py    # Video playback engine
├── charsets.py        # Character set definitions
├── color.py           # ANSI color escape-code engine
├── ui.py              # Rich-based terminal UI
├── banner.py          # Startup banner and animation
├── requirements.txt   # Python dependencies
└── README.md          # This file
```

---

## License

MIT
