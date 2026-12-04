import bpy, bmesh, math, os, random

OUT = r"C:\Users\21087\Documents\deepseek-harness\default-workspace\annual-bg"
random.seed(2026)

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

# ---------------- 世界：亮蓝渐变 ----------------
w = bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
wnt = w.node_tree
for n in list(wnt.nodes):
    wnt.nodes.remove(n)
tc = wnt.nodes.new("ShaderNodeTexCoord"); tc.location = (-900, 0)
sep = wnt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-700, 0)
ramp = wnt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-500, 0)
bg = wnt.nodes.new("ShaderNodeBackground"); bg.location = (-200, 0)
wo = wnt.nodes.new("ShaderNodeOutputWorld"); wo.location = (0, 0)
wnt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
wnt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
addc = wnt.nodes.new("ShaderNodeMixRGB"); addc.location = (-260, 60)
addc.blend_type = 'ADD'; addc.inputs["Fac"].default_value = 1.0
w2 = wnt.nodes.new("ShaderNodeTexCoord"); w2.location = (-1100, -320)
wsub = wnt.nodes.new("ShaderNodeVectorMath"); wsub.location = (-900, -320)
wsub.operation = 'SUBTRACT'; wsub.inputs[1].default_value = (0.5, 0.5, 0.0)
wlen = wnt.nodes.new("ShaderNodeVectorMath"); wlen.location = (-720, -320)
wlen.operation = 'LENGTH'
wmap = wnt.nodes.new("ShaderNodeMapRange"); wmap.location = (-540, -320)
wmap.inputs["From Min"].default_value = 0.0
wmap.inputs["From Max"].default_value = 0.62
wmap.inputs["To Min"].default_value = 1.0
wmap.inputs["To Max"].default_value = 0.0
wpw = wnt.nodes.new("ShaderNodeMath"); wpw.location = (-360, -320)
wpw.operation = 'POWER'; wpw.inputs[1].default_value = 3.0
wsc = wnt.nodes.new("ShaderNodeMath"); wsc.location = (-200, -320)
wsc.operation = 'MULTIPLY'; wsc.inputs[1].default_value = 0.34
wnt.links.new(w2.outputs["Window"], wsub.inputs[0])
wnt.links.new(wsub.outputs["Vector"], wlen.inputs[0])
wnt.links.new(wlen.outputs["Value"], wmap.inputs[0])
wnt.links.new(wmap.outputs["Result"], wpw.inputs[0])
wnt.links.new(wpw.outputs["Value"], wsc.inputs[0])
wnt.links.new(ramp.outputs["Color"], addc.inputs[1])
wnt.links.new(wsc.outputs["Value"], addc.inputs[2])
wnt.links.new(addc.outputs["Color"], bg.inputs["Color"])
wnt.links.new(bg.outputs["Background"], wo.inputs["Surface"])

cr = ramp.color_ramp
cr.elements[0].position = 0.0
cr.elements[0].color = (0.022, 0.080, 0.430, 1.0)
cr.elements[1].position = 1.0
cr.elements[1].color = (0.008, 0.030, 0.190, 1.0)
bg.inputs["Strength"].default_value = 1.0


def shaded_emission(name, color, base=0.78, contrast=0.24):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    sn = mat.node_tree
    for n in list(sn.nodes):
        sn.nodes.remove(n)
    lw = sn.nodes.new("ShaderNodeLayerWeight"); lw.location = (-560, 0)
    lw.inputs["Blend"].default_value = 0.35
    a1 = sn.nodes.new("ShaderNodeMath"); a1.location = (-380, 0)
    a1.operation = 'SUBTRACT'; a1.inputs[0].default_value = 1.0
    a2 = sn.nodes.new("ShaderNodeMath"); a2.location = (-220, 0)
    a2.operation = 'POWER'; a2.inputs[1].default_value = 0.75
    a3 = sn.nodes.new("ShaderNodeMath"); a3.location = (-60, 0)
    a3.operation = 'MULTIPLY'; a3.inputs[1].default_value = contrast
    a4 = sn.nodes.new("ShaderNodeMath"); a4.location = (100, 0)
    a4.operation = 'ADD'; a4.inputs[1].default_value = base
    em = sn.nodes.new("ShaderNodeEmission"); em.location = (280, 0)
    em.inputs["Color"].default_value = (*color, 1.0)
    outn = sn.nodes.new("ShaderNodeOutputMaterial"); outn.location = (460, 0)
    sn.links.new(lw.outputs["Facing"], a1.inputs[1])
    sn.links.new(a1.outputs["Value"], a2.inputs[0])
    sn.links.new(a2.outputs["Value"], a3.inputs[0])
    sn.links.new(a3.outputs["Value"], a4.inputs[0])
    sn.links.new(a4.outputs["Value"], em.inputs["Strength"])
    sn.links.new(em.outputs["Emission"], outn.inputs["Surface"])
    return mat


PALETTE = [
    ((0.98, 0.98, 1.00), 1.15),
    ((1.00, 0.62, 0.08), 1.15),
    ((1.00, 0.16, 0.52), 1.15),
    ((0.40, 0.14, 1.00), 1.15),
    ((0.05, 0.72, 1.00), 1.15),
    ((1.00, 0.30, 0.05), 1.15),
    ((0.30, 0.52, 1.00), 1.10),
]
MATS = [shaded_emission("Conf%d" % i, c) for i, (c, s) in enumerate(PALETTE)]

# ---------------- 金色圆环 ----------------
bpy.ops.mesh.primitive_torus_add(major_radius=1.85, minor_radius=0.050,
                                 major_segments=160, minor_segments=12)
ring = bpy.context.active_object
ring.name = "GoldRing"
ring.location = (0.0, 0.15, -13.0)
ring.rotation_euler = (0.0, 0.0, 0.0)
rmat = bpy.data.materials.new("GoldRingMat")
rmat.use_nodes = True
rsn = rmat.node_tree
for n in list(rsn.nodes):
    rsn.nodes.remove(n)
rem = rsn.nodes.new("ShaderNodeEmission")
rem.inputs["Color"].default_value = (1.0, 0.58, 0.12, 1.0)
rem.inputs["Strength"].default_value = 1.15
rout = rsn.nodes.new("ShaderNodeOutputMaterial"); rout.location = (250, 0)
rsn.links.new(rem.outputs["Emission"], rout.inputs["Surface"])
ring.data.materials.clear()
ring.data.materials.append(rmat)
for k, s in ((1, 1.00), (49, 1.03), (97, 1.00), (145, 1.03), (193, 1.00)):
    ring.scale = (s, s, 1.0)
    ring.keyframe_insert("scale", frame=k)

# ---------------- 漂浮色块 ----------------
def add_block(idx, x, y, z, size, thick, mat, rot, spin, bob, phase):
    me = bpy.data.meshes.new("Blk%dM" % idx)
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me); b.free()
    ob = bpy.data.objects.new("Blk%02d" % idx, me)
    scn.collection.objects.link(ob)
    ob.location = (x, y, z)
    ob.scale = (size, size * 0.82, thick)
    ob.rotation_euler = rot
    ob.data.materials.append(mat)
    for f, extra in ((1, 0.0), (193, math.pi)):
        ob.rotation_euler = (rot[0] + extra * spin[0], rot[1] + extra * spin[1], rot[2] + extra * spin[2])
        ob.keyframe_insert("rotation_euler", frame=f)
    for f in range(1, 194, 12):
        t = (f - 1) / 192.0
        dz = bob * math.sin(2 * math.pi * t + phase)
        dx = 0.10 * math.sin(2 * math.pi * t + phase * 1.7)
        ob.location = (x + dx, y, z + dz)
        ob.keyframe_insert("location", frame=f)
    return ob

idx = 0
placed = 0
attempts = 0
while placed < 44 and attempts < 6000:
    attempts += 1
    x = random.uniform(-5.8, 5.8)
    y = random.uniform(-3.4, 3.6)
    # 中间留白：给台上的人
    if abs(x) < 1.95 and abs(y) < 1.55 and random.random() < 0.86:
        continue
    far = random.random() < 0.55
    z = random.uniform(-14.0, -9.0) if far else random.uniform(-7.5, -3.2)
    s = random.uniform(0.16, 0.44) if far else random.uniform(0.26, 0.72)
    mat = MATS[random.randrange(len(MATS))]
    rot = (random.uniform(0, math.pi), random.uniform(0, math.pi), random.uniform(0, math.pi))
    spin = (random.choice([0, 1, 1, 0]), random.choice([0, 1, 1, 0]), random.choice([0, 0, 1]))
    add_block(idx, x, y, z, s, s * random.uniform(0.26, 0.48), mat, rot, spin,
              random.uniform(0.12, 0.38), random.uniform(0, 6.28))
    idx += 1
    placed += 1

# ---------------- 星尘 ----------------
def make_dust(name, z, density, s_min, s_max, strength, tint, spread, plane_size):
    me = bpy.data.meshes.new(name + "M")
    b = bmesh.new()
    bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=plane_size)
    b.to_mesh(me); b.free()
    ob = bpy.data.objects.new(name, me)
    scn.collection.objects.link(ob)
    ob.location = (0, 0, z)
    mat = bpy.data.materials.new(name + "Mat")
    mat.use_nodes = True
    sn = mat.node_tree
    for n in list(sn.nodes):
        sn.nodes.remove(n)
    em = sn.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*tint, 1.0)
    em.inputs["Strength"].default_value = strength
    outn = sn.nodes.new("ShaderNodeOutputMaterial"); outn.location = (250, 0)
    sn.links.new(em.outputs["Emission"], outn.inputs["Surface"])
    sme = bpy.data.meshes.new(name + "Ico")
    tb = bmesh.new()
    bmesh.ops.create_icosphere(tb, subdivisions=2, radius=1.0)
    tb.to_mesh(sme); tb.free()
    sob = bpy.data.objects.new(name + "Src", sme)
    scn.collection.objects.link(sob)
    sob.hide_render = True; sob.hide_viewport = True
    sme.materials.append(mat)
    gn = bpy.data.node_groups.new(name + "GN", 'GeometryNodeTree')
    gn.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    gn.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = gn.nodes, gn.links
    gin = N.new("NodeGroupInput"); gout = N.new("NodeGroupOutput"); gout.location = (900, 0)
    dist = N.new("GeometryNodeDistributePointsOnFaces")
    dist.distribute_method = 'RANDOM'
    dist.inputs["Density"].default_value = density
    L.new(gin.outputs[0], dist.inputs["Mesh"])
    rv = N.new("FunctionNodeRandomValue"); rv.data_type = 'FLOAT_VECTOR'
    rv.inputs["Min"].default_value = (-spread, -spread, -5.0)
    rv.inputs["Max"].default_value = (spread, spread, 3.0)
    sp = N.new("GeometryNodeSetPosition")
    L.new(dist.outputs["Points"], sp.inputs["Geometry"])
    L.new(rv.outputs["Value"], sp.inputs["Offset"])
    rnd = N.new("FunctionNodeRandomValue"); rnd.data_type = 'FLOAT'
    pw = N.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = 4.0
    L.new(rnd.outputs["Value"], pw.inputs[0])
    mma = N.new("ShaderNodeMath"); mma.operation = 'MULTIPLY_ADD'
    mma.inputs[1].default_value = (s_max - s_min)
    mma.inputs[2].default_value = s_min
    L.new(pw.outputs["Value"], mma.inputs[0])
    oi = N.new("GeometryNodeObjectInfo")
    oi.inputs["Object"].default_value = sob
    oi.inputs["As Instance"].default_value = True
    iop = N.new("GeometryNodeInstanceOnPoints")
    L.new(sp.outputs["Geometry"], iop.inputs["Points"])
    L.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    L.new(mma.outputs["Value"], iop.inputs["Scale"])
    L.new(iop.outputs["Instances"], gout.inputs[0])
    ob.modifiers.new(name + "Mod", 'NODES').node_group = gn
    return ob

make_dust("DustE", -8.0, 1.2, 0.006, 0.020, 2.4, (0.85, 0.93, 1.0), 5.0, 22.0)

# ---------------- 相机 ----------------
cd = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cd)
scn.collection.objects.link(cam); scn.camera = cam
cd.lens = 50
cam.location = (0.0, 0.0, 4.0)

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
    for k, v in (("Threshold", 0.85), ("Size", 0.55), ("Strength", 0.7), ("Smoothness", 0.4)):
        if k in gl.inputs:
            try:
                gl.inputs[k].default_value = v
            except Exception:
                pass
except Exception:
    pass

for fr in (1, 48, 96, 144):
    scn.frame_set(fr)
    scn.render.filepath = os.path.join(OUT, "E_%03d.png" % fr)
    bpy.ops.render.render(write_still=True)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "annual_bg_E.blend"))
print("DONE blocks=%d" % idx)





