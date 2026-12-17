"""Geometric teaching example in millimetres."""
import argparse
import math
from pathlib import Path


def draw(width, height, edge, diameter):
    if not all(math.isfinite(v) and 0 < v <= 10000 for v in (width, height, edge, diameter)):
        raise ValueError("练习尺寸范围为 (0, 10000] mm")
    if min(2 * edge, height, width - 2 * edge) <= diameter:
        raise ValueError("孔超出板面，或存在相交、相切")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}mm" height="{height}mm" viewBox="0 0 {width} {height}">
<title>双孔板 · {width} × {height} mm · 孔距 {width-2*edge} mm</title>
<rect width="100%" height="100%" fill="#e0f2fe" stroke="#164e63" stroke-width="0.5"/>
<g fill="white" stroke="#164e63" stroke-width="0.25">
<circle cx="{edge}" cy="{height/2}" r="{diameter/2}"/>
<circle cx="{width-edge}" cy="{height/2}" r="{diameter/2}"/>
</g>
<path d="M0 {height/2}H{width} M{width/2} 0V{height}" stroke="#0284c7" stroke-dasharray="2 1" stroke-width=".12"/>
</svg>"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    for key, default in zip(("width", "height", "edge", "diameter"), (80, 40, 12, 8), strict=True):
        parser.add_argument("--" + key, type=float, default=default)
    args = parser.parse_args()
    try:
        svg = draw(args.width, args.height, args.edge, args.diameter)
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(svg)
        print(args.output, "孔距", args.width - 2 * args.edge, "mm")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
