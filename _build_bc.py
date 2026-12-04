import bpy, bmesh, math, os, json

OUT = r"C:\Users\21087\Documents\deepseek-harness\default-workspace\annual-bg"
os.makedirs(OUT, exist_ok=True)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = 'BLENDER_EEVEE'
    scn.render.resolution_x = 960
    scn.render.resolution_y = 540
    scn.render.resolution_percentage = 100
    scn.render.fps = 24
    scn.frame_start = 1
    scn.frame_end = 192
    scn.render.image_settings.file_format = 'PNG'
    scn.view_settings.view_transform = 'Standard'
    scn.view_settings.look = 'None'
    scn.view_settings.exposure = -0.6
    try:
        scn.eevee.taa_render_samples = 48
    except Exception:
        pass
    return scn

def new_world(scn):
    w = bpy.data.worlds.new("W")
    scn.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return nt

def simple_bg(nt, lo, hi):
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-800, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-620, 0)
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.location = (-440, 0)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (-160, 0)
    wo = nt.nodes.new("ShaderNodeOutputWorld"); wo.location = (60, 0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], wo.inputs["Surface"])
    cb = rp.color_ramp
    cb.elements[0].position = 0.0
    cb.elements[0].color = (*lo, 1.0)
    cb.elements[1].position = 1.0
    cb.elements[1].color = (*hi, 1.0)
    return bg

def add_camera(scn, lens=45, z=11.0):
    cd = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cd)
    scn.collection.objects.link(cam)
    scn.camera = cam
    cd.lens = lens
    cam.location = (0.0, 0.0, z)
    cam.rotation_euler = (0, 0, 0)
    return cam

def add_glare(scn, thr=0.7, size=0.55, strength=0.8):
    try:
        cg = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
        cg.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
        scn.compositing_node_group = cg
        rl = cg.nodes.new("CompositorNodeRLayers"); rl.location = (-500, 0)
        gl = cg.nodes.new("CompositorNodeGlare"); gl.location = (-200, 0)
        op = cg.nodes.new("NodeGroupOutput"); op.location = (150, 0)
        cg.links.new(rl.outputs["Image"], gl.inputs["Image"])
        cg.links.new(gl.outputs["Image"], op.inputs[0])
        for v in ("Fog Glow", "FOG_GLOW", "Bloom"):
            try:
                gl.inputs["Type"].default_value = v
                break
            except Exception:
                continue
        for k, v in (("Threshold", thr), ("Size", size), ("Strength", strength), ("Smoothness", 0.35)):
            if k in gl.inputs:
                try:
                    gl.inputs[k].default_value = v
                except Exception:
                    pass
    except Exception:
        pass

# =====================================================================
#  B 版：深蓝菱格 + 金色光环
# =====================================================================
scn = reset()
nt = new_world(scn)
simple_bg(nt, (0.0018, 0.0022, 0.0045), (0.0075, 0.0090, 0.0180))

# --- 菱形网格（平面 + 45° 棋盘） ---
me = bpy.data.meshes.new("Lattice")
b = bmesh.new()
bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=42.0)
b.to_mesh(me); b.free()
lat = bpy.data.objects.new("Lattice", me)
scn.collection.objects.link(lat)
lat.location = (0.0, 0.0, -16.0)

m = bpy.data.materials.new("LatticeMat")
m.use_nodes = True
mn = m.node_tree
for n in list(mn.nodes):
    mn.nodes.remove(n)
outn = mn.nodes.new("ShaderNodeOutputMaterial"); outn.location = (600, 0)
em = mn.nodes.new("ShaderNodeEmission"); em.location = (380, 80)
tr = mn.nodes.new("ShaderNodeBsdfTransparent"); tr.location = (380, -120)
mixs = mn.nodes.new("ShaderNodeMixShader"); mixs.location = (490, 0)
tcx = mn.nodes.new("ShaderNodeTexCoord"); tcx.location = (-700, 0)
mpn = mn.nodes.new("ShaderNodeMapping"); mpn.location = (-520, 120)
mpn.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
chk = mn.nodes.new("ShaderNodeTexChecker"); chk.location = (-320, 120)
chk.inputs["Scale"].default_value = 9.0
chk.inputs["Color1"].default_value = (1, 1, 1, 1)
chk.inputs["Color2"].default_value = (0, 0, 0, 1)
cr1 = mn.nodes.new("ShaderNodeValToRGB"); cr1.location = (-120, 200)
cr1.color_ramp.elements[0].position = 0.46
cr1.color_ramp.elements[0].color = (0, 0, 0, 1)
cr1.color_ramp.elements[1].position = 0.54
cr1.color_ramp.elements[1].color = (1, 1, 1, 1)

vlen = mn.nodes.new("ShaderNodeVectorMath"); vlen.location = (-320, -180)
vlen.operation = 'LENGTH'
mr = mn.nodes.new("ShaderNodeMapRange"); mr.location = (-120, -180)
mr.inputs["From Min"].default_value = 0.12
mr.inputs["From Max"].default_value = 0.48
mr.inputs["To Min"].default_value = 1.0
mr.inputs["To Max"].default_value = 0.0
mrmul = mn.nodes.new("ShaderNodeMath"); mrmul.location = (120, 0)
mrmul.operation = 'MULTIPLY'

mn.links.new(tcx.outputs["Object"], mpn.inputs["Vector"])
mn.links.new(mpn.outputs["Vector"], chk.inputs["Vector"])
mn.links.new(chk.outputs["Color"], cr1.inputs["Fac"])
mn.links.new(tcx.outputs["Object"], vlen.inputs[0])
mn.links.new(vlen.outputs["Value"], mr.inputs["Value"])
mn.links.new(cr1.outputs["Color"], mrmul.inputs[0])
mn.links.new(mr.outputs["Result"], mrmul.inputs[1])
mn.links.new(mrmul.outputs["Value"], mixs.inputs[0])
em.inputs["Color"].default_value = (0.045, 0.085, 0.150, 1.0)
em.inputs["Strength"].default_value = 1.6
mn.links.new(tr.outputs["BSDF"], mixs.inputs[1])
mn.links.new(em.outputs["Emission"], mixs.inputs[2])
mn.links.new(mixs.outputs["Shader"], outn.inputs["Surface"])
try:
    m.surface_render_method = 'BLENDED'
except Exception:
    pass
lat.data.materials.append(m)

# --- 金色光环 ---
def gold_ring(name, radius, thick, tilt_deg, z, strength):
    me = bpy.data.meshes.new(name)
    b = bmesh.new()
    bmesh.ops.create_circle(b, cap_ends=False, segments=96, radius=radius)
    b.to_mesh(me); b.free()
    ob = bpy.data.objects.new(name, me)
    scn.collection.objects.link(ob)
    ob.location = (0.0, 0.0, z)
    ob.rotation_euler = (math.radians(tilt_deg), 0.0, 0.0)
    mm = bpy.data.materials.new(name + "M")
    mm.use_nodes = True
    mn2 = mm.node_tree
    for n in list(mn2.nodes):
        mn2.nodes.remove(n)
    o2 = mn2.nodes.new("ShaderNodeOutputMaterial"); o2.location = (200, 0)
    e2 = mn2.nodes.new("ShaderNodeEmission"); e2.location = (0, 0)
    e2.inputs["Color"].default_value = (0.95, 0.68, 0.28, 1.0)
    e2.inputs["Strength"].default_value = strength
    mn2.links.new(e2.outputs["Emission"], o2.inputs["Surface"])
    ob.data.materials.append(mm)
    # 用面（细环）+ 实体化做厚度
    sk = ob.modifiers.new("Skin", 'SOLIDIFY')
    sk.thickness = thick
    return ob

r1 = gold_ring("RingA", 3.4, 0.045, 14.0, -6.0, 3.2)
r2 = gold_ring("RingB", 5.2, 0.038, 22.0, -9.0, 2.4)
r3 = gold_ring("RingC", 7.6, 0.032, 30.0, -12.0, 1.8)

# 呼吸：8 秒一次，起始=结束
for ob, amp, ph in ((r1, 0.045, 0.0), (r2, 0.035, math.pi * 0.6), (r3, 0.028, math.pi * 1.2)):
    base = ob.scale.x
    for f in (1, 49, 97, 145, 193):
        t = (f - 1) / 192.0 * math.tau + ph
        s = base * (1.0 + amp * math.sin(t))
        ob.scale = (s, s, s)
        ob.keyframe_insert("scale", frame=f)

add_camera(scn, lens=45, z=11.0)
add_glare(scn, thr=0.6, size=0.6, strength=1.0)

scn.frame_set(96)
scn.render.filepath = os.path.join(OUT, "B_ring.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "annual_bg_B.blend"))

# =====================================================================
#  C 版：粉蓝紫柔光
# =====================================================================
scn = reset()
nt = new_world(scn)
tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1000, 0)
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.location = (-800, 0)
nz.noise_dimensions = '4D'
nz.inputs["Scale"].default_value = 0.85
nz.inputs["Detail"].default_value = 2.0
nz.inputs["Roughness"].default_value = 0.45
rp = nt.nodes.new("ShaderNodeValToRGB"); rp.location = (-560, 0)
bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (-260, 0)
wo = nt.nodes.new("ShaderNodeOutputWorld"); wo.location = (0, 0)

nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.location = (-800, -300)
nz2.noise_dimensions = '4D'
nz2.inputs["Scale"].default_value = 1.6
nz2.inputs["Detail"].default_value = 1.5
nz2.inputs["Roughness"].default_value = 0.5
rp2 = nt.nodes.new("ShaderNodeValToRGB"); rp2.location = (-560, -300)
mix2 = nt.nodes.new("ShaderNodeMixRGB"); mix2.location = (-400, -100)
mix2.blend_type = 'ADD'
mix2.inputs["Fac"].default_value = 0.6

nt.links.new(tc.outputs["Generated"], nz.inputs["Vector"])
nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"])
nt.links.new(tc.outputs["Generated"], nz2.inputs["Vector"])
nt.links.new(nz2.outputs["Fac"], rp2.inputs["Fac"])
nt.links.new(rp.outputs["Color"], mix2.inputs[1])
nt.links.new(rp2.outputs["Color"], mix2.inputs[2])
nt.links.new(mix2.outputs["Color"], bg.inputs["Color"])
nt.links.new(bg.outputs["Background"], wo.inputs["Surface"])

c = rp.color_ramp
while len(c.elements) < 3:
    c.elements.new(0.5)
while len(c.elements) > 3:
    c.elements.remove(c.elements[-1])
c.elements[0].position = 0.30
c.elements[0].color = (0.020, 0.012, 0.045, 1.0)
c.elements[1].position = 0.55
c.elements[1].color = (0.070, 0.030, 0.115, 1.0)
c.elements[2].position = 0.78
c.elements[2].color = (0.120, 0.045, 0.090, 1.0)

c2 = rp2.color_ramp
while len(c2.elements) < 3:
    c2.elements.new(0.5)
while len(c2.elements) > 3:
    c2.elements.remove(c2.elements[-1])
c2.elements[0].position = 0.35
c2.elements[0].color = (0.005, 0.015, 0.055, 1.0)
c2.elements[1].position = 0.58
c2.elements[1].color = (0.030, 0.085, 0.150, 1.0)
c2.elements[2].position = 0.80
c2.elements[2].color = (0.080, 0.050, 0.170, 1.0)

for k in ("W",):
    nz.inputs[k].default_value = 0.0
    nz.inputs[k].keyframe_insert("default_value", frame=1)
    nz.inputs[k].default_value = 1.0
    nz.inputs[k].keyframe_insert("default_value", frame=97)
    nz.inputs[k].default_value = 0.0
    nz.inputs[k].keyframe_insert("default_value", frame=193)
    nz2.inputs[k].default_value = 0.3
    nz2.inputs[k].keyframe_insert("default_value", frame=1)
    nz2.inputs[k].default_value = 0.8
    nz2.inputs[k].keyframe_insert("default_value", frame=97)
    nz2.inputs[k].default_value = 0.3
    nz2.inputs[k].keyframe_insert("default_value", frame=193)

add_camera(scn, lens=50, z=11.0)
add_glare(scn, thr=1.2, size=0.5, strength=0.5)

scn.frame_set(96)
scn.render.filepath = os.path.join(OUT, "C_soft.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "annual_bg_C.blend"))

print("DONE")
