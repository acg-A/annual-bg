import bpy, os

OUT = r"C:\Users\21087\Documents\deepseek-harness\default-workspace\annual-bg"
FR = os.path.join(OUT, "frames")
os.makedirs(FR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "annual_bg_A.blend"))
scn = bpy.context.scene

scn.render.resolution_x = 1920
scn.render.resolution_y = 1080
scn.render.resolution_percentage = 100
scn.render.fps = 24
scn.frame_start = 1
scn.frame_end = 192
scn.view_settings.view_transform = 'Standard'
scn.view_settings.look = 'None'
scn.view_settings.exposure = -0.6
try:
    scn.eevee.taa_render_samples = 64
except Exception:
    pass

scn.render.image_settings.file_format = 'PNG'
scn.render.image_settings.color_mode = 'RGB'
scn.render.image_settings.compression = 15
scn.render.filepath = os.path.join(FR, "f_")

bpy.ops.render.render(animation=True)
print("FRAMES_DONE " + FR)
