# Tulip.exe — Bloom in ASCII

![A coral tulip grows from a tiny green shoot, opens in layers and fades to black](assets/preview.gif)

A silent 25-second film drawn entirely with printable ASCII. A breeze bends
the stem, then the leaves follow. The three outer petals roll outward first.
The inner three part to reveal the golden stamens as the camera
moves through a 68° arc and rises just enough to see inside the cup.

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
The player prints one plain still when redirected.
Playback runs offline and uses the CPU.

## Match Windows Terminal to the film

Open Windows Terminal in fullscreen (Alt+Enter). From the activated environment run

```sh
python -m tulip --loop --grid film
python -m tulip --export video --grid film --output-dir out/matched
```

The first command draws the flower live. Exit with Q before running the
second command. Both use 160 × 45 characters at 30 fps. The MP4 draws each
cell at 12 × 24 pixels for 1920 × 1080 output. Use the same theme, duration
and fps on both commands. The film grid also works with PNG and GIF exports.

Allow at least 46 rows. A 156 × 46 terminal fits this cut by trimming blank
side margins. If the window is too small, the player adapts its grid to fit.
Zoom out with Ctrl+minus to regain detail. For the original 320 × 90 MP4
grid, use `--grid hd` in a terminal with at least 91 rows and ample width.
The vertical cut uses `--grid portrait` (180 × 160). Large grids can miss
frames on busy CPUs. The player follows elapsed time so the bloom stays on cue.

The adaptive player respects `NO_COLOR`. A named grid requests RGB on a
color-capable terminal, even if the process inherited `NO_COLOR`.
`--monochrome` always takes precedence. The film assumes cells twice as tall
as they are wide. For a different terminal font, set `--cell-aspect` to
pixel height divided by pixel width. That corrects the shape but changes
the grid samples. The terminal draws its own font, so character weight and
smoothing may differ from the encoded film.

## Render

| Command | Output | Default |
| --- | --- | --- |
| `python -m tulip --export video` | `out/tulip.mp4` | 1920 × 1080, 60 fps |
| `python -m tulip --export vertical` | `out/tulip-vertical.mp4` | 1080 × 1920, 60 fps |
| `python -m tulip --export gif` | `out/preview.gif` | 720 × 405, looping, 15 fps |
| `python -m tulip --export png` | `out/tulip.png` | 1920 × 1080, second 21 |

Existing files are protected. Use a fresh output directory to keep another
cut alongside the first one. For example, to render a lighter 30 fps MP4 run

```sh
python -m tulip --export video --fps 30 --output-dir out/light
```

The film samples the plant at each frame time. The terminal targets 30 fps.
Use `--duration` to stretch the full sequence. Theme and monochrome switches
also work on exports.
GIF timing is rounded to hundredths of a second. Pillow keeps the preview
frames in memory, so use MP4 for long cuts.

## Four moments

![Closed bud, outer petals unfolding, the first glimpse of stamens and full bloom](assets/stages.png)

*Details at 10, 13, 16.5 and 21 seconds.*

[The timeline](tulip/timeline.py) eases each leaf and each of six tepals
separately. [The geometry](tulip/geometry.py) bends two rings of curved
surfaces around a shared stem. [The renderer](tulip/renderer.py) projects
them onto a grid of rectangular cells. Each cell checks depth in four places.
Their brightness selects the glyph and their coverage controls how much light
reaches an edge. Blank cells stay spaces. The two HD cuts use 320 × 90 and
180 × 160 cells respectively.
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

The included images use the Windows system font Consolas Bold. Export tries
Consolas Bold, DejaVu Sans Mono Bold, Consolas and Menlo. No font, footage or audio
is bundled. NumPy handles the surfaces, Pillow draws the text and
imageio-ffmpeg provides FFmpeg.
