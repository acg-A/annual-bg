import bpy, bmesh, math, os

OUT = r"C:\Users\21087\Documents\deepseek-harness\default-workspace\annual-bg"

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
#  B 版：金色星尘
# =====================================================================
scn = reset()
nt = new_world(scn)

tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1200, 0)
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-1000, 160)
rb = nt.nodes.new("ShaderNodeValToRGB"); rb.location = (-800, 160)
mpn = nt.nodes.new("ShaderNodeMapping"); mpn.location = (-1000, -420)
mpn.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(28.0))
grad = nt.nodes.new("ShaderNodeTexGradient"); grad.location = (-820, -420)
grad.gradient_type = 'LINEAR'
rband = nt.nodes.new("ShaderNodeValToRGB"); rband.location = (-620, -420)
mixb = nt.nodes.new("ShaderNodeMixRGB"); mixb.location = (-360, 0)
mixb.blend_type = 'ADD'
mixb.inputs["Fac"].default_value = 0.5
bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (-100, 0)
wo = nt.nodes.new("ShaderNodeOutputWorld"); wo.location = (120, 0)

nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
nt.links.new(sep.outputs["Z"], rb.inputs["Fac"])
nt.links.new(tc.outputs["Generated"], mpn.inputs["Vector"])
nt.links.new(mpn.outputs["Vector"], grad.inputs["Vector"])
nt.links.new(grad.outputs["Fac"], rband.inputs["Fac"])
nt.links.new(rb.outputs["Color"], mixb.inputs[1])
nt.links.new(rband.outputs["Color"], mixb.inputs[2])
nt.links.new(mixb.outputs["Color"], bg.inputs["Color"])
nt.links.new(bg.outputs["Background"], wo.inputs["Surface"])

cb = rb.color_ramp
cb.elements[0].position = 0.0
cb.elements[0].color = (0.0040, 0.0030, 0.0022, 1.0)
cb.elements[1].position = 1.0
cb.elements[1].color = (0.0140, 0.0098, 0.0045, 1.0)

cbn = rband.color_ramp
while len(cbn.elements) < 3:
    cbn.elements.new(0.5)
while len(cbn.elements) > 3:
    cbn.elements.remove(cbn.elements[-1])
cbn.elements[0].position = 0.18
cbn.elements[0].color = (0, 0, 0, 1)
cbn.elements[1].position = 0.50
cbn.elements[1].color = (0.045, 0.028, 0.010, 1.0)
cbn.elements[2].position = 0.82
cbn.elements[2].color = (0, 0, 0, 1)

# 星尘
def make_star_layer(scn, name, z, density, s_min, s_max, power, strength, tint,
                    spread_xy, z_spread, plane_size):
    mat = bpy.data.materials.new(name + "Mat")
    mat.use_nodes = True
    sn = mat.node_tree
    for n in list(sn.nodes):
        sn.nodes.remove(n)
    outn = sn.nodes.new("ShaderNodeOutputMaterial"); outn.location = (420, 0)
    em = sn.nodes.new("ShaderNodeEmission"); em.location = (220, 0)
    em.inputs["Color"].default_value = (*tint, 1.0)
    lw = sn.nodes.new("ShaderNodeLayerWeight"); lw.location = (-360, -60)
    lw.inputs["Blend"].default_value = 0.35
    m1 = sn.nodes.new("ShaderNodeMath"); m1.location = (-180, -60)
    m1.operation = 'SUBTRACT'; m1.inputs[0].default_value = 1.0
    m2 = sn.nodes.new("ShaderNodeMath"); m2.location = (-20, -60)
    m2.operation = 'POWER'; m2.inputs[1].default_value = 1.7
    m3 = sn.nodes.new("ShaderNodeMath"); m3.location = (100, -60)
    m3.operation = 'MULTIPLY'; m3.inputs[1].default_value = strength
    sn.links.new(lw.outputs["Facing"], m1.inputs[1])
    sn.links.new(m1.outputs["Value"], m2.inputs[0])
    sn.links.new(m2.outputs["Value"], m3.inputs[0])
    sn.links.new(m3.outputs["Value"], em.inputs["Strength"])
    sn.links.new(em.outputs["Emission"], outn.inputs["Surface"])

    src_me = bpy.data.meshes.new(name + "Ico")
    tbm = bmesh.new()
    bmesh.ops.create_icosphere(tbm, subdivisions=2, radius=1.0)
    tbm.to_mesh(src_me); tbm.free()
    src_ob = bpy.data.objects.new(name + "Src", src_me)
    scn.collection.objects.link(src_ob)
    src_ob.hide_render = True
    src_ob.hide_viewport = True
    src_me.materials.append(mat)

    me = bpy.data.meshes.new(name + "M")
    b = bmesh.new()
    bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=plane_size)
    b.to_mesh(me); b.free()
    ob = bpy.data.objects.new(name, me)
    scn.collection.objects.link(ob)
    ob.location = (0.0, 0.0, z)

    gn = bpy.data.node_groups.new(name + "GN", 'GeometryNodeTree')
    gn.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    gn.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = gn.nodes; L = gn.links
    gin = N.new("NodeGroupInput"); gin.location = (-1100, 0)
    gout = N.new("NodeGroupOutput"); gout.location = (900, 0)
    dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.location = (-880, 0)
    dist.distribute_method = 'RANDOM'
    dist.inputs["Density"].default_value = density
    L.new(gin.outputs[0], dist.inputs["Mesh"])

    rvec = N.new("FunctionNodeRandomValue"); rvec.location = (-880, -300)
    rvec.data_type = 'FLOAT_VECTOR'
    rvec.inputs["Min"].default_value = (-spread_xy, -spread_xy, z_spread[0])
    rvec.inputs["Max"].default_value = (spread_xy, spread_xy, z_spread[1])
    setpos = N.new("GeometryNodeSetPosition"); setpos.location = (-580, 0)
    L.new(dist.outputs["Points"], setpos.inputs["Geometry"])
    L.new(rvec.outputs["Value"], setpos.inputs["Offset"])

    rnd = N.new("FunctionNodeRandomValue"); rnd.location = (-880, -560)
    rnd.data_type = 'FLOAT'
    rnd.inputs["Min"].default_value = 0.0
    rnd.inputs["Max"].default_value = 1.0
    pw = N.new("ShaderNodeMath"); pw.location = (-680, -560)
    pw.operation = 'POWER'; pw.inputs[1].default_value = power
    L.new(rnd.outputs["Value"], pw.inputs[0])
    mma = N.new("ShaderNodeMath"); mma.location = (-500, -560)
    mma.operation = 'MULTIPLY_ADD'
    mma.inputs[1].default_value = (s_max - s_min)
    mma.inputs[2].default_value = s_min
    L.new(pw.outputs["Value"], mma.inputs[0])

    oi = N.new("GeometryNodeObjectInfo"); oi.location = (-580, -300)
    oi.inputs["Object"].default_value = src_ob
    oi.inputs["As Instance"].default_value = True
    iop = N.new("GeometryNodeInstanceOnPoints"); iop.location = (200, 0)
    L.new(setpos.outputs["Geometry"], iop.inputs["Points"])
    L.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    L.new(mma.outputs["Value"], iop.inputs["Scale"])
    L.new(iop.outputs["Instances"], gout.inputs[0])

    mod = ob.modifiers.new(name + "Mod", 'NODES')
    mod.node_group = gn
    return ob

make_star_layer(scn, "BFar", -26.0, 1.3, 0.008, 0.028, 4.0, 1.7, (1.0, 0.66, 0.28), 5.0, (-3.0, 3.0), 34.0)
make_star_layer(scn, "BMid", -12.0, 0.85, 0.014, 0.045, 4.2, 2.5, (1.0, 0.74, 0.36), 4.0, (-4.0, 4.0), 24.0)
make_star_layer(scn, "BNear", -2.0, 0.55, 0.020, 0.080, 4.6, 3.4, (1.0, 0.82, 0.50), 3.0, (-3.0, 3.0), 16.0)

bpy_cam = add_camera(scn, lens=42, z=11.0)
bpy_cam.location = (-0.5, 0.0, 11.0)
bpy_cam.keyframe_insert("location", frame=1)
bpy_cam.location = (0.5, 0.0, 11.0)
bpy_cam.keyframe_insert("location", frame=97)
bpy_cam.location = (-0.5, 0.0, 11.0)
bpy_cam.keyframe_insert("location", frame=193)

add_glare(scn, thr=0.55, size=0.6, strength=1.0)
scn.frame_set(96)
scn.render.filepath = os.path.join(OUT, "B_gold.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "annual_bg_B.blend"))

# =====================================================================
#  C 版：菱形网格 + 金色光环
# =====================================================================
scn = reset()
nt = new_world(scn)

tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-800, 0)
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-620, 0)
rb = nt.nodes.new("ShaderNodeValToRGB"); rb.location = (-440, 0)
bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (-160, 0)
wo = nt.nodes.new("ShaderNodeOutputWorld"); wo.location = (60, 0)
nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
nt.links.new(sep.outputs["Z"], rb.inputs["Fac"])
nt.links.new(rb.outputs["Color"], bg.inputs["Color"])
nt.links.new(bg.outputs["Background"], wo.inputs["Surface"])
cb = rb.color_ramp
cb.elements[0].position = 0.0
cb.elements[0].color = (0.0020, 0.0025, 0.0060, 1.0)
cb.elements[1].position = 1.0
cb.elements[1].color = (0.0080, 0.0105, 0.0230, 1.0)

# 菱形网格
me = bpy.data.meshes.new("Lattice")
b = bmesh.new()
bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=60.0)
b.to_mesh(me); b.free()
lat = bpy.data.objects.new("Lattice", me)
scn.collection.objects.link(lat)
lat.location = (0.0, 0.0, -18.0)

m = bpy.data.materials.new("LatticeMat")
m.use_nodes = True
mn = m.node_tree
for n in list(mn.nodes):
    mn.nodes.remove(n)
outn = mn.nodes.new("ShaderNodeOutputMaterial"); outn.location = (700, 0)
em = mn.nodes.new("ShaderNodeEmission"); em.location = (480, 100)
tr = mn.nodes.new("ShaderNodeBsdfTransparent"); tr.location = (480, -120)
mixs = mn.nodes.new("ShaderNodeMixShader"); mixs.location = (600, 0)
tcx = mn.nodes.new("ShaderNodeTexCoord"); tcx.location = (-900, 0)

def line_mask(mn, src, rot_deg, scale, width):
    mp = mn.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rot_deg))
    wv = mn.nodes.new("ShaderNodeTexWave")
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'X'
    wv.inputs["Scale"].default_value = scale
    wv.inputs["Distortion"].default_value = 0.0
    wv.inputs["Detail"].default_value = 0.0
    s1 = mn.nodes.new("ShaderNodeMath")
    s1.operation = 'SUBTRACT'
    s1.inputs[1].default_value = 0.5
    a1 = mn.nodes.new("ShaderNodeMath")
    a1.operation = 'ABSOLUTE'
    mr = mn.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = width
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    mn.links.new(src, mp.inputs["Vector"])
    mn.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    mn.links.new(wv.outputs["Fac"], s1.inputs[0])
    mn.links.new(s1.outputs["Value"], a1.inputs[0])
    mn.links.new(a1.outputs["Value"], mr.inputs["Value"])
    return mr

lm1 = line_mask(mn, tcx.outputs["Generated"], 45.0, 20.0, 0.030)
lm2 = line_mask(mn, tcx.outputs["Generated"], 135.0, 20.0, 0.030)
mmax = mn.nodes.new("ShaderNodeMath")
mmax.operation = 'MAXIMUM'

sub = mn.nodes.new("ShaderNodeVectorMath"); sub.location = (-500, -180)
sub.operation = 'SUBTRACT'
sub.inputs[1].default_value = (0.5, 0.5, 0.5)
vlen = mn.nodes.new("ShaderNodeVectorMath"); vlen.location = (-320, -180)
vlen.operation = 'LENGTH'
mr = mn.nodes.new("ShaderNodeMapRange"); mr.location = (-120, -180)
mr.inputs["From Min"].default_value = 0.08
mr.inputs["From Max"].default_value = 0.46
mr.inputs["To Min"].default_value = 1.0
mr.inputs["To Max"].default_value = 0.05
mrmul = mn.nodes.new("ShaderNodeMath"); mrmul.location = (220, 0)
mrmul.operation = 'MULTIPLY'

mn.links.new(lm1.outputs["Result"], mmax.inputs[0])
mn.links.new(lm2.outputs["Result"], mmax.inputs[1])
mn.links.new(tcx.outputs["Generated"], sub.inputs[0])
mn.links.new(sub.outputs["Vector"], vlen.inputs[0])
mn.links.new(vlen.outputs["Value"], mr.inputs["Value"])
mn.links.new(mmax.outputs["Value"], mrmul.inputs[0])
mn.links.new(mr.outputs["Result"], mrmul.inputs[1])
mn.links.new(mrmul.outputs["Value"], mixs.inputs[0])
em.inputs["Color"].default_value = (0.070, 0.115, 0.200, 1.0)
em.inputs["Strength"].default_value = 1.7
mn.links.new(tr.outputs["BSDF"], mixs.inputs[1])
mn.links.new(em.outputs["Emission"], mixs.inputs[2])
mn.links.new(mixs.outputs["Shader"], outn.inputs["Surface"])
try:
    m.surface_render_method = 'BLENDED'
except Exception:
    pass
lat.data.materials.append(m)

# 金色光环（圆环实体）
def gold_ring(name, major, minor, tilt_deg, z, strength):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=128, minor_segments=10,
                                     location=(0.0, 0.0, z))
    ob = bpy.context.active_object
    ob.name = name
    ob.rotation_euler = (math.radians(tilt_deg), 0.0, 0.0)
    mm = bpy.data.materials.new(name + "M")
    mm.use_nodes = True
    mn2 = mm.node_tree
    for n in list(mn2.nodes):
        mn2.nodes.remove(n)
    o2 = mn2.nodes.new("ShaderNodeOutputMaterial"); o2.location = (200, 0)
    e2 = mn2.nodes.new("ShaderNodeEmission"); e2.location = (0, 0)
    e2.inputs["Color"].default_value = (1.0, 0.72, 0.30, 1.0)
    e2.inputs["Strength"].default_value = strength
    mn2.links.new(e2.outputs["Emission"], o2.inputs["Surface"])
    ob.data.materials.append(mm)
    return ob

r1 = gold_ring("RingA", 3.2, 0.030, 12.0, -7.0, 2.6)
r2 = gold_ring("RingB", 5.0, 0.026, 20.0, -10.0, 2.0)
r3 = gold_ring("RingC", 7.2, 0.022, 28.0, -13.0, 1.6)

for ob, amp, ph in ((r1, 0.05, 0.0), (r2, 0.04, math.pi * 0.6), (r3, 0.03, math.pi * 1.2)):
    for f in (1, 49, 97, 145, 193):
        t = (f - 1) / 192.0 * math.tau + ph
        s = 1.0 + amp * math.sin(t)
        ob.scale = (s, s, s)
        ob.keyframe_insert("scale", frame=f)

add_camera(scn, lens=45, z=11.0)
add_glare(scn, thr=0.6, size=0.6, strength=1.0)
scn.frame_set(96)
scn.render.filepath = os.path.join(OUT, "C_ring.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "annual_bg_C.blend"))

print("DONE")


