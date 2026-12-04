import bpy, os, json

OUT = r"C:\Users\21087\Documents\deepseek-harness\default-workspace\annual-bg"
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "annual_bg_A.blend"))
scn = bpy.context.scene

print("CURRENT_VIEW_TRANSFORM " + scn.view_settings.view_transform)

res = []
for label, xform, exposure in (("std_-1.0", 'Standard', -1.0),
                               ("std_-1.6", 'Standard', -1.6),
                               ("agx_+0.5", 'AgX', 0.5)):
    scn.view_settings.view_transform = xform
    scn.view_settings.look = 'None'
    scn.view_settings.exposure = exposure
    scn.frame_set(96)
    p = os.path.join(OUT, "vt_%s.png" % label)
    scn.render.filepath = p
    bpy.ops.render.render(write_still=True)
    res.append(os.path.basename(p))

print("DONE " + json.dumps(res, ensure_ascii=False))
