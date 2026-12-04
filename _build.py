import bpy, bmesh, math, random, os, json

OUT = r"C:\Users\21087\Documents\deepseek-harness\default-workspace\annual-bg"
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

# ---------- engine ----------
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try:
        scn.render.engine = eng
        break
    except Exception:
        continue
ENGINE = scn.render.engine

scn.render.resolution_x = 960
scn.render.resolution_y = 540
scn.render.resolution_percentage = 100
scn.render.fps = 24
scn.frame_start = 1
scn.frame_end = 192
scn.render.image_settings.file_format = 'PNG'
scn.render.film_transparent = False

# ---------- world：竖直渐变 ----------
world = bpy.data.worlds.new("W")
scn.world = world
world.use_nodes = True
nt = world.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
bg = nt.nodes.new("ShaderNodeBackground")
wo = nt.nodes.new("ShaderNodeOutputWorld")
tc.location = (-800, 0); sep.location = (-600, 0)
ramp.location = (-400, 0); bg.location = (-100, 0); wo.location = (100, 0)
nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
nt.links.new(bg.outputs["Background"], wo.inputs["Surface"])
cr = ramp.color_ramp
cr.elements[0].position = 0.0
cr.elements[0].color = (0.003, 0.006, 0.020, 1.0)
cr.elements[1].position = 1.0
cr.elements[1].color = (0.020, 0.050, 0.120, 1.0)
bg.inputs["Strength"].default_value = 1.0

# ---------- 星点 ----------
ico_mesh = bpy.data.meshes.new("ico")
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
bm.to_mesh(ico_mesh); bm.free()
ico = bpy.data.objects.new("IcoSrc", ico_mesh)
scn.collection.objects.link(ico)
ico.hide_render = True
ico.hide_viewport = True

m_star = bpy.data.materials.new("StarMat")
m_star.use_nodes = True
sn = m_star.node_tree
for n in list(sn.nodes):
    sn.nodes.remove(n)
so = sn.nodes.new("ShaderNodeOutputMaterial")
se = sn.nodes.new("ShaderNodeEmission")
se.inputs["Color"].default_value = (0.62, 0.82, 1.0, 1.0)
se.inputs["Strength"].default_value = 3.0
sn.links.new(se.outputs["Emission"], so.inputs["Surface"])
ico.data.materials.append(m_star)

plane = bpy.data.meshes.new("SF")
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=45.0)
bm.to_mesh(plane); bm.free()
stars_obj = bpy.data.objects.new("Stars", plane)
scn.collection.objects.link(stars_obj)

gn = bpy.data.node_groups.new("StarGN", 'GeometryNodeTree')
gn.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
gn.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
N = gn.nodes; L = gn.links
gin = N.new("NodeGroupInput"); gout = N.new("NodeGroupOutput")
gin.location = (-600, 0); gout.location = (600, 0)
dist = N.new("GeometryNodeDistributePointsOnFaces")
dist.location = (-400, 0)
dist.distribute_method = 'RANDOM'
dist.inputs["Density"].default_value = 4.0
oi = N.new("GeometryNodeObjectInfo")
oi.location = (-400, -250)
oi.inputs["Object"].default_value = ico
oi.inputs["As Instance"].default_value = True
rv = N.new("FunctionNodeRandomValue")
rv.location = (-400, -450)
rv.data_type = 'FLOAT'
rv.inputs["Min"].default_value = 0.010
rv.inputs["Max"].default_value = 0.045
iop = N.new("GeometryNodeInstanceOnPoints")
iop.location = (100, 0)
L.new(gin.outputs[0], dist.inputs["Mesh"])
L.new(dist.outputs["Points"], iop.inputs["Points"])
L.new(oi.outputs["Geometry"], iop.inputs["Instance"])
L.new(rv.outputs["Value"], iop.inputs["Scale"])
L.new(iop.outputs["Instances"], gout.inputs[0])
mod = stars_obj.modifiers.new("StarGN", 'NODES')
mod.node_group = gn

# ---------- 中央线框几何 ----------
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=2, radius=2.4)
core_mesh = bpy.data.meshes.new("core")
bm.to_mesh(core_mesh); bm.free()
core = bpy.data.objects.new("Core", core_mesh)
scn.collection.objects.link(core)
core.location = (0, 0, 0)

m_core = bpy.data.materials.new("CoreMat")
m_core.use_nodes = True
cn = m_core.node_tree
for n in list(cn.nodes):
    cn.nodes.remove(n)
co = cn.nodes.new("ShaderNodeOutputMaterial")
ce = cn.nodes.new("ShaderNodeEmission")
ce.inputs["Color"].default_value = (0.10, 0.55, 0.95, 1.0)
ce.inputs["Strength"].default_value = 1.6
cn.links.new(ce.outputs["Emission"], co.inputs["Surface"])
core.data.materials.append(m_core)

wf = core.modifiers.new("Wire", 'WIREFRAME')
wf.thickness = 0.012
wf.use_even_offset = True

# 缓慢自转：8 秒转一圈
core.rotation_euler = (0.0, 0.0, 0.0)
core.keyframe_insert("rotation_euler", frame=1)
core.rotation_euler = (0.0, 0.0, math.radians(120))
core.keyframe_insert("rotation_euler", frame=65)
core.rotation_euler = (0.0, 0.0, math.radians(240))
core.keyframe_insert("rotation_euler", frame=129)
core.rotation_euler = (0.0, 0.0, math.radians(360))
core.keyframe_insert("rotation_euler", frame=193)

# ---------- 柔光带 ----------
def make_streak(name, loc, rot, size, color, strength):
    m = bpy.data.meshes.new(name)
    b = bmesh.new()
    bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=1.0)
    b.to_mesh(m); b.free()
    o = bpy.data.objects.new(name, m)
    scn.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    o.scale = size
    mat = bpy.data.materials.new(name + "M")
    mat.use_nodes = True
    mn = mat.node_tree
    for n in list(mn.nodes):
        mn.nodes.remove(n)
    outn = mn.nodes.new("ShaderNodeOutputMaterial")
    em = mn.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    gr = mn.nodes.new("ShaderNodeTexGradient")
    gr.gradient_type = 'SPHERICAL'
    tc2 = mn.nodes.new("ShaderNodeTexCoord")
    mul = mn.nodes.new("ShaderNodeMath")
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = strength
    mn.links.new(tc2.outputs["Generated"], gr.inputs["Vector"])
    mn.links.new(gr.outputs["Fac"], mul.inputs[0])
    mn.links.new(mul.outputs["Value"], em.inputs["Strength"])
    mn.links.new(em.outputs["Emission"], outn.inputs["Surface"])
    o.data.materials.append(mat)
    return o

s1 = make_streak("Streak1", (-6, 0, -4), (math.radians(90), 0, math.radians(20)), (26, 4, 1), (0.10, 0.35, 0.75), 1.2)
s2 = make_streak("Streak2", (7, 0, -6), (math.radians(90), 0, math.radians(-15)), (30, 3, 1), (0.25, 0.16, 0.55), 0.9)

# ---------- 相机 ----------
cam_d = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_d)
scn.collection.objects.link(cam)
scn.camera = cam
cam.location = (0, 0, 11)
cam.rotation_euler = (0, 0, 0)
cam_d.lens = 40

# ---------- 合成器：辉光 ----------
comp_note = "ok"
try:
    if hasattr(scn, "compositing_node_group"):
        cg = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
        cg.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
        scn.compositing_node_group = cg
        cnt = cg
        rl = cnt.nodes.new("CompositorNodeRLayers")
        gl = cnt.nodes.new("CompositorNodeGlare")
        outp = cnt.nodes.new("NodeGroupOutput")
        cnt.links.new(rl.outputs["Image"], gl.inputs["Image"])
        cnt.links.new(gl.outputs["Image"], outp.inputs[0])
        rl.location = (-400, 0); gl.location = (-150, 0); outp.location = (200, 0)
    else:
        cnt = scn.node_tree
        for n in list(cnt.nodes):
            cnt.nodes.remove(n)
        rl = cnt.nodes.new("CompositorNodeRLayers")
        gl = cnt.nodes.new("CompositorNodeGlare")
        comp = cnt.nodes.new("CompositorNodeComposite")
        cnt.links.new(rl.outputs["Image"], gl.inputs["Image"])
        cnt.links.new(gl.outputs["Image"], comp.inputs["Image"])
        rl.location = (-400, 0); gl.location = (-150, 0); comp.location = (200, 0)

    gl.glare_type = 'FOG_GLOW'
    try:
        gl.quality = 'HIGH'
    except Exception:
        pass
    for sock_name, val in (("Threshold", 0.55), ("Size", 8)):
        if sock_name in gl.inputs:
            try:
                gl.inputs[sock_name].default_value = val
            except Exception:
                pass
    for attr, val in (("threshold", 0.55), ("size", 8)):
        if hasattr(gl, attr):
            try:
                setattr(gl, attr, val)
            except Exception:
                pass
except Exception as e:
    comp_note = "compositor_failed: %s" % e

# ---------- 预览渲 3 帧 ----------
info = {"engine": ENGINE, "compositor": comp_note, "frames": []}
for f in (1, 64, 128):
    scn.frame_set(f)
    p = os.path.join(OUT, f"preview_{f:03d}.png")
    scn.render.filepath = p
    bpy.ops.render.render(write_still=True)
    info["frames"].append(os.path.basename(p))

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "annual_bg.blend"))
print("DONE " + json.dumps(info, ensure_ascii=False))
