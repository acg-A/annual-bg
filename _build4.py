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

tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1200, 100)
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-1000, 160)
ramp_base = nt.nodes.new("ShaderNodeValToRGB"); ramp_base.location = (-800, 160)
noise = nt.nodes.new("ShaderNodeTexNoise"); noise.location = (-800, -260)
noise.noise_dimensions = '4D'
noise.inputs["Scale"].default_value = 1.15
noise.inputs["Detail"].default_value = 3.0
noise.inputs["Roughness"].default_value = 0.52
noise.inputs["Distortion"].default_value = 0.15
ramp_neb = nt.nodes.new("ShaderNodeValToRGB"); ramp_neb.location = (-560, -260)
mix = nt.nodes.new("ShaderNodeMixRGB"); mix.location = (-260, 0)
mix.blend_type = 'ADD'
mix.inputs["Fac"].default_value = 0.55
bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (0, 0)
wo = nt.nodes.new("ShaderNodeOutputWorld"); wo.location = (220, 0)
nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
nt.links.new(sep.outputs["Z"], ramp_base.inputs["Fac"])
nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])
nt.links.new(noise.outputs["Fac"], ramp_neb.inputs["Fac"])
nt.links.new(ramp_base.outputs["Color"], mix.inputs[1])
nt.links.new(ramp_neb.outputs["Color"], mix.inputs[2])
nt.links.new(mix.outputs["Color"], bg.inputs["Color"])
nt.links.new(bg.outputs["Background"], wo.inputs["Surface"])

cn = ramp_neb.color_ramp
while len(cn.elements) < 3:
    cn.elements.new(0.55)
while len(cn.elements) > 3:
    cn.elements.remove(cn.elements[-1])
cn.elements[0].position = 0.30
cn.elements[0].color = (0, 0, 0, 1)
cn.elements[1].position = 0.55
cn.elements[2].position = 0.72

noise.inputs["W"].default_value = 0.0
noise.inputs["W"].keyframe_insert("default_value", frame=1)
noise.inputs["W"].default_value = 1.0
noise.inputs["W"].keyframe_insert("default_value", frame=97)
noise.inputs["W"].default_value = 0.0
noise.inputs["W"].keyframe_insert("default_value", frame=193)

def palette(base_lo, base_hi, neb_mid, neb_hi, neb_fac=0.55):
    cb = ramp_base.color_ramp
    cb.elements[0].position = 0.0
    cb.elements[0].color = (*base_lo, 1.0)
    cb.elements[1].position = 1.0
    cb.elements[1].color = (*base_hi, 1.0)
    cn.elements[0].color = (0, 0, 0, 1)
    cn.elements[1].color = (*neb_mid, 1.0)
    cn.elements[2].color = (*neb_hi, 1.0)
    mix.inputs["Fac"].default_value = neb_fac

# ================= 星点 =================
ico_mesh = bpy.data.meshes.new("ico")
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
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
so = sn.nodes.new("ShaderNodeOutputMaterial"); so.location = (200, 0)
se = sn.nodes.new("ShaderNodeEmission"); se.location = (0, 0)
se.inputs["Color"].default_value = (0.78, 0.89, 1.0, 1.0)
se.inputs["Strength"].default_value = 1.25
sn.links.new(se.outputs["Emission"], so.inputs["Surface"])
ico.data.materials.append(m_star)

plane = bpy.data.meshes.new("SF")
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=55.0)
bm.to_mesh(plane); bm.free()
stars_obj = bpy.data.objects.new("Stars", plane)
scn.collection.objects.link(stars_obj)

gn = bpy.data.node_groups.new("StarGN", 'GeometryNodeTree')
gn.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
gn.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
N = gn.nodes; L = gn.links
gin = N.new("NodeGroupInput"); gin.location = (-1100, 0)
gout = N.new("NodeGroupOutput"); gout.location = (900, 0)
dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.location = (-880, 0)
dist.distribute_method = 'RANDOM'
dist.inputs["Density"].default_value = 4.0
L.new(gin.outputs[0], dist.inputs["Mesh"])

rvec = N.new("FunctionNodeRandomValue"); rvec.location = (-880, -300)
rvec.data_type = 'FLOAT_VECTOR'
rvec.inputs["Min"].default_value = (-9.0, -9.0, -24.0)
rvec.inputs["Max"].default_value = (9.0, 9.0, 2.0)

setpos = N.new("GeometryNodeSetPosition"); setpos.location = (-580, 0)
L.new(dist.outputs["Points"], setpos.inputs["Geometry"])
L.new(rvec.outputs["Value"], setpos.inputs["Offset"])

rnd = N.new("FunctionNodeRandomValue"); rnd.location = (-880, -560)
rnd.data_type = 'FLOAT'
rnd.inputs["Min"].default_value = 0.0
rnd.inputs["Max"].default_value = 1.0

pw = N.new("ShaderNodeMath"); pw.location = (-680, -560)
pw.operation = 'POWER'
pw.inputs[1].default_value = 4.5
L.new(rnd.outputs["Value"], pw.inputs[0])

mma = N.new("ShaderNodeMath"); mma.location = (-500, -560)
mma.operation = 'MULTIPLY_ADD'
mma.inputs[1].default_value = 0.045
mma.inputs[2].default_value = 0.004
L.new(pw.outputs["Value"], mma.inputs[0])

oi = N.new("GeometryNodeObjectInfo"); oi.location = (-580, -300)
oi.inputs["Object"].default_value = ico
oi.inputs["As Instance"].default_value = True

iop = N.new("GeometryNodeInstanceOnPoints"); iop.location = (200, 0)
L.new(setpos.outputs["Geometry"], iop.inputs["Points"])
L.new(oi.outputs["Geometry"], iop.inputs["Instance"])
L.new(mma.outputs["Value"], iop.inputs["Scale"])
L.new(iop.outputs["Instances"], gout.inputs[0])

mod = stars_obj.modifiers.new("StarGN", 'NODES')
mod.node_group = gn

# ================= 相机 =================
cam_d = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_d)
scn.collection.objects.link(cam)
scn.camera = cam
cam_d.lens = 42
cam.location = (-0.55, 0.0, 11.0)
cam.rotation_euler = (0, 0, 0)
cam.keyframe_insert("location", frame=1)
cam.location = (0.55, 0.0, 11.0)
cam.keyframe_insert("location", frame=97)
cam.location = (-0.55, 0.0, 11.0)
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
    for k, v in (("Threshold", 1.0), ("Size", 0.5), ("Strength", 0.5), ("Smoothness", 0.3)):
        if k in gl.inputs:
            try:
                gl.inputs[k].default_value = v
            except Exception:
                pass
except Exception:
    pass

PALETTES = {
    "A_深蓝星海": ((0.0020, 0.0040, 0.0120), (0.0090, 0.0250, 0.0620),
                  (0.016, 0.030, 0.090), (0.030, 0.075, 0.115), 0.55),
    "B_暖金夜色": ((0.0090, 0.0055, 0.0030), (0.0420, 0.0270, 0.0100),
                  (0.070, 0.040, 0.012), (0.110, 0.072, 0.020), 0.55),
    "C_青紫极光": ((0.0035, 0.0035, 0.0130), (0.0180, 0.0090, 0.0420),
                  (0.020, 0.075, 0.100), (0.085, 0.020, 0.085), 0.62),
}

info = {}
for name, pal in PALETTES.items():
    palette(*pal)
    scn.frame_set(96)
    p = os.path.join(OUT, "pal_%s.png" % name)
    scn.render.filepath = p
    bpy.ops.render.render(write_still=True)
    info[name] = os.path.basename(p)

palette(*PALETTES["A_深蓝星海"])
scn.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "annual_bg_v4.blend"))
print("DONE " + json.dumps(info, ensure_ascii=False))
