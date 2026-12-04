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

# ---------------- 世界：双色星云 ----------------
w = bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
nt = w.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)

tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1200, 0)
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-1000, 200)
rb = nt.nodes.new("ShaderNodeValToRGB"); rb.location = (-820, 200)

n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.location = (-1000, -260)
n1.noise_dimensions = '4D'
n1.inputs["Scale"].default_value = 0.95
n1.inputs["Detail"].default_value = 3.0
n1.inputs["Roughness"].default_value = 0.55
n1.inputs["Distortion"].default_value = 0.2
c1 = nt.nodes.new("ShaderNodeValToRGB"); c1.location = (-800, -260)

n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.location = (-1000, -620)
n2.noise_dimensions = '4D'
n2.inputs["Scale"].default_value = 1.7
n2.inputs["Detail"].default_value = 2.0
n2.inputs["Roughness"].default_value = 0.5
c2 = nt.nodes.new("ShaderNodeValToRGB"); c2.location = (-800, -620)

mix1 = nt.nodes.new("ShaderNodeMixRGB"); mix1.location = (-540, -100)
mix1.blend_type = 'ADD'; mix1.inputs["Fac"].default_value = 0.6
mix2 = nt.nodes.new("ShaderNodeMixRGB"); mix2.location = (-300, 100)
mix2.blend_type = 'ADD'; mix2.inputs["Fac"].default_value = 0.75

bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (-60, 100)
wo = nt.nodes.new("ShaderNodeOutputWorld"); wo.location = (160, 100)

nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
nt.links.new(sep.outputs["Z"], rb.inputs["Fac"])
nt.links.new(tc.outputs["Generated"], n1.inputs["Vector"])
nt.links.new(n1.outputs["Fac"], c1.inputs["Fac"])
nt.links.new(tc.outputs["Generated"], n2.inputs["Vector"])
nt.links.new(n2.outputs["Fac"], c2.inputs["Fac"])
nt.links.new(c1.outputs["Color"], mix1.inputs[1])
nt.links.new(c2.outputs["Color"], mix1.inputs[2])
nt.links.new(rb.outputs["Color"], mix2.inputs[1])
nt.links.new(mix1.outputs["Color"], mix2.inputs[2])
nt.links.new(mix2.outputs["Color"], bg.inputs["Color"])
nt.links.new(bg.outputs["Background"], wo.inputs["Surface"])

def three(ramp, p0, col0, p1, col1, p2, col2):
    c = ramp.color_ramp
    while len(c.elements) < 3:
        c.elements.new(0.5)
    while len(c.elements) > 3:
        c.elements.remove(c.elements[-1])
    c.elements[0].position = p0; c.elements[0].color = (*col0, 1)
    c.elements[1].position = p1; c.elements[1].color = (*col1, 1)
    c.elements[2].position = p2; c.elements[2].color = (*col2, 1)

cbr = rb.color_ramp
cbr.elements[0].position = 0.0
cbr.elements[0].color = (0.0050, 0.0035, 0.0110, 1.0)
cbr.elements[1].position = 1.0
cbr.elements[1].color = (0.0165, 0.0090, 0.0290, 1.0)

three(c1, 0.30, (0, 0, 0), 0.58, (0.075, 0.022, 0.062), 0.80, (0.035, 0.030, 0.115))
three(c2, 0.35, (0, 0, 0), 0.60, (0.014, 0.060, 0.098), 0.82, (0.055, 0.020, 0.088))

for nn, w0, w1 in ((n1, 0.0, 1.0), (n2, 0.35, 0.85)):
    for f, val in ((1, w0), (97, w1), (193, w0)):
        nn.inputs["W"].default_value = val
        nn.inputs["W"].keyframe_insert("default_value", frame=f)

# ---------------- 稀疏星点 ----------------
def make_star_layer(name, z, density, s_min, s_max, power, strength, tint,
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
    src_ob.hide_render = True; src_ob.hide_viewport = True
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

make_star_layer("PinkFar", -26.0, 0.7, 0.008, 0.028, 4.0, 1.5, (1.0, 0.88, 0.94), 5.0, (-3.0, 3.0), 34.0)
make_star_layer("PinkMid", -12.0, 0.4, 0.014, 0.045, 4.2, 2.2, (1.0, 0.92, 0.97), 4.0, (-4.0, 4.0), 24.0)
make_star_layer("PinkNear", -2.0, 0.2, 0.020, 0.070, 4.6, 3.0, (1.0, 0.96, 1.0), 3.0, (-3.0, 3.0), 16.0)

# ---------------- 相机 ----------------
cd = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cd)
scn.collection.objects.link(cam); scn.camera = cam
cd.lens = 42
cam.location = (-0.5, 0.0, 11.0); cam.keyframe_insert("location", frame=1)
cam.location = (0.5, 0.0, 11.0); cam.keyframe_insert("location", frame=97)
cam.location = (-0.5, 0.0, 11.0); cam.keyframe_insert("location", frame=193)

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
    for k, v in (("Threshold", 0.6), ("Size", 0.55), ("Strength", 0.8), ("Smoothness", 0.35)):
        if k in gl.inputs:
            try:
                gl.inputs[k].default_value = v
            except Exception:
                pass
except Exception:
    pass

scn.frame_set(96)
scn.render.filepath = os.path.join(OUT, "B_nebula.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "annual_bg_B.blend"))
print("DONE")
