import bpy
import math


def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for block in bpy.data.meshes:
        bpy.data.meshes.remove(block)
    for block in bpy.data.materials:
        bpy.data.materials.remove(block)
    for block in bpy.data.cameras:
        bpy.data.cameras.remove(block)
    for block in bpy.data.lights:
        bpy.data.lights.remove(block)
    for block in bpy.data.worlds:
        bpy.data.worlds.remove(block)


def make_material(name, color, metallic=0.2, roughness=0.35):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def make_bar(name, z, width, height, depth, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (width, depth, height)
    bpy.ops.object.transform_apply(scale=True)
    if mat:
        obj.data.materials.append(mat)
    return obj


def make_semicircle(name, base_z, radius, depth, mat=None):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=radius, depth=depth, vertices=64, location=(0, 0, base_z)
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler.x = math.pi / 2
    bpy.ops.object.transform_apply(rotation=True)

    cut_size = radius * 4
    bpy.ops.mesh.primitive_cube_add(
        size=cut_size, location=(0, 0, base_z - cut_size / 2)
    )
    cutter = bpy.context.active_object

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    mod = obj.modifiers.new("HalfCut", 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    bpy.ops.object.modifier_apply(modifier="HalfCut")
    bpy.data.objects.remove(cutter, do_unlink=True)

    if mat:
        obj.data.materials.append(mat)
    return obj


def boolean_diff(target, cutter):
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    mod = target.modifiers.new("BoolDiff", 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    bpy.ops.object.modifier_apply(modifier="BoolDiff")
    target.select_set(False)


def apply_bevel(obj, width=0.012, segs=2):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    mod = obj.modifiers.new("Bevel", 'BEVEL')
    mod.width = width
    mod.segments = segs
    mod.limit_method = 'ANGLE'
    bpy.ops.object.modifier_apply(modifier="Bevel")
    obj.select_set(False)


def main():
    clear_scene()

    orange = make_material("Logo_Orange", (1.0, 0.4, 0.0, 1.0), 0.2, 0.35)

    D = 0.2

    t_top = make_bar("Thick_Top", 1.55, 4.0, 0.50, D, orange)
    tn_1 = make_bar("Thin_1", 0.90, 3.4, 0.22, D, orange)
    tn_2 = make_bar("Thin_2", 0.50, 3.4, 0.22, D, orange)
    tn_3 = make_bar("Thin_3", -0.50, 3.4, 0.22, D, orange)
    t_bot = make_bar("Thick_Bot", -1.20, 4.0, 0.70, D, orange)

    sc = make_semicircle("Semicircle", 0.0, 1.0, D, orange)

    cutter = make_semicircle("_Cutter", -0.01, 1.02, D * 2.5)
    boolean_diff(tn_2, cutter)
    boolean_diff(tn_1, cutter)
    bpy.data.objects.remove(cutter, do_unlink=True)

    parts = [t_top, tn_1, tn_2, tn_3, t_bot, sc]
    for p in parts:
        apply_bevel(p)

    y_offsets = [0.0, 0.04, 0.08, 0.08, 0.0, 0.12]
    for p, yo in zip(parts, y_offsets):
        p.location.y = yo

    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg_node = world.node_tree.nodes["Background"]
    bg_node.inputs["Color"].default_value = (0.02, 0.02, 0.02, 1.0)
    bg_node.inputs["Strength"].default_value = 1.0

    bpy.ops.mesh.primitive_plane_add(size=25, location=(0, 0, -2.5))
    floor = bpy.context.active_object
    floor.name = "Shadow_Floor"
    floor_mat = make_material("Floor_Dark", (0.02, 0.02, 0.02, 1.0), 0.0, 0.3)
    floor.data.materials.append(floor_mat)

    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 2, 0))
    wall = bpy.context.active_object
    wall.name = "Shadow_Wall"
    wall.rotation_euler.x = math.pi / 2
    bpy.ops.object.transform_apply(rotation=True)
    wall_mat = make_material("Wall_Dark", (0.03, 0.03, 0.03, 1.0), 0.0, 0.9)
    wall.data.materials.append(wall_mat)

    bpy.ops.object.light_add(type='AREA', location=(3, -3, 4))
    key = bpy.context.active_object
    key.name = "Key_Light"
    key.data.energy = 400
    key.data.size = 3
    key.rotation_euler = (math.radians(50), math.radians(10), math.radians(30))

    bpy.ops.object.light_add(type='AREA', location=(-3, -4, 1))
    fill = bpy.context.active_object
    fill.name = "Fill_Light"
    fill.data.energy = 100
    fill.data.size = 5
    fill.rotation_euler = (math.radians(70), 0, math.radians(-40))

    bpy.ops.object.light_add(type='AREA', location=(0, 4, 2))
    rim = bpy.context.active_object
    rim.name = "Rim_Light"
    rim.data.energy = 250
    rim.data.size = 6
    rim.rotation_euler = (math.radians(-60), 0, 0)

    bpy.ops.object.camera_add(location=(0, -8, 0.3))
    cam = bpy.context.active_object
    cam.name = "Logo_Camera"
    cam.rotation_euler = (math.radians(87), 0, 0)
    cam.data.lens = 85
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 256
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080


main()
