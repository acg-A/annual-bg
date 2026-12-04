import bpy, json
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
out = {}
try:
    cg = bpy.data.node_groups.new("C", "CompositorNodeTree")
    cg.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    scn.compositing_node_group = cg
    gl = cg.nodes.new("CompositorNodeGlare")
    out["node_type"] = gl.bl_idname
    out["inputs"] = [(i.name, i.bl_idname, getattr(i, "default_value", None) if not hasattr(getattr(i, "default_value", None), "__len__") else "vec") for i in gl.inputs]
    out["props"] = [p for p in dir(gl) if not p.startswith("_") and p not in ("bl_idname","bl_label","bl_description","bl_icon","bl_static_type","bl_width_default","bl_width_min","bl_width_max","bl_height_default","bl_height_min","bl_height_max")]
    out["rna"] = [p.identifier for p in gl.bl_rna.properties]
except Exception as e:
    out["error"] = str(e)
print("PROBE " + json.dumps(out, ensure_ascii=False, default=str))
