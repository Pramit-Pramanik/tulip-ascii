# Tulip.exe — Bloom in ASCII

![A coral tulip grows from a tiny green shoot, opens in layers and fades to black](assets/preview.gif)

A silent 25-second film drawn with a dozen ASCII characters. Watch the front
petal roll down first. The two darker folds behind it catch the light a little
later. The camera stays still.

## Play

Use Python 3.10+ and a true-color terminal. From this directory, set up an
isolated environment once. In PowerShell run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install .
```

On macOS or Linux use `python3 -m venv .venv` and `source .venv/bin/activate`,
then `python -m pip install .`. If you use uv, `uv venv` and `uv pip install .`
also work. Activate the environment before playing.

```sh
python -m tulip
python -m tulip --theme ruby --loop
python -m tulip --monochrome
python -m tulip --theme moonlight --duration 18 --width 120 --fps 24
```

**Space** pauses or resumes. **R** starts again. **Q** or **Esc** exits.
Zoom out to see more detail. The grid adapts when the window changes size.
The player honors `NO_COLOR` and prints one plain still when redirected.
Playback runs offline and uses the CPU.

## Render

| Command | Output | Default |
| --- | --- | --- |
| `python -m tulip --export video` | `out/tulip.mp4` | 1920 × 1080, 30 fps |
| `python -m tulip --export vertical` | `out/tulip-vertical.mp4` | 1080 × 1920, 30 fps |
| `python -m tulip --export gif` | `out/preview.gif` | 720 × 405, looping, 10 fps |
| `python -m tulip --export png` | `out/tulip.png` | 1920 × 1080, second 21 |

Move an existing output before rendering it again. The same theme and
monochrome switches work on exports. Use `--duration` and `--fps` for motion.
GIF timing is rounded to hundredths of a second. Pillow keeps the preview
frames in memory, so use MP4 for long cuts.

## Four moments

![Stem and folding leaves, tight bud, partial opening and settled bloom](assets/stages.png)

*Details at 6.5, 10, 14.5 and 21 seconds.*

[The timeline](tulip/timeline.py) eases each leaf and each of six tepals
separately. [The geometry](tulip/geometry.py) bends two rings of curved
surfaces around a shared stem. [The renderer](tulip/renderer.py) projects
them onto rectangular cells and keeps the nearest sample in each cell.
Light selects both a character and an RGB value. Blank cells stay spaces.
The terminal prints the grid directly. Pillow places the same glyphs on a
charcoal background and FFmpeg encodes the moving frames.

Run `python -m unittest discover -s tests -v` from the repository root.

## Credits

Original geometry and animation. Inspiration came from
[ASCII Bloom](https://labs.glitchnobody.com/components/ascii-bloom),
[Pointillist Animations](https://github.com/Carcus0013/pointillist-animations),
[ASCII Flower Bouquet](https://github.com/alishsharma17/Ascii-Flower-Bouquet-)
and [Flowers Bloom](https://www.ascii.co.uk/animated-art/flowers-bloom-animated-ascii-art.html).
The brief also linked tulip time-lapses on [YouTube](https://www.youtube.com/watch?v=EgUgD6ZGJ5o),
[Vimeo](https://vimeo.com/327178990) and [Pixabay](https://pixabay.com/videos/tulip-yellow-flower-blooming-205426/).

The included images use the Windows system font Consolas. Export looks for
DejaVu Sans Mono, Consolas or Menlo in that order. No font, footage or audio
is bundled. NumPy handles the surfaces, Pillow draws the text and
imageio-ffmpeg provides FFmpeg.
