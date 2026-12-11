"""Track the two rod points in a video of a cast and write a track folder.

Needs the ``video`` extra.  Opens a window: set the two points on any frame
(``k``), step with ``n``/``p``, re-click lost points on another frame (``k``), ``t`` to
track and check, ``q`` to write the folder.  The result feeds
``stroke_from_tracks.py``.

    uv run --extra video python examples/track_video.py --video clip.mov \\
        --out my_cast --m-per-px 0.003
    uv run --extra video python examples/track_video.py --video clip.mov \\
        --out my_cast --length-m 0.50 --rsp-frame 152

Give the scale either as ``--m-per-px`` or as ``--length-m``: then click the two
ends of a known length on frame 0.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from flycastsim.video import run_tracker


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--video", type=Path, required=True,
                        help="video file, or a folder of still images")
    parser.add_argument("--fps", type=float, default=None,
                        help="frame rate [1/s]; required for an image folder")
    parser.add_argument("--out", type=Path, required=True,
                        help="folder to write tracks.json and tracks.csv to")
    scale = parser.add_mutually_exclusive_group(required=True)
    scale.add_argument("--m-per-px", type=float, help="metres per pixel")
    scale.add_argument("--length-m", type=float,
                       help="known length [m]; click its two ends on frame 0")
    parser.add_argument("--rsp-frame", type=int, default=None,
                        help="frame at RSP (default: the first frame)")
    parser.add_argument("--casting-direction", choices=["auto", "right", "left"],
                        default="auto",
                        help="where the cast goes in the image (auto: from the cast at RSP)")
    parser.add_argument("--name", default=None,
                        help="name stored in the track file (default: video name)")
    args = parser.parse_args(argv)

    written = run_tracker(args.video, args.out,
                          name=args.name or args.video.stem,
                          m_per_px=args.m_per_px, length_m=args.length_m,
                          rsp_frame=args.rsp_frame,
                          casting_direction=args.casting_direction,
                          fps=args.fps)
    if written is None:
        print("quit without writing")
        return 1
    print(f"wrote {written}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
