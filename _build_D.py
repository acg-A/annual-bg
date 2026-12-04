import bpy, bmesh, math, os

OUT = r"C:\Users\21087\Documents\deepseek-harness\default-workspace\annual-bg"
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

# ---------------- 世界 ----------------
w = bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
wnt = w.node_tree
for n in list(wnt.nodes):
    wnt.nodes.remove(n)
bg = wnt.nodes.new("ShaderNodeBackground")
bg.inputs["Color"].default_value = (0.0035, 0.0055, 0.0105, 1.0)
bg.inputs["Strength"].default_value = 1.0
wo = wnt.nodes.new("ShaderNodeOutputWorld")
wnt.links.new(bg.outputs["Background"], wo.inputs["Surface"])


def plane(size, z, name):
    me = bpy.data.meshes.new(name + "M")
    b = bmesh.new()
    bmesh.ops.create_grid(b, x_segments=2, y_segments=2, size=size)
    b.to_mesh(me); b.free()
    ob = bpy.data.objects.new(name, me)
    scn.collection.objects.link(ob)
    ob.location = (0.0, 0.0, z)
    return ob


def radial_glow(name, z, size, color, strength, falloff, power):
    ob = plane(size, z, name)
    mat = bpy.data.materials.new(name + "Mat")
    mat.use_nodes = True
    sn = mat.node_tree
    for n in list(sn.nodes):
        sn.nodes.remove(n)
    tc = sn.nodes.new("ShaderNodeTexCoord"); tc.location = (-900, 0)
    sub = sn.nodes.new("ShaderNodeVectorMath"); sub.location = (-700, 0)
    sub.operation = 'SUBTRACT'
    sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    ln = sn.nodes.new("ShaderNodeVectorMath"); ln.location = (-520, 0)
    ln.operation = 'LENGTH'
    mr = sn.nodes.new("ShaderNodeMapRange"); mr.location = (-340, 0)
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = falloff
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    pw = sn.nodes.new("ShaderNodeMath"); pw.location = (-160, 0)
    pw.operation = 'POWER'; pw.inputs[1].default_value = power
    mul = sn.nodes.new("ShaderNodeMath"); mul.location = (20, 0)
    mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = strength
    em = sn.nodes.new("ShaderNodeEmission"); em.location = (200, 0)
    em.inputs["Color"].default_value = (*color, 1.0)
    outn = sn.nodes.new("ShaderNodeOutputMaterial"); outn.location = (380, 0)
    sn.links.new(tc.outputs["Generated"], sub.inputs[0])
    sn.links.new(sub.outputs["Vector"], ln.inputs[0])
    sn.links.new(ln.outputs["Value"], mr.inputs[0])
    sn.links.new(mr.outputs["Result"], pw.inputs[0])
    sn.links.new(pw.outputs["Value"], mul.inputs[0])
    sn.links.new(mul.outputs["Value"], em.inputs["Strength"])
    sn.links.new(em.outputs["Emission"], outn.inputs["Surface"])
    ob.data.materials.append(mat)
    return ob, em


# 大范围底光
radial_glow("Halo", -34.0, 44.0, (0.12, 0.45, 0.78), 0.42, 0.120, 1.9)
# 近处核心光晕
_, core_em = radial_glow("CoreGlow", -18.0, 13.0, (0.40, 0.84, 1.0), 0.32, 0.085, 2.0)

# ---------------- 中心核心球 ----------------
cme = bpy.data.meshes.new("CoreM")
cb = bmesh.new()
bmesh.ops.create_icosphere(cb, subdivisions=3, radius=1.0)
cb.to_mesh(cme); cb.free()
core = bpy.data.objects.new("Core", cme)
scn.collection.objects.link(core)
core.location = (0.0, 0.0, -20.0)
cmat = bpy.data.materials.new("CoreMat")
cmat.use_nodes = True
csn = cmat.node_tree
for n in list(csn.nodes):
    csn.nodes.remove(n)
lw = csn.nodes.new("ShaderNodeLayerWeight"); lw.location = (-500, 0)
lw.inputs["Blend"].default_value = 0.4
m1 = csn.nodes.new("ShaderNodeMath"); m1.location = (-320, 0)
m1.operation = 'SUBTRACT'; m1.inputs[0].default_value = 1.0
m2 = csn.nodes.new("ShaderNodeMath"); m2.location = (-160, 0)
m2.operation = 'POWER'; m2.inputs[1].default_value = 2.2
m3 = csn.nodes.new("ShaderNodeMath"); m3.location = (0, 0)
m3.operation = 'MULTIPLY'; m3.inputs[1].default_value = 6.5
cem = csn.nodes.new("ShaderNodeEmission"); cem.location = (170, 0)
cem.inputs["Color"].default_value = (0.72, 0.95, 1.0, 1.0)
cout = csn.nodes.new("ShaderNodeOutputMaterial"); cout.location = (350, 0)
csn.links.new(lw.outputs["Facing"], m1.inputs[1])
csn.links.new(m1.outputs["Value"], m2.inputs[0])
csn.links.new(m2.outputs["Value"], m3.inputs[0])
csn.links.new(m3.outputs["Value"], cem.inputs["Strength"])
csn.links.new(cem.outputs["Emission"], cout.inputs["Surface"])
cme.materials.append(cmat)

# ---------------- 扩散光环 ----------------
def ring_material(name, color, strength):
    mat = bpy.data.materials.new(name + "Mat")
    mat.use_nodes = True
    sn = mat.node_tree
    for n in list(sn.nodes):
        sn.nodes.remove(n)
    em = sn.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    outn = sn.nodes.new("ShaderNodeOutputMaterial"); outn.location = (250, 0)
    sn.links.new(em.outputs["Emission"], outn.inputs["Surface"])
    return mat, em


RINGS = []
for i, (phase, tilt, zz, rotz) in enumerate((
        (0.00, 0.06, -16.0, 0.0),
        (0.25, -0.05, -17.5, 0.6),
        (0.50, 0.09, -14.5, 1.1),
        (0.75, -0.03, -19.0, 1.7))):
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.010,
                                     major_segments=128, minor_segments=8)
    ob = bpy.context.active_object
    ob.name = "Ring%d" % i
    ob.location = (0.0, 0.0, zz)
    ob.rotation_euler = (tilt, 0.0, rotz)
    mat, em = ring_material("Ring%d" % i, (0.30, 0.85, 1.0), 0.0)
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    RINGS.append((ob, em, phase))

# 每个环：8 秒一个生命周期，从小到大 + 亮起再淡出
for ob, em, phase in RINGS:
    for cyc in (-1, 0, 1):
        for j in range(9):
            t = j / 8.0
            f = 1 + cyc * 192 + t * 192 - phase * 192
            s = 0.50 + t * 2.30
            st = (math.sin(math.pi * t) ** 0.75) * 2.8
            ob.scale = (s, s, s)
            ob.keyframe_insert("scale", frame=f)
            em.inputs["Strength"].default_value = st
            em.inputs["Strength"].keyframe_insert("default_value", frame=f)

# ---------------- 尘点 ----------------
def make_dust(name, z, density, s_min, s_max, strength, tint, spread, plane_size):
    mat = bpy.data.materials.new(name + "Mat")
    mat.use_nodes = True
    sn = mat.node_tree
    for n in list(sn.nodes):
        sn.nodes.remove(n)
    outn = sn.nodes.new("ShaderNodeOutputMaterial"); outn.location = (420, 0)
    em = sn.nodes.new("ShaderNodeEmission"); em.location = (220, 0)
    em.inputs["Color"].default_value = (*tint, 1.0)
    lw2 = sn.nodes.new("ShaderNodeLayerWeight"); lw2.location = (-360, -60)
    lw2.inputs["Blend"].default_value = 0.35
    a1 = sn.nodes.new("ShaderNodeMath"); a1.location = (-180, -60)
    a1.operation = 'SUBTRACT'; a1.inputs[0].default_value = 1.0
    a2 = sn.nodes.new("ShaderNodeMath"); a2.location = (-20, -60)
    a2.operation = 'POWER'; a2.inputs[1].default_value = 1.7
    a3 = sn.nodes.new("ShaderNodeMath"); a3.location = (100, -60)
    a3.operation = 'MULTIPLY'; a3.inputs[1].default_value = strength
    sn.links.new(lw2.outputs["Facing"], a1.inputs[1])
    sn.links.new(a1.outputs["Value"], a2.inputs[0])
    sn.links.new(a2.outputs["Value"], a3.inputs[0])
    sn.links.new(a3.outputs["Value"], em.inputs["Strength"])
    sn.links.new(em.outputs["Emission"], outn.inputs["Surface"])

    sme = bpy.data.meshes.new(name + "Ico")
    tb = bmesh.new()
    bmesh.ops.create_icosphere(tb, subdivisions=2, radius=1.0)
    tb.to_mesh(sme); tb.free()
    sob = bpy.data.objects.new(name + "Src", sme)
    scn.collection.objects.link(sob)
    sob.hide_render = True; sob.hide_viewport = True
    sme.materials.append(mat)

    ob = plane(plane_size, z, name)
    gn = bpy.data.node_groups.new(name + "GN", 'GeometryNodeTree')
    gn.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    gn.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = gn.nodes, gn.links
    gin = N.new("NodeGroupInput"); gin.location = (-1100, 0)
    gout = N.new("NodeGroupOutput"); gout.location = (900, 0)
    dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.location = (-880, 0)
    dist.distribute_method = 'RANDOM'
    dist.inputs["Density"].default_value = density
    L.new(gin.outputs[0], dist.inputs["Mesh"])
    rv = N.new("FunctionNodeRandomValue"); rv.location = (-880, -300)
    rv.data_type = 'FLOAT_VECTOR'
    rv.inputs["Min"].default_value = (-spread, -spread, -6.0)
    rv.inputs["Max"].default_value = (spread, spread, 4.0)
    sp = N.new("GeometryNodeSetPosition"); sp.location = (-580, 0)
    L.new(dist.outputs["Points"], sp.inputs["Geometry"])
    L.new(rv.outputs["Value"], sp.inputs["Offset"])
    rnd = N.new("FunctionNodeRandomValue"); rnd.location = (-880, -560)
    rnd.data_type = 'FLOAT'
    pw = N.new("ShaderNodeMath"); pw.location = (-680, -560)
    pw.operation = 'POWER'; pw.inputs[1].default_value = 4.0
    L.new(rnd.outputs["Value"], pw.inputs[0])
    mma = N.new("ShaderNodeMath"); mma.location = (-500, -560)
    mma.operation = 'MULTIPLY_ADD'
    mma.inputs[1].default_value = (s_max - s_min)
    mma.inputs[2].default_value = s_min
    L.new(pw.outputs["Value"], mma.inputs[0])
    oi = N.new("GeometryNodeObjectInfo"); oi.location = (-580, -300)
    oi.inputs["Object"].default_value = sob
    oi.inputs["As Instance"].default_value = True
    iop = N.new("GeometryNodeInstanceOnPoints"); iop.location = (200, 0)
    L.new(sp.outputs["Geometry"], iop.inputs["Points"])
    L.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    L.new(mma.outputs["Value"], iop.inputs["Scale"])
    L.new(iop.outputs["Instances"], gout.inputs[0])
    mod = ob.modifiers.new(name + "Mod", 'NODES')
    mod.node_group = gn
    return ob

d1 = make_dust("DustFar", -26.0, 4.0, 0.004, 0.013, 1.8, (0.55, 0.85, 1.0), 6.0, 34.0)
d2 = make_dust("DustNear", -9.0, 1.10, 0.007, 0.022, 2.6, (0.72, 0.94, 1.0), 4.5, 22.0)

for ob, amp in ((d1, 0.12), (d2, -0.20)):
    for f, a in ((1, 0.0), (49, amp), (97, 0.0), (145, -amp), (193, 0.0)):
        ob.rotation_euler = (0.0, 0.0, a)
        ob.keyframe_insert("rotation_euler", frame=f)

# ---------------- 核心脉冲（4 秒一轮） ----------------
for f, sc, st in ((1, 1.00, 6.5), (25, 1.16, 10.5), (49, 1.00, 6.5),
                  (73, 1.16, 10.5), (97, 1.00, 6.5), (121, 1.16, 10.5),
                  (145, 1.00, 6.5), (169, 1.16, 10.5), (193, 1.00, 6.5)):
    core.scale = (sc, sc, sc)
    core.keyframe_insert("scale", frame=f)

# ---------------- 相机 ----------------
cd = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cd)
scn.collection.objects.link(cam); scn.camera = cam
cd.lens = 50
for f, y in ((1, 0.0), (97, 0.0), (193, 0.0)):
    cam.location = (0.0, y, 3.2)
    cam.keyframe_insert("location", frame=f)

# ---------------- 合成器 ----------------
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
    for k, v in (("Threshold", 0.5), ("Size", 0.7), ("Strength", 1.3), ("Smoothness", 0.4)):
        if k in gl.inputs:
            try:
                gl.inputs[k].default_value = v
            except Exception:
                pass
except Exception:
    pass

for fr in (1, 40, 88, 136):
    scn.frame_set(fr)
    scn.render.filepath = os.path.join(OUT, "D_%03d.png" % fr)
    bpy.ops.render.render(write_still=True)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "annual_bg_D.blend"))
print("DONE")





