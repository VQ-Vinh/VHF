"""Build a simplified 3D body of the HRO TYPE-C-31-M-12 USB-C receptacle (J2).

KiCad 10's library has the footprint but not the model, so this is drawn from the outline in
the HRO drawing: shell 8.94 mm wide x 7.30 mm deep x 3.26 mm high, plug opening 8.34 x 2.56 mm
with a 6.7 x 0.6 mm tongue, four shell legs into the SH holes.

    "%LOCALAPPDATA%\\Programs\\FreeCAD 1.1\\bin\\freecadcmd.exe" tools/make_usbc_step.py

Coordinates follow KiCad's 3D convention: origin at the footprint origin, z up from the
board surface, y up. The footprint opening faces +y on the board, so it faces -y here.
"""

import os

import FreeCAD as App
import Import
import Part

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "3d", "USB-C-HRO-TYPE-C-31-M-12.step")

W, D, H = 8.94, 7.30, 3.26
OPEN_W, OPEN_H, OPEN_DEPTH = 8.34, 2.56, 6.2
TONGUE_W, TONGUE_T = 6.7, 0.6
LEGS = [(-4.32, 3.13), (4.32, 3.13), (-4.32, -1.05), (4.32, -1.05)]  # footprint SH (x, -y)

doc = App.newDocument("usbc")
shell = Part.makeBox(W, D, H, App.Vector(-W / 2, -D / 2, 0))
shell = shell.makeFillet(1.0, [e for e in shell.Edges if abs(e.BoundBox.YLength - D) < 1e-6])
mouth = Part.makeBox(OPEN_W, OPEN_DEPTH, OPEN_H, App.Vector(-OPEN_W / 2, -D / 2 - 0.01, (H - OPEN_H) / 2))
mouth = mouth.makeFillet(1.0, [e for e in mouth.Edges if abs(e.BoundBox.YLength - OPEN_DEPTH) < 1e-6])
shell = shell.cut(mouth)
tongue = Part.makeBox(TONGUE_W, OPEN_DEPTH - 0.8, TONGUE_T, App.Vector(-TONGUE_W / 2, -D / 2 + 0.8, (H - TONGUE_T) / 2))
legs = [Part.makeBox(0.3, 0.6, 1.6, App.Vector(x - 0.15, y - 0.3, -1.6)) for x, y in LEGS]
shell = shell.fuse(tongue).fuse(Part.makeCompound(legs)).removeSplitter()

obj = doc.addObject("Part::Feature", "USB_C_Receptacle_Shell")
obj.Shape = shell
os.makedirs(os.path.dirname(OUT), exist_ok=True)
Import.export([obj], OUT)
bb = shell.BoundBox
assert abs(bb.XLength - W) < 0.01 and abs(bb.YLength - D) < 0.01 and abs(bb.ZMax - H) < 0.01, bb
print("wrote", os.path.normpath(OUT), "bbox", round(bb.XLength, 2), round(bb.YLength, 2), round(bb.ZMax, 2))
