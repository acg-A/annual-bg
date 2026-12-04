import bpy, bmesh, math, os, random

OUT = r"C:\Users\21087\Documents\deepseek-harness\default-workspace\annual-bg"
random.seed(77)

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

# ============ 世界 ============
w = bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
wnt = w.node_tree
for n in list(wnt.nodes):
    wnt.nodes.remove(n)
tc = wnt.nodes.new("ShaderNodeTexCoord")
sep = wnt.nodes.new("ShaderNodeSeparateXYZ")
ramp = wnt.nodes.new("ShaderNodeValToRGB")
addc = wnt.nodes.new("ShaderNodeMixRGB"); addc.blend_type = 'ADD'
addc.inputs["Fac"].default_value = 1.0
wsub = wnt.nodes.new("ShaderNodeVectorMath"); wsub.operation = 'SUBTRACT'
wsub.inputs[1].default_value = (0.5, 0.5, 0.0)
wlen = wnt.nodes.new("ShaderNodeVectorMath"); wlen.operation = 'LENGTH'
wmap = wnt.nodes.new("ShaderNodeMapRange")
wmap.inputs["From Min"].default_value = 0.0
wmap.inputs["From Max"].default_value = 0.70
wmap.inputs["To Min"].default_value = 1.0
wmap.inputs["To Max"].default_value = 0.0
wpw = wnt.nodes.new("ShaderNodeMath"); wpw.operation = 'POWER'
wpw.inputs[1].default_value = 2.4
wsc = wnt.nodes.new("ShaderNodeMath"); wsc.operation = 'MULTIPLY'
wsc.inputs[1].default_value = 0.26
bg = wnt.nodes.new("ShaderNodeBackground")
wo = wnt.nodes.new("ShaderNodeOutputWorld")
wnt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
wnt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
cr = ramp.color_ramp
cr.elements[0].position = 0.0
cr.elements[0].color = (0.010, 0.045, 0.150, 1.0)
cr.elements[1].position = 1.0
cr.elements[1].color = (0.004, 0.016, 0.070, 1.0)
wnt.links.new(tc.outputs["Window"], wsub.inputs[0])
wnt.links.new(wsub.outputs["Vector"], wlen.inputs[0])
wnt.links.new(wlen.outputs["Value"], wmap.inputs[0])
wnt.links.new(wmap.outputs["Result"], wpw.inputs[0])
wnt.links.new(wpw.outputs["Value"], wsc.inputs[0])
wnt.links.new(ramp.outputs["Color"], addc.inputs[1])
wnt.links.new(wsc.outputs["Value"], addc.inputs[2])
wnt.links.new(addc.outputs["Color"], bg.inputs["Color"])
wnt.links.new(bg.outputs["Background"], wo.inputs["Surface"])


def neon(name, color, strength):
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


def poly_ring(name, sides, major, minor, z, color, strength, rotz0, spin):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=sides * 3, minor_segments=8)
    ob = bpy.context.active_object
    ob.name = name
    # 通过删除顶点/边无法直接得到多边形，改用数学：把圆环重建成 N 边形
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    for v in bm.verts:
        ang = math.atan2(v.co.y, v.co.x)
        step = 2.0 * math.pi / sides
        a = round(ang / step) * step
        r = math.hypot(v.co.x, v.co.y)
        v.co.x = math.cos(a) * r
        v.co.y = math.sin(a) * r
    bm.to_mesh(me)
    bm.free()
    ob.location = (0.0, 0.0, z)
    ob.rotation_euler = (0.0, 0.0, rotz0)
    mat, em = neon(name, color, strength)
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for f, extra in ((1, 0.0), (193, spin)):
        ob.rotation_euler = (0.0, 0.0, rotz0 + extra)
        ob.keyframe_insert("rotation_euler", frame=f)
    return ob, em


# 三层八边形 + 一个旋转方块
poly_ring("OctOuter", 8, 2.55, 0.022, -13.0, (0.28, 0.62, 1.0), 2.2, 0.0, math.pi / 4)
poly_ring("OctMid", 8, 1.80, 0.018, -12.6, (0.45, 0.78, 1.0), 2.0, math.pi / 8, -math.pi / 4)
poly_ring("OctInner", 8, 1.15, 0.014, -12.2, (0.75, 0.92, 1.0), 1.7, 0.0, math.pi / 4)
poly_ring("SqCore", 4, 0.55, 0.030, -11.8, (0.85, 0.95, 1.0), 1.5, math.pi / 4, math.pi / 2)

# ============ 漂浮小几何 ============
def small_poly(idx, sides, major, minor, x, y, z, color, strength, rot, spin):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=sides * 3, minor_segments=6)
    ob = bpy.context.active_object
    ob.name = "Geo%02d" % idx
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    for v in bm.verts:
        ang = math.atan2(v.co.y, v.co.x)
        step = 2.0 * math.pi / sides
        a = round(ang / step) * step
        r = math.hypot(v.co.x, v.co.y)
        v.co.x = math.cos(a) * r
        v.co.y = math.sin(a) * r
    bm.to_mesh(me)
    bm.free()
    ob.location = (x, y, z)
    ob.rotation_euler = rot
    mat, em = neon(ob.name, color, strength)
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for f, extra in ((1, 0.0), (193, spin)):
        ob.rotation_euler = (rot[0], rot[1], rot[2] + extra)
        ob.keyframe_insert("rotation_euler", frame=f)
    for f in range(1, 194, 12):
        t = (f - 1) / 192.0
        ob.location = (x, y + 0.16 * math.sin(2 * math.pi * t + x), z)
        ob.keyframe_insert("location", frame=f)
    return ob

COLORS = [(0.30, 0.66, 1.0), (0.55, 0.85, 1.0), (0.80, 0.94, 1.0), (0.40, 0.55, 1.0)]
i = 0
while i < 18:
    sides = random.choice([3, 4, 4, 6, 8])
    x = random.uniform(-6.2, 6.2)
    y = random.uniform(-3.6, 3.8)
    if abs(x) < 2.9 and abs(y) < 2.2 and random.random() < 0.9:
        continue
    z = random.uniform(-16.0, -6.0)
    s = random.uniform(0.12, 0.34)
    small_poly(i, sides, s, s * 0.10, x, y, z, random.choice(COLORS),
               random.uniform(0.9, 1.6),
               (random.uniform(0, 3.1), random.uniform(0, 3.1), random.uniform(0, 3.1)),
               random.choice([math.pi, math.pi / 2, math.pi / 3, math.pi / 4]))
    i += 1

# ============ 点阵背景网格 ============
def dot_grid():
    me = bpy.data.meshes.new("GridM")
    b = bmesh.new()
    bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=22.0)
    b.to_mesh(me); b.free()
    ob = bpy.data.objects.new("DotGrid", me)
    scn.collection.objects.link(ob)
    ob.location = (0, 0, -18.0)
    mat, em = neon("DotGrid", (0.25, 0.50, 1.0), 0.9)
    sme = bpy.data.meshes.new("DotSrc")
    tb = bmesh.new()
    bmesh.ops.create_icosphere(tb, subdivisions=1, radius=1.0)
    tb.to_mesh(sme); tb.free()
    sob = bpy.data.objects.new("DotSrc", sme)
    scn.collection.objects.link(sob)
    sob.hide_render = True; sob.hide_viewport = True
    sme.materials.append(mat)
    gn = bpy.data.node_groups.new("DotGN", 'GeometryNodeTree')
    gn.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    gn.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = gn.nodes, gn.links
    gin = N.new("NodeGroupInput"); gout = N.new("NodeGroupOutput"); gout.location = (800, 0)
    dist = N.new("GeometryNodeDistributePointsOnFaces")
    dist.distribute_method = 'POISSON'
    dist.inputs["Distance Min"].default_value = 0.42
    L.new(gin.outputs[0], dist.inputs["Mesh"])
    oi = N.new("GeometryNodeObjectInfo")
    oi.inputs["Object"].default_value = sob
    oi.inputs["As Instance"].default_value = True
    iop = N.new("GeometryNodeInstanceOnPoints")
    L.new(dist.outputs["Points"], iop.inputs["Points"])
    L.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    try:
        iop.inputs["Scale"].default_value = (0.016, 0.016, 0.016)
    except Exception:
        iop.inputs["Scale"].default_value = 0.016
    L.new(iop.outputs["Instances"], gout.inputs[0])
    ob.modifiers.new("DotMod", 'NODES').node_group = gn
    return ob

dot_grid()

# ============ 相机 ============
cd = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cd)
scn.collection.objects.link(cam); scn.camera = cam
cd.lens = 50
cam.location = (0.0, 0.0, 4.2)

# ============ 合成器 ============
try:
    cg = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
    cg.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    scn.compositing_node_group = cg
    rl = cg.nodes.new("CompositorNodeRLayers")
    gl = cg.nodes.new("CompositorNodeGlare")
    op = cg.nodes.new("NodeGroupOutput")
    cg.links.new(rl.outputs["Image"], gl.inputs["Image"])
    cg.links.new(gl.outputs["Image"], op.inputs[0])
    for v in ("Fog Glow", "FOG_GLOW", "Bloom"):
        try:
            gl.inputs["Type"].default_value = v
            break
        except Exception:
            continue
    for k, v in (("Threshold", 0.7), ("Size", 0.62), ("Strength", 1.0), ("Smoothness", 0.4)):
        if k in gl.inputs:
            try:
                gl.inputs[k].default_value = v
            except Exception:
                pass
except Exception:
    pass

for fr in (1, 48, 96, 144):
    scn.frame_set(fr)
    scn.render.filepath = os.path.join(OUT, "F_%03d.png" % fr)
    bpy.ops.render.render(write_still=True)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "annual_bg_F.blend"))
print("DONE")

