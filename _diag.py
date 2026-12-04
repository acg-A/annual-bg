import bpy, bmesh, json, os

OUT = r"C:\Users\21087\Documents\deepseek-harness\default-workspace\annual-bg"
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.engine = 'BLENDER_EEVEE'
scn.render.resolution_x = 640
scn.render.resolution_y = 360
scn.render.image_settings.file_format = 'PNG'

world = bpy.data.worlds.new("W"); scn.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.004, 0.006, 0.016, 1)

ico_mesh = bpy.data.meshes.new("ico")
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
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
se.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
se.inputs["Strength"].default_value = 8.0
sn.links.new(se.outputs["Emission"], so.inputs["Surface"])
ico.data.materials.append(m_star)

plane = bpy.data.meshes.new("SF")
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=55.0)
bm.to_mesh(plane); bm.free()
stars_obj = bpy.data.objects.new("Stars", plane)
scn.collection.objects.link(stars_obj)

gn = bpy.data.node_groups.new("StarGN", 'GeometryNodeTree')
gn.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
gn.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
N = gn.nodes; L = gn.links
gin = N.new("NodeGroupInput"); gin.location = (-900, 0)
gout = N.new("NodeGroupOutput"); gout.location = (700, 0)
dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.location = (-680, 0)
dist.distribute_method = 'RANDOM'
dist.inputs["Density"].default_value = 1.6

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

cam_d = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_d)
scn.collection.objects.link(cam); scn.camera = cam
cam_d.lens = 42
cam.location = (0.0, 0.0, 11.0)
cam.rotation_euler = (0, 0, 0)

scn.render.filepath = os.path.join(OUT, "diag_stars.png")
bpy.ops.render.render(write_still=True)

# 统计实例数量
dg = bpy.context.evaluated_depsgraph_get()
ev = stars_obj.evaluated_get(dg)
me = ev.to_mesh()
info = {"verts": len(me.vertices), "polys": len(me.polygons)}
ev.to_mesh_clear()

# 也把源球单独渲一张，确认可见
ico.hide_render = False
ico.hide_viewport = False
stars_obj.hide_render = True
ico.location = (0, 0, 5)
ico.scale = (0.5, 0.5, 0.5)
scn.render.filepath = os.path.join(OUT, "diag_ico.png")
bpy.ops.render.render(write_still=True)

print("DIAG " + json.dumps(info))
