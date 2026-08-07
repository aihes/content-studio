import math
import os
import shutil
import subprocess
import sys

USAGE = "blender -b --python render_seed3d_preview.py -- SOURCE_GLB PREVIEW_DIR NAME"
if "--help" in sys.argv or "-h" in sys.argv:
    print(f"Usage: {USAGE}")
    print("Render a lit Seed3D turntable, contact sheet, and front/side/back keyframes.")
    raise SystemExit(0)

import bpy
from mathutils import Vector


args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
if len(args) < 3:
    raise SystemExit(f"Usage: {USAGE}")

source, preview_dir, name = args[0], args[1], args[2]
frames_dir = os.path.join(preview_dir, "_frames")
keyframes_dir = os.path.join(preview_dir, "keyframes")
os.makedirs(frames_dir, exist_ok=True)
os.makedirs(keyframes_dir, exist_ok=True)


def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def material(name, color, roughness=0.8):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def area_light(name, location, energy, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.shape, data.size, data.color = energy, "DISK", size, color
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    look_at(obj, (0, 0, 0.9))


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
if not meshes:
    raise RuntimeError("Preview source contains no mesh")

root = bpy.data.objects.new("Turntable", None)
bpy.context.collection.objects.link(root)
for obj in list(bpy.context.scene.objects):
    if obj.type in {"MESH", "EMPTY"} and obj != root and obj.parent is None:
        obj.parent = root

bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.015))
ground = bpy.context.object
ground.data.materials.append(material("Preview Ground", (0.075, 0.105, 0.095), 0.9))

world = bpy.data.worlds.new("Preview World")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.025, 0.04, 0.038, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
bpy.context.scene.world = world

camera_data = bpy.data.cameras.new("Camera")
camera_data.lens = 55
camera = bpy.data.objects.new("Camera", camera_data)
bpy.context.collection.objects.link(camera)
camera.location = (3.6, -5.2, 2.6)
look_at(camera, (0, 0, 0.9))
bpy.context.scene.camera = camera

area_light("Key", (3.5, -4.0, 5.2), 950, 4.0, (1.0, 0.82, 0.66))
area_light("Fill", (-3.8, -2.0, 3.4), 650, 3.5, (0.42, 0.78, 1.0))
area_light("Rim", (0.5, 3.8, 4.4), 1100, 3.0, (0.25, 0.85, 1.0))

scene = bpy.context.scene
engine_items = {item.identifier for item in scene.bl_rna.properties["render"].fixed_type.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engine_items else "BLENDER_EEVEE"
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, 48
if hasattr(scene.eevee, "taa_render_samples"):
    scene.eevee.taa_render_samples = 16
scene.view_settings.look = "AgX - Medium High Contrast"

root.rotation_mode = "XYZ"
root.rotation_euler = (0, 0, 0)
root.keyframe_insert(data_path="rotation_euler", frame=1)
root.rotation_euler = (0, 0, math.tau)
root.keyframe_insert(data_path="rotation_euler", frame=48)

scene.render.filepath = os.path.join(frames_dir, "frame_")
bpy.ops.render.render(animation=True)

ffmpeg = shutil.which("ffmpeg")
if not ffmpeg:
    raise RuntimeError("ffmpeg is required for preview packaging")
turntable = os.path.join(preview_dir, f"{name}-turntable.mp4")
contact = os.path.join(preview_dir, f"{name}-contact-sheet.png")
pattern = os.path.join(frames_dir, "frame_%04d.png")
subprocess.run([ffmpeg, "-loglevel", "error", "-framerate", "24", "-i", pattern, "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", turntable, "-y"], check=True)
select = "select='eq(n,0)+eq(n,6)+eq(n,12)+eq(n,18)+eq(n,24)+eq(n,30)+eq(n,36)+eq(n,42)',scale=320:320,tile=4x2:padding=6:margin=6"
subprocess.run([ffmpeg, "-loglevel", "error", "-framerate", "24", "-i", pattern, "-vf", select, "-frames:v", "1", contact, "-y"], check=True)

for label, number in (("front", 1), ("right", 13), ("back", 25), ("left", 37)):
    source_frame = os.path.join(frames_dir, f"frame_{number:04d}.png")
    shutil.copy2(source_frame, os.path.join(keyframes_dir, f"{name}-{label}.png"))

shutil.rmtree(frames_dir)
print(f"TURNTABLE={turntable}")
print(f"CONTACT_SHEET={contact}")
print(f"KEYFRAMES={keyframes_dir}")
print(f"MESH_COUNT={len(meshes)}")
