import argparse
import math
import sys

from .renderer import THEMES
from .timeline import DURATION


def main():
    parser = argparse.ArgumentParser(description="Tulip.exe — Bloom in ASCII")
    parser.add_argument("--theme", choices=THEMES, default="coral")
    parser.add_argument("--monochrome", action="store_true")
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--width", type=int, help="maximum terminal columns")
    parser.add_argument("--duration", type=float, default=DURATION)
    parser.add_argument("--fps", type=int, help="default 30, or 10 for GIF")
    parser.add_argument("--export", choices=("video", "vertical", "gif", "png"))
    args = parser.parse_args()
    if not math.isfinite(args.duration) or args.duration <= 0:
        parser.error("duration must be positive and finite")
    if args.width is not None and args.width < 1:
        parser.error("width must be positive")
    if args.fps is None:
        args.fps = 10 if args.export == "gif" else 30
    if not 1 <= args.fps <= 100:
        parser.error("fps must be between 1 and 100")
    try:
        if args.export:
            from .export import export
            print(export(args.export, args.duration, args.fps, args.theme, args.monochrome))
        else:
            from .player import play
            play(args)
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
