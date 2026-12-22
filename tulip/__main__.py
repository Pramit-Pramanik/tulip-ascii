import argparse
import math
import sys

from .renderer import FORMATS, THEMES
from .timeline import DURATION


def main():
    parser = argparse.ArgumentParser(description="Tulip.exe — Bloom in ASCII")
    parser.add_argument("--theme", choices=THEMES, default="coral")
    parser.add_argument("--monochrome", action="store_true")
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--grid", choices=FORMATS,
                        help="match a fixed export grid in RGB, fitting smaller terminals")
    parser.add_argument("--cell-aspect", type=float, help="terminal cell height divided by width")
    parser.add_argument("--width", type=int, help="maximum terminal columns")
    parser.add_argument("--duration", type=float, default=DURATION)
    parser.add_argument("--fps", type=int, help="default 30 live or film, 60 for HD MP4, 15 for GIF")
    parser.add_argument("--output-dir", default="out", help="export folder (default out)")
    parser.add_argument("--export", choices=("video", "vertical", "gif", "png"))
    args = parser.parse_args()
    if not math.isfinite(args.duration) or args.duration <= 0:
        parser.error("duration must be positive and finite")
    if args.width is not None and args.width < 1:
        parser.error("width must be positive")
    if args.cell_aspect is not None and (args.export or not .5 <= args.cell_aspect <= 4):
        parser.error("--cell-aspect is for playback only and must be between 0.5 and 4")
    if args.export and args.grid:
        valid = {"vertical": {"portrait"}, "gif": {"film", "preview"}}.get(
            args.export, {"film", "hd"})
        if args.grid not in valid:
            parser.error(f"--export {args.export} supports --grid {' or '.join(sorted(valid))}")
    if args.fps is None:
        video_fps = 30 if args.grid == "film" else 60
        args.fps = {"video": video_fps, "vertical": 60, "gif": 15}.get(args.export, 30)
    if not 1 <= args.fps <= 100:
        parser.error("fps must be between 1 and 100")
    try:
        if args.export:
            from .export import export
            print(export(args.export, args.duration, args.fps, args.theme,
                         args.monochrome, args.output_dir, args.grid))
        else:
            from .player import play
            play(args)
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
