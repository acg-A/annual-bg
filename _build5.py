import bpy, bmesh, math, os, json

OUT = r"C:\Users\21087\Documents\deepseek-harness\default-workspace\annual-bg"
os.makedirs(OUT, exist_ok=True)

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
try:
    scn.eevee.taa_render_samples = 48
except Exception:
    pass

# ================= 世界 =================
world = bpy.data.worlds.new("W")
scn.world = world
world.use_nodes = True
nt = world.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)

tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1400, 100)
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-1200, 260)
ramp_base = nt.nodes.new("ShaderNodeValToRGB"); ramp_base.location = (-1000, 260)

noise = nt.nodes.new("ShaderNodeTexNoise"); noise.location = (-1000, -120)
noise.noise_dimensions = '4D'
noise.inputs["Scale"].default_value = 1.15
noise.inputs["Detail"].default_value = 3.0
noise.inputs["Roughness"].default_value = 0.52
noise.inputs["Distortion"].default_value = 0.15
ramp_neb = nt.nodes.new("ShaderNodeValToRGB"); ramp_neb.location = (-760, -120)

mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-1200, -520)
mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(26.0))
grad = nt.nodes.new("ShaderNodeTexGradient"); grad.location = (-1000, -520)
grad.gradient_type = 'LINEAR'
ramp_band = nt.nodes.new("ShaderNodeValToRGB"); ramp_band.location = (-760, -520)

mix1 = nt.nodes.new("ShaderNodeMixRGB"); mix1.location = (-480, 120)
mix1.blend_type = 'ADD'
mix1.inputs["Fac"].default_value = 0.55
mix2 = nt.nodes.new("ShaderNodeMixRGB"); mix2.location = (-240, 120)
mix2.blend_type = 'ADD'
mix2.inputs["Fac"].default_value = 0.55
bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (0, 120)
wo = nt.nodes.new("ShaderNodeOutputWorld"); wo.location = (220, 120)

nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
nt.links.new(sep.outputs["Z"], ramp_base.inputs["Fac"])
nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])
nt.links.new(noise.outputs["Fac"], ramp_neb.inputs["Fac"])
nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
nt.links.new(grad.outputs["Fac"], ramp_band.inputs["Fac"])
nt.links.new(ramp_base.outputs["Color"], mix1.inputs[1])
nt.links.new(ramp_neb.outputs["Color"], mix1.inputs[2])
nt.links.new(mix1.outputs["Color"], mix2.inputs[1])
nt.links.new(ramp_band.outputs["Color"], mix2.inputs[2])
nt.links.new(mix2.outputs["Color"], bg.inputs["Color"])
nt.links.new(bg.outputs["Background"], wo.inputs["Surface"])

cb = ramp_base.color_ramp
cb.elements[0].position = 0.0
cb.elements[0].color = (0.0018, 0.0036, 0.0110, 1.0)
cb.elements[1].position = 1.0
cb.elements[1].color = (0.0105, 0.0290, 0.0720, 1.0)

cn = ramp_neb.color_ramp
while len(cn.elements) < 3:
    cn.elements.new(0.55)
while len(cn.elements) > 3:
    cn.elements.remove(cn.elements[-1])
cn.elements[0].position = 0.32
cn.elements[0].color = (0, 0, 0, 1)
cn.elements[1].position = 0.56
cn.elements[1].color = (0.017, 0.033, 0.092, 1.0)
cn.elements[2].position = 0.74
cn.elements[2].color = (0.030, 0.066, 0.104, 1.0)

cbn = ramp_band.color_ramp
while len(cbn.elements) < 3:
    cbn.elements.new(0.5)
while len(cbn.elements) > 3:
    cbn.elements.remove(cbn.elements[-1])
cbn.elements[0].position = 0.16
cbn.elements[0].color = (0, 0, 0, 1)
cbn.elements[1].position = 0.50
cbn.elements[1].color = (0.020, 0.027, 0.044, 1.0)
cbn.elements[2].position = 0.84
cbn.elements[2].color = (0, 0, 0, 1)

noise.inputs["W"].default_value = 0.0
noise.inputs["W"].keyframe_insert("default_value", frame=1)
noise.inputs["W"].default_value = 1.0
noise.inputs["W"].keyframe_insert("default_value", frame=97)
noise.inputs["W"].default_value = 0.0
noise.inputs["W"].keyframe_insert("default_value", frame=193)

# ================= 星点源 =================
ico_mesh = bpy.data.meshes.new("ico")
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
bm.to_mesh(ico_mesh); bm.free()
ico = bpy.data.objects.new("IcoSrc", ico_mesh)
scn.collection.objects.link(ico)
ico.hide_render = True
ico.hide_viewport = True


def make_star_layer(name, z, density, s_min, s_max, power, strength, tint,
                    spread_xy, z_spread, plane_size=60.0):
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
    m1.operation = 'SUBTRACT'
    m1.inputs[0].default_value = 1.0
    m2 = sn.nodes.new("ShaderNodeMath"); m2.location = (-20, -60)
    m2.operation = 'POWER'
    m2.inputs[1].default_value = 1.7
    m3 = sn.nodes.new("ShaderNodeMath"); m3.location = (100, -60)
    m3.operation = 'MULTIPLY'
    m3.inputs[1].default_value = strength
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
    ob.data.materials.append(mat)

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
    pw.operation = 'POWER'
    pw.inputs[1].default_value = power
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


make_star_layer("StarsFar", -26.0, 1.1, 0.008, 0.028, 4.0, 2.5,
                (0.66, 0.76, 1.0), 5.0, (-3.0, 3.0), plane_size=34.0)
make_star_layer("StarsMid", -12.0, 0.7, 0.014, 0.045, 4.2, 4.0,
                (0.74, 0.86, 1.0), 4.0, (-4.0, 4.0), plane_size=24.0)
make_star_layer("StarsNear", -2.0, 0.45, 0.020, 0.080, 4.6, 6.0,
                (0.82, 0.90, 1.0), 3.0, (-3.0, 3.0), plane_size=16.0)

# ================= 相机 =================
cam_d = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_d)
scn.collection.objects.link(cam)
scn.camera = cam
cam_d.lens = 42
cam.location = (-0.60, 0.0, 11.0)
cam.rotation_euler = (0, 0, 0)
cam.keyframe_insert("location", frame=1)
cam.location = (0.60, 0.0, 11.0)
cam.keyframe_insert("location", frame=97)
cam.location = (-0.60, 0.0, 11.0)
cam.keyframe_insert("location", frame=193)

# ================= 合成器 =================
try:
    cg = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
    cg.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    scn.compositing_node_group = cg
    rl = cg.nodes.new("CompositorNodeRLayers"); rl.location = (-500, 0)
    gl = cg.nodes.new("CompositorNodeGlare"); gl.location = (-200, 0)
    outp = cg.nodes.new("NodeGroupOutput"); outp.location = (150, 0)
    cg.links.new(rl.outputs["Image"], gl.inputs["Image"])
    cg.links.new(gl.outputs["Image"], outp.inputs[0])
    for v in ("Fog Glow", "FOG_GLOW", "Bloom"):
        try:
            gl.inputs["Type"].default_value = v
            break
        except Exception:
            continue
    for k, v in (("Threshold", 0.55), ("Size", 0.6), ("Strength", 1.1), ("Smoothness", 0.35)):
        if k in gl.inputs:
            try:
                gl.inputs[k].default_value = v
            except Exception:
                pass
except Exception:
    pass

scn.view_settings.view_transform = 'Standard'
scn.view_settings.look = 'None'
scn.view_settings.exposure = -0.6
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "annual_bg_A.blend"))

info = {"frames": []}
for f in (1, 64, 128):
    scn.frame_set(f)
    p = os.path.join(OUT, "A_%03d.png" % f)
    scn.render.filepath = p
    bpy.ops.render.render(write_still=True)
    info["frames"].append(os.path.basename(p))
print("DONE " + json.dumps(info, ensure_ascii=False))



