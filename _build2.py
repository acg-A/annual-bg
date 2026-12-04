import bpy, bmesh, math, os, json

OUT = r"C:\Users\21087\Documents\deepseek-harness\default-workspace\annual-bg"
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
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
try:
    scn.eevee.taa_render_samples = 32
except Exception:
    pass

N_FRAMES = 192

# ---------------- 世界：更暗的竖直渐变 ----------------
world = bpy.data.worlds.new("W")
scn.world = world
world.use_nodes = True
nt = world.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-800, 0)
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-620, 0)
ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-420, 0)
bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (-120, 0)
wo = nt.nodes.new("ShaderNodeOutputWorld"); wo.location = (80, 0)
nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
nt.links.new(bg.outputs["Background"], wo.inputs["Surface"])
cr = ramp.color_ramp
cr.elements[0].position = 0.0
cr.elements[0].color = (0.0022, 0.0045, 0.0140, 1.0)
cr.elements[1].position = 1.0
cr.elements[1].color = (0.0090, 0.0260, 0.0700, 1.0)
bg.inputs["Strength"].default_value = 1.0

# ---------------- 星点 ----------------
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
so = sn.nodes.new("ShaderNodeOutputMaterial")
se = sn.nodes.new("ShaderNodeEmission")
se.inputs["Color"].default_value = (0.70, 0.86, 1.0, 1.0)
se.inputs["Strength"].default_value = 2.2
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
gin = N.new("NodeGroupInput"); gin.location = (-900, 0)
gout = N.new("NodeGroupOutput"); gout.location = (700, 0)
dist = N.new("GeometryNodeDistributePointsOnFaces")
dist.location = (-680, 0)
dist.distribute_method = 'RANDOM'
dist.inputs["Density"].default_value = 1.6
L.new(gin.outputs[0], dist.inputs["Mesh"])

rvec = N.new("FunctionNodeRandomValue"); rvec.location = (-680, -300)
rvec.data_type = 'FLOAT_VECTOR'
rvec.inputs["Min"].default_value = (-10.0, -10.0, -22.0)
rvec.inputs["Max"].default_value = (10.0, 10.0, 3.0)

setpos = N.new("GeometryNodeSetPosition"); setpos.location = (-380, 0)
L.new(dist.outputs["Points"], setpos.inputs["Geometry"])
L.new(rvec.outputs["Value"], setpos.inputs["Offset"])

rscale = N.new("FunctionNodeRandomValue"); rscale.location = (-680, -560)
rscale.data_type = 'FLOAT'
rscale.inputs["Min"].default_value = 0.030
rscale.inputs["Max"].default_value = 0.095

oi = N.new("GeometryNodeObjectInfo"); oi.location = (-380, -300)
oi.inputs["Object"].default_value = ico
oi.inputs["As Instance"].default_value = True

iop = N.new("GeometryNodeInstanceOnPoints"); iop.location = (100, 0)
L.new(setpos.outputs["Geometry"], iop.inputs["Points"])
L.new(oi.outputs["Geometry"], iop.inputs["Instance"])
L.new(rscale.outputs["Value"], iop.inputs["Scale"])
L.new(iop.outputs["Instances"], gout.inputs[0])

mod = stars_obj.modifiers.new("StarGN", 'NODES')
mod.node_group = gn

# ---------------- 柔光团（正面朝向相机，球状渐变） ----------------
def soft_glow(name, loc, scale, color, strength):
    m = bpy.data.meshes.new(name)
    b = bmesh.new()
    bmesh.ops.create_grid(b, x_segments=2, y_segments=2, size=1.0)
    b.to_mesh(m); b.free()
    o = bpy.data.objects.new(name, m)
    scn.collection.objects.link(o)
    o.location = loc
    o.scale = scale

    mat = bpy.data.materials.new(name + "M")
    mat.use_nodes = True
    mn = mat.node_tree
    for n in list(mn.nodes):
        mn.nodes.remove(n)
    outn = mn.nodes.new("ShaderNodeOutputMaterial"); outn.location = (400, 0)
    em = mn.nodes.new("ShaderNodeEmission"); em.location = (200, 60)
    tr = mn.nodes.new("ShaderNodeBsdfTransparent"); tr.location = (200, -120)
    mix = mn.nodes.new("ShaderNodeMixShader"); mix.location = (330, 0)
    gr = mn.nodes.new("ShaderNodeTexGradient"); gr.location = (-320, 0)
    gr.gradient_type = 'SPHERICAL'
    t2 = mn.nodes.new("ShaderNodeTexCoord"); t2.location = (-520, 0)
    rp = mn.nodes.new("ShaderNodeValToRGB"); rp.location = (-120, 0)
    mn.links.new(t2.outputs["Generated"], gr.inputs["Vector"])
    mn.links.new(gr.outputs["Fac"], rp.inputs["Fac"])
    rc = rp.color_ramp
    rc.elements[0].position = 0.0
    rc.elements[0].color = (0, 0, 0, 1)
    rc.elements[1].position = 1.0
    rc.elements[1].color = (1, 1, 1, 1)
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    mn.links.new(rp.outputs["Color"], mix.inputs[0])
    mn.links.new(tr.outputs["BSDF"], mix.inputs[1])
    mn.links.new(em.outputs["Emission"], mix.inputs[2])
    mn.links.new(mix.outputs["Shader"], outn.inputs["Surface"])
    try:
        mat.surface_render_method = 'BLENDED'
    except Exception:
        try:
            mat.blend_method = 'BLEND'
        except Exception:
            pass
    try:
        mat.use_transparent_shadow = True
    except Exception:
        pass
    o.data.materials.append(mat)
    return o

g1 = soft_glow("GlowA", (-7.5, 1.0, -9.0), (11.0, 5.0, 1.0), (0.10, 0.30, 0.85), 0.12)
g2 = soft_glow("GlowB", (8.0, -1.5, -11.0), (13.0, 6.0, 1.0), (0.22, 0.11, 0.55), 0.10)
g3 = soft_glow("GlowC", (0.0, 5.0, -15.0), (20.0, 10.0, 1.0), (0.05, 0.13, 0.40), 0.16)

# 缓慢漂移（无缝：正弦回到原点）
for ob, amp, phase in ((g1, 1.6, 0.0), (g2, 2.0, 2.1), (g3, 1.2, 4.2)):
    z0 = ob.location.z
    for f in range(1, N_FRAMES + 2, 24):
        t = (f - 1) / N_FRAMES * math.tau + phase
        ob.location.z = z0 + math.sin(t) * amp * 0.35
        ob.location.x += 0.0
        ob.keyframe_insert("location", frame=f)

# ---------------- 相机：极慢横向漂移 ----------------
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

# ---------------- 合成器：辉光 ----------------
comp_note = "ok"
try:
    cg = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
    cg.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    scn.compositing_node_group = cg
    rl = cg.nodes.new("CompositorNodeRLayers"); rl.location = (-500, 0)
    gl = cg.nodes.new("CompositorNodeGlare"); gl.location = (-200, 0)
    outp = cg.nodes.new("NodeGroupOutput"); outp.location = (150, 0)
    cg.links.new(rl.outputs["Image"], gl.inputs["Image"])
    cg.links.new(gl.outputs["Image"], outp.inputs[0])

    def try_menu(sock, vals):
        for v in vals:
            try:
                sock.default_value = v
                return v
            except Exception:
                continue
        return None
    comp_note = {
        "type": try_menu(gl.inputs["Type"], ["Fog Glow", "FOG_GLOW", "Bloom", "BLOOM"]),
        "quality": try_menu(gl.inputs["Quality"], ["High", "HIGH"]),
    }
    for k, v in (("Threshold", 0.85), ("Size", 0.62), ("Strength", 0.75), ("Smoothness", 0.35)):
        if k in gl.inputs:
            try:
                gl.inputs[k].default_value = v
            except Exception:
                pass
except Exception as e:
    comp_note = "failed: %s" % e

# ---------------- 预览 ----------------
info = {"engine": ENGINE, "comp": comp_note, "frames": []}
for f in (1, 64, 128):
    scn.frame_set(f)
    p = os.path.join(OUT, f"v2_{f:03d}.png")
    scn.render.filepath = p
    bpy.ops.render.render(write_still=True)
    info["frames"].append(os.path.basename(p))

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "annual_bg_v2.blend"))
print("DONE " + json.dumps(info, ensure_ascii=False))
