"""Build a simplified 3D body of the Bourns SM-LP-5001 (T1) from its datasheet drawing.

No vendor or GrabCAD model exists, so this is drawn from the datasheet outline: body
12.8 mm across the leads x 9.0 mm, 7.5 mm seated height, 6 gull-wing leads at 2.54 mm
pitch whose feet sit on the land pattern (pad centers at x = +-6 mm).

    "%LOCALAPPDATA%\\Programs\\FreeCAD 1.1\\bin\\freecadcmd.exe" tools/make_t1_step.py

Coordinates follow KiCad's 3D convention: origin at the footprint origin, z up from the
board surface, y up (so footprint pad 1 at y = -2.54 becomes y = +2.54 here).
"""

import os

import FreeCAD as App
import Import
import Part

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "3d", "SM-LP-5001.step")

BODY_X, BODY_Y, BODY_Z, STANDOFF = 10.2, 9.0, 7.5, 0.3
LEAD_W, LEAD_T, FOOT_END = 0.5, 0.25, 6.4  # foot reaches 12.8 / 2
PITCH = 2.54

doc = App.newDocument("t1")
body = Part.makeBox(BODY_X, BODY_Y, BODY_Z - STANDOFF, App.Vector(-BODY_X / 2, -BODY_Y / 2, STANDOFF))
body = body.makeFillet(0.4, [e for e in body.Edges if abs(e.BoundBox.ZLength - (BODY_Z - STANDOFF)) < 1e-6])
# Pin 1 dimple on the top face
body = body.cut(Part.makeCylinder(0.5, 0.2, App.Vector(-BODY_X / 2 + 1.2, PITCH, BODY_Z - 0.2)))

leads = []
for side in (-1, 1):
    for y in (-PITCH, 0, PITCH):
        y0 = y - LEAD_W / 2
        x_body = side * BODY_X / 2
        exit_z = 1.5  # lead leaves the body here, then bends down to the board
        out = Part.makeBox(0.6, LEAD_W, LEAD_T, App.Vector(x_body if side > 0 else x_body - 0.6, y0, exit_z))
        down_x = x_body + side * 0.6
        down = Part.makeBox(LEAD_T, LEAD_W, exit_z + LEAD_T,
                            App.Vector(down_x if side > 0 else down_x - LEAD_T, y0, 0))
        foot_len = FOOT_END - abs(down_x)
        foot = Part.makeBox(foot_len, LEAD_W, LEAD_T, App.Vector(down_x if side > 0 else -FOOT_END, y0, 0))
        leads.append(out.fuse(down).fuse(foot))

body_obj = doc.addObject("Part::Feature", "Body")
body_obj.Shape = body
lead_obj = doc.addObject("Part::Feature", "Leads")
lead_obj.Shape = Part.makeCompound(leads)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
Import.export([body_obj, lead_obj], OUT)
bb = body.fuse(lead_obj.Shape).BoundBox
assert abs(bb.XLength - 12.8) < 0.01 and abs(bb.YLength - 9.0) < 0.01 and abs(bb.ZMax - 7.5) < 0.01, bb
print("wrote", os.path.normpath(OUT), "bbox", round(bb.XLength, 2), round(bb.YLength, 2), round(bb.ZMax, 2))
