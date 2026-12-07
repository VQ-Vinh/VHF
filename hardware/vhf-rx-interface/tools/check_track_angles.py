"""Check routing angles in a .kicad_pcb: every segment on a multiple of 45 degrees and no
bend of 90 degrees or sharper where two segments meet away from a pad.

Usage: python tools/check_track_angles.py [board.kicad_pcb]   (exit 1 on violations)
"""

import math
import re
import sys
from collections import defaultdict
from pathlib import Path

NUM = r"(-?[\d.]+)"
TOL_DEG = 0.5
TOL_MM = 0.01


def _key(x, y):
    return (round(x / TOL_MM), round(y / TOL_MM))


def parse(text):
    segs = [
        (m.group(5), m.group(6), float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)))
        for m in re.finditer(
            rf'\(segment\s+\(start {NUM} {NUM}\)\s+\(end {NUM} {NUM}\).*?\(layer "([^"]+)"\)\s+\(net "([^"]*)"\)',
            text,
            re.S,
        )
    ]
    pads = set()
    for fp in re.split(r"\n\t\(footprint ", text)[1:]:
        at = re.search(rf"\(at {NUM} {NUM}(?: {NUM})?\)", fp)
        fx, fy, rot = float(at.group(1)), float(at.group(2)), math.radians(float(at.group(3) or 0))
        for m in re.finditer(rf"\(pad \"[^\"]*\" \w+ \w+\s+\(at {NUM} {NUM}", fp):
            x, y = float(m.group(1)), float(m.group(2))
            # KiCad rotates counter-clockwise on a y-down board
            pads.add(_key(fx + x * math.cos(rot) + y * math.sin(rot), fy - x * math.sin(rot) + y * math.cos(rot)))
    return segs, pads


def check(text):
    segs, pads = parse(text)
    errors = []
    ends = defaultdict(list)
    for layer, net, x1, y1, x2, y2 in segs:
        ang = math.degrees(math.atan2(y2 - y1, x2 - x1)) % 45
        if min(ang, 45 - ang) > TOL_DEG:
            errors.append(f"{net} {layer} ({x1},{y1})->({x2},{y2}) not on a 45-degree grid")
        ends[(layer, net, _key(x1, y1))].append((x2 - x1, y2 - y1))
        ends[(layer, net, _key(x2, y2))].append((x1 - x2, y1 - y2))
    for (layer, net, pt), vecs in ends.items():
        if pt in pads or len(vecs) < 2:
            continue
        for i in range(len(vecs)):
            for j in range(i + 1, len(vecs)):
                (ax, ay), (bx, by) = vecs[i], vecs[j]
                cos = (ax * bx + ay * by) / (math.hypot(ax, ay) * math.hypot(bx, by))
                if math.degrees(math.acos(max(-1, min(1, cos)))) <= 90 + TOL_DEG:
                    errors.append(f"{net} {layer} bend of 90 degrees or less at ({pt[0] * TOL_MM:g},{pt[1] * TOL_MM:g})")
    return len(segs), errors


def _segment(x1, y1, x2, y2):
    return f'\t(segment\n\t\t(start {x1} {y1})\n\t\t(end {x2} {y2})\n\t\t(width 0.4)\n\t\t(layer "F.Cu")\n\t\t(net "N")\n\t)'


def _self_test():
    pad = '\n\t(footprint "R"\n\t\t(at 10 10 90)\n\t\t(pad "1" smd roundrect\n\t\t\t(at 1 0)\n'
    ok = pad + "\n".join([_segment(10, 9, 10, 5), _segment(10, 9, 13, 9), _segment(10, 5, 12, 3)])
    assert check(ok) == (3, []), check(ok)  # 90 degrees only at the pad (10, 9), 135 elsewhere
    bad = "\n".join([_segment(0, 0, 5, 0), _segment(5, 0, 5, 5), _segment(0, 10, 3, 11)])
    n, errs = check(bad)
    assert n == 3 and len(errs) == 2 and "45-degree" in errs[0] and "bend" in errs[1], errs


if __name__ == "__main__":
    _self_test()
    board = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parents[1] / "vhf-rx-interface.kicad_pcb")
    count, errors = check(board.read_text(encoding="utf-8"))
    print(f"{board.name}: {count} segments, {len(errors)} violations")
    for e in errors:
        print("  " + e)
    sys.exit(1 if errors else 0)
