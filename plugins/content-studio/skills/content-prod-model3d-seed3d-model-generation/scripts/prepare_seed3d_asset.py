import json
import os
import sys

USAGE = "blender -b --python prepare_seed3d_asset.py -- SOURCE_GLB OUTPUT_DIR NAME HEIGHT"
if "--help" in sys.argv or "-h" in sys.argv:
    print(f"Usage: {USAGE}")
    print("Import a Seed3D GLB, normalize it to a target height, pack textures, and export Blender-ready assets.")
    raise SystemExit(0)

import bpy
from mathutils import Vector


args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
if len(args) < 4:
    raise SystemExit(f"Usage: {USAGE}")

source, output_dir, name, target_height = args[0], args[1], args[2], float(args[3])
os.makedirs(output_dir, exist_ok=True)
blend_path = os.path.join(output_dir, f"{name}-ready.blend")
glb_path = os.path.join(output_dir, f"{name}-compatible.glb")
info_path = os.path.join(output_dir, f"{name}-asset-info.json")


def bounds(objects):
    points = [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]
    low = Vector(tuple(min(point[axis] for point in points) for axis in range(3)))
    high = Vector(tuple(max(point[axis] for point in points) for axis in range(3)))
    return low, high


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
if not meshes:
    raise RuntimeError("Seed3D GLB contains no mesh")

low, high = bounds(meshes)
source_height = high.z - low.z
scale = target_height / max(source_height, 0.0001)
root = bpy.data.objects.new(name, None)
bpy.context.collection.objects.link(root)
for index, obj in enumerate(meshes):
    obj.name = f"{name}-mesh-{index:03d}"
    obj.parent = root

root.scale = (scale, scale, scale)
root.location = (-(low.x + high.x) * 0.5 * scale, -(low.y + high.y) * 0.5 * scale, -low.z * scale)
bpy.context.view_layer.update()
bpy.context.scene.unit_settings.system = "METRIC"
bpy.context.scene.unit_settings.length_unit = "METERS"
bpy.context.scene.unit_settings.scale_length = 1.0

images = [image for image in bpy.data.images if image.source == "FILE"]
missing_images = [image.filepath for image in images if image.filepath and not os.path.exists(bpy.path.abspath(image.filepath))]
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
bpy.ops.export_scene.gltf(
    filepath=glb_path,
    export_format="GLB",
    export_materials="EXPORT",
    export_image_format="AUTO",
    export_texcoords=True,
    export_normals=True,
    export_yup=True,
    export_apply=True,
)

info = {
    "source": source,
    "mesh_count": len(meshes),
    "material_count": len(bpy.data.materials),
    "image_count": len(bpy.data.images),
    "missing_images": missing_images,
    "source_height": source_height,
    "target_height": target_height,
    "blend_path": blend_path,
    "compatible_glb_path": glb_path,
}
with open(info_path, "w", encoding="utf-8") as file:
    json.dump(info, file, ensure_ascii=False, indent=2)

print(f"BLEND={blend_path}")
print(f"GLB={glb_path}")
print(f"MESH_COUNT={len(meshes)}")
print(f"MATERIAL_COUNT={len(bpy.data.materials)}")
print(f"IMAGE_COUNT={len(bpy.data.images)}")
print(f"TARGET_HEIGHT={target_height}")
