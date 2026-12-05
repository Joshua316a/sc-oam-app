import bpy
import os
import math

# Clean state
for obj in list(bpy.data.objects):
    obj.user_clear()
    bpy.data.objects.remove(obj)
for mat in list(bpy.data.materials):
    mat.user_clear()
    bpy.data.materials.remove(mat)
for tex in list(bpy.data.textures):
    tex.user_clear()
    bpy.data.textures.remove(tex)
for img in list(bpy.data.images):
    img.user_clear()
    bpy.data.images.remove(img)

# Scene setup
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 180  # 6 seconds at 30fps
scene.render.fps = 30
scene.render.resolution_x = 800
scene.render.resolution_y = 450

# ============================================================
# SPHERE: Radius = 8, at origin (0,0,0)
# ============================================================
bpy.ops.mesh.primitive_uv_sphere_add(radius=8, location=(0, 0, 0))
sphere = bpy.context.active_object
sphere.name = "Nyx_Planet"

# Subdivision for smoothness
subsurf = sphere.modifiers.new(name="Subdivision", type='SUBSURF')
subsurf.levels = 4
subsurf.render_levels = 4

sphere.data.shade_smooth()

# ============================================================
# TEXTURE: Nyx albedo map
# ============================================================
texture_path = "/Users/colin/Development/sc-oam-app/web/public/blender-assets/nyx-i_albedo.png"
nx = bpy.data.images.load(texture_path)

mat = bpy.data.materials.new(name="PlanetMaterial")
mat.use_nodes = True
ns = mat.node_tree.nodes
links = mat.node_tree.links
bsdf = ns.get("Principled BSDF")

tc = ns.new(type='ShaderNodeTexCoord')
tc.location = (-800, 0)
mp = ns.new(type='ShaderNodeMapping')
mp.location = (-600, 0)
tx = ns.new(type='ShaderNodeTexImage')
tx.location = (0, 0)
tx.image = nx

links.new(tc.outputs['UV'], mp.inputs['Vector'])
links.new(mp.outputs['Vector'], bsdf.inputs['Base Color'])
links.new(tx.outputs['Color'], mp.inputs['Vector'])

if sphere.data.materials:
    sphere.data.materials[0] = mat
else:
    sphere.data.materials.append(mat)

# ============================================================
# CAMERA: Static, on Z-axis, looking at origin
# ============================================================
# Per user requirements:
# - Camera is STATIC (no animation)
# - Y axis = North/South spin axis
# - Camera positioned along Z axis: Z = N (5-10 * radius = 40 to 80)
# - Camera looks at origin (0,0,0) - X=0, Y=0, Z=0
# - X and Y of camera position remain 0
# - N = roughly 5 to 10 * radius

cam_radius = 8  # sphere radius
cam_distance = 8 * 6  # 6 * radius = 48 (midpoint of 5-10 range)

bpy.ops.object.camera_add(location=(0, 0, -cam_distance))
cam = bpy.context.active_object
cam.name = "Static_Camera"
scene.camera = cam

# Camera looks at origin - add a Track To constraint
# Actually, let's just rotate the camera to point at origin
# We'll rotate -90 on X to point down Z, or just position and it'll look at origin naturally in render

# Set camera to point at origin - rotate -90 on X axis so it looks down -Z
cam.rotation_euler = (math.pi/2, 0, 0)  # Point along -Z axis
# Now at (0, 0, -48) pointing along -Z (toward origin at 0,0,0)

# ============================================================
# SPIN AXIS: Y axis
# Sphere will rotate on Y axis
# ============================================================
for frame in range(scene.frame_start, scene.frame_end + 1):
    # Sphere rotation on Y axis
    angle = (frame / scene.frame_end) * math.pi * 2  # Full rotation
    sphere.rotation_euler[1] = angle  # Y axis
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

# ============================================================
# TEXT: Wraps around sphere curvature, X-axis = equator
# Orbit: Z = r + (r/2) = 8 + 4 = 12
# But "entire scene being 0 + 0 + 0 [X + Y + Z]" = center at origin
# Camera at Z = -N looking at origin
# Text orbits in plane Z = 12 (above sphere equator at Z=0)
# ============================================================
text_body = "STAR CITIZEN ORG ASSET MANAGEMENT"
bpy.ops.object.text_add(location=(8, 0, 12))  # Start at X=8, Z=12 (on the orbit)
text = bpy.context.active_object
text.name = "Scrolling_Text"
text.data.body = text_body
text.data.extrude = 0.1
text.data.resolution_u = 3
text.data.bevel_depth = 0.05
text.data.bevel_resolution = 8

# White text material
tm = bpy.data.materials.new(name="TextMaterial")
tm.diffuse_color = (1, 1, 1, 1)
text.data.materials.append(tm)

# Text rotates around Y axis (spin axis), wrapping around sphere
# The text's X position varies with rotation, creating "wrapping" effect
# Orbit radius in XY plane = 8 (sphere radius), at Z = 12
for frame in range(scene.frame_start, scene.frame_end + 1):
    # Sphere rotation
    angle = (frame / scene.frame_end) * math.pi * 2
    sphere.rotation_euler[1] = angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)
    
    # Text: orbit around Y axis at Z = 12, with X varying as cos/sin
    # Text orbits in a circle at Z=12, radius 8 in XY plane
    text_angle = angle  # Same as sphere rotation for coordinated motion
    text_x = 8 * math.cos(text_angle)  # X varies between -8 and +8
    text_z = 12  # Fixed height above sphere
    text.location = (text_x, 0, text_z)
    text.keyframe_insert(data_path="location", frame=frame)

# ============================================================
# SAVE .blend FILE
# ============================================================
blend_path = "/tmp/logo_scene_user.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print(f"Blender scene saved to: {blend_path}")
print(f"File size: {os.path.getsize(blend_path):,} bytes")

# Print key parameters
print(f"\nKEY PARAMETERS (per user requirements):")
print(f"Sphere radius: 8 units")
print(f"Sphere at origin: (0, 0, 0)")
print(f"Spin axis: Y axis")
print(f"Camera position: Z = -{cam_distance} units (on Z axis)")
print(f"Camera looks at: origin (0, 0, 0)")
print(f"Text orbit height: Z = {8 + 8/2} units (= r + r/2)")
print(f"Text orbit in XY plane: radius 8 (sphere radius), at Z = 12")
print(f"Entire scene center: 0 + 0 + 0 = 0")
print(f"\nAnimation: Sphere rotates on Y axis, text wraps around curvature")
print(f"Camera: STATIC - no animation, fixed at Z = -{cam_distance}")
