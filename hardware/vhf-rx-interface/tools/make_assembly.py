"""Stack the interface board on a Raspberry Pi 4 with four M2.5 x 11 mm standoffs.

    "%LOCALAPPDATA%\\Programs\\FreeCAD 1.1\\bin\\freecadcmd.exe" tools/make_assembly.py

Inputs: output/vhf-rx-interface.step (KiCad export) and the Pi 4 model from GrabCAD,
3d/vendor/RPi4-ModelB-HasanainShuja.step (https://grabcad.com/library/raspberry-pi-4-model-b-1,
not redistributable, so 3d/vendor/ is gitignored). Outputs, also gitignored because they
contain the Pi model: output/vhf-rx-interface-pi4-assembly.step and a PNG preview.

Frames: KiCad's STEP uses x = PCB x, y = -PCB y, z = 0 at the board's underside. The Pi model
is y-up with its PCB top at y = 0.8 and holes at x = -39 / 19, z = +-24.5.
"""

import math
import os

import FreeCAD as App
import Import
import Mesh  # noqa: F401 - loads tessellation support
import Part

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BOARD = os.path.join(ROOT, "output", "vhf-rx-interface.step")
PI = os.path.join(ROOT, "3d", "vendor", "RPi4-ModelB-HasanainShuja.step")
OUT_STEP = os.path.join(ROOT, "output", "vhf-rx-interface-pi4-assembly.step")
OUT_PNG = os.path.join(ROOT, "output", "vhf-rx-interface-pi4-assembly.png")

STANDOFF = 11.0
HOLES = [(103.5, -103.5), (161.5, -103.5), (103.5, -152.5), (161.5, -152.5)]
J4_PIN1 = (108.37, -104.77)  # inner row, as placed on the board (PCB y 104.77)
PI_PCB_TOP = 0.8

doc = App.newDocument("assembly")
Import.insert(BOARD, doc.Name)
board_roots = [o for o in doc.RootObjects]
Import.insert(PI, doc.Name)
pi_root = next(o for o in doc.RootObjects if o not in board_roots and o.Label.startswith("Raspberry"))
# Pi x -> X, Pi y (up) -> Z, Pi z -> -Y; header edge (z < 0) under J4 at the top edge
pi_root.Placement = App.Placement(App.Vector(142.5, -128.0, -STANDOFF - PI_PCB_TOP),
                                  App.Rotation(App.Vector(1, 0, 0), 90))
doc.recompute()

standoffs = []
for x, y in HOLES:
    hexagon = Part.makePolygon([App.Vector(x + 2.887 * math.cos(a), y + 2.887 * math.sin(a), -STANDOFF)
                                for a in [i * math.pi / 3 for i in range(7)]])  # 5 mm across flats
    body = Part.Face(hexagon).extrude(App.Vector(0, 0, STANDOFF))
    standoffs.append(body.cut(Part.makeCylinder(1.25, STANDOFF, App.Vector(x, y, -STANDOFF))))
so = doc.addObject("Part::Feature", "Standoffs_M2_5x11")
so.Shape = Part.makeCompound(standoffs)


def placed(o):
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement()
    return s


# ---- Checks: Pi holes under the board holes, Pi header pin 1 under J4 pin 1
pi_pcb = next(o for o in doc.Objects if o.TypeId == "Part::Feature" and o.Label.startswith("PCB, RPi4"))
holes = {(round(f.Surface.Center.x, 1), round(f.Surface.Center.y, 1))
         for f in placed(pi_pcb).Faces if f.Surface.__class__.__name__ == "Cylinder" and abs(f.Surface.Radius - 1.35) < 0.01}
assert holes == {(round(x, 1), round(y, 1)) for x, y in HOLES}, holes
top = placed(pi_pcb).BoundBox.ZMax
assert abs(top + STANDOFF) < 0.01, top
pins = [placed(o).BoundBox for o in doc.Objects
        if o.TypeId == "Part::Feature" and "IO, 2X20" in o.Label and placed(o).BoundBox.XLength < 1]
pin1 = min(pins, key=lambda b: (round(b.Center.x, 1), b.Center.y))  # leftmost, inner row (more negative Y)
assert abs(pin1.Center.x - J4_PIN1[0]) < 0.05 and abs(pin1.Center.y - J4_PIN1[1]) < 0.05, pin1.Center
print("checks ok: holes aligned, header pin 1 at", round(pin1.Center.x, 2), round(pin1.Center.y, 2),
      "header top", round(max(b.ZMax for b in pins), 2), "board underside 0")

# ---- Report (not an assert): does a USB-C cable plug in J2 clear the Pi's connectors?
# Plug overmold modelled as a 12.4 x 6.5 mm block, 25 mm long, on the receptacle axis out of the board edge.
usbc = max((placed(o) for o in doc.Objects if o.TypeId == "Part::Feature" and o.Shape.Solids
            and o.Label.startswith("USB_C_Receptacle")), key=lambda s: s.Volume)
jb = usbc.BoundBox
axis_z = (1.6 + jb.ZMax) / 2  # receptacle sits on the board top (z = 1.6)
if abs(jb.YMin + 156.5) > 1.5:  # mouth must be on the bottom edge
    raise SystemExit(f"J2 mouth is not on the bottom edge: {jb}")
plug = Part.makeBox(12.4, 25, 6.5, App.Vector(jb.Center.x - 6.2, jb.YMin - 25, axis_z - 3.25))
hits = sorted({o.Label.split(",")[0] for o in doc.Objects
               if o.TypeId == "Part::Feature" and "RPi4" in o.Label and o.Shape.Solids
               and placed(o).BoundBox.intersect(plug.BoundBox) and placed(o).common(plug).Volume > 0.01})
print("J2 USB-C plug check: mouth at x", round(jb.Center.x, 2), "y", round(jb.YMin, 2), "axis z", round(axis_z, 2),
      "collides with:", hits or "nothing")

Import.export([o for o in doc.RootObjects], OUT_STEP)
print("wrote", OUT_STEP)

# ---- Preview render (no GUI in freecadcmd): tessellate and rasterise with a z-buffer
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

W, H = 1800, 1200
# Camera: fwd points from the scene toward the viewer (front-right, from above)
fwd = np.array([0.45, -0.75, 0.6])
fwd /= np.linalg.norm(fwd)
right = np.cross([0.0, 0.0, 1.0], fwd)
right /= np.linalg.norm(right)
up = np.cross(fwd, right)
light = np.array([0.3, -0.4, 0.85])
light /= np.linalg.norm(light)

meshes = []
for o in doc.Objects:
    if o.TypeId != "Part::Feature" or not o.Shape.Solids:
        continue
    s = o.Shape if o is so else placed(o)
    b = s.BoundBox
    base = (np.array([0.2, 0.55, 0.3]) if b.ZLength < 0.1 else  # copper pour
            np.array([0.1, 0.42, 0.2]) if b.ZLength < 1.7 and b.XLength > 50 else
            np.array([0.85, 0.65, 0.2]) if o is so else np.array([0.75, 0.75, 0.78]))
    verts, faces = s.tessellate(0.2)
    if faces:
        meshes.append((np.array([[p.x, p.y, p.z] for p in verts]), np.array(faces), base))

allv = np.vstack([m[0] for m in meshes])
proj = lambda v: np.stack([v @ right, v @ up, v @ fwd], axis=1)  # noqa: E731
pa = proj(allv)
scale = 0.9 * min(W / np.ptp(pa[:, 0]), H / np.ptp(pa[:, 1]))
off = np.array([W / 2, H / 2]) - scale * (pa[:, :2].min(0) + pa[:, :2].max(0)) / 2
zbuf = np.full((H, W), -np.inf)
img = np.ones((H, W, 3))
ntri = 0
for v, faces, base in meshes:
    p = proj(v)
    xy = p[:, :2] * scale + off
    xy[:, 1] = H - xy[:, 1]
    for f in faces:
        a, b, c = xy[f]
        za, zb, zc = p[f, 2]
        n = np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])
        ln = np.linalg.norm(n)
        if not ln:
            continue
        col = np.clip(base * (0.35 + 0.65 * abs(n @ light) / ln), 0, 1)
        x0, x1 = int(max(min(a[0], b[0], c[0]), 0)), int(min(max(a[0], b[0], c[0]) + 1, W))
        y0, y1 = int(max(min(a[1], b[1], c[1]), 0)), int(min(max(a[1], b[1], c[1]) + 1, H))
        if x0 >= x1 or y0 >= y1:
            continue
        det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(det) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        w0 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / det
        w1 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / det
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        z = w0 * za + w1 * zb + w2 * zc
        zb_view = zbuf[y0:y1, x0:x1]
        hit = inside & (z > zb_view)
        zb_view[hit] = z[hit]
        img[y0:y1, x0:x1][hit] = col
        ntri += 1

plt.imsave(OUT_PNG, img)
print("wrote", OUT_PNG, ntri, "triangles")
