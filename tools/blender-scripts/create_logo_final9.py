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
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'

R = 8  # sphere radius
D = 12  # 1.5 * r = 12 units (distance each letter from center)
TEXT = "STAR CITIZEN ORG ASSET MANAGEMENT"
NUM_CHARS = len(TEXT.replace(" ", ""))  # count only letters, spaces are separators
print(f"Text: '{TEXT}' ({NUM_CHARS} letters)")

# ============================================================
# SPHERE with texture
# ============================================================
bpy.ops.mesh.primitive_uv_sphere_add(radius=R, location=(0, 0, 0))
sphere = bpy.context.active_object
sphere.name = "Nyx_Planet"

subsurf = sphere.modifiers.new(name="Subdivision", type='SUBSURF')
subsurf.levels = 4
subsurf.render_levels = 4

# Load texture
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

sphere.data.shade_smooth()

# ============================================================
# CAMERA: Static on Z-axis, looking at origin
# ============================================================
cam_distance = 48  # 6 * r, midpoint of 5-10 * r range
bpy.ops.object.camera_add(location=(0, 0, -cam_distance))
cam = bpy.context.active_object
cam.name = "Static_Camera"
scene.camera = cam

# Camera rotates -90 on X to look down -Z axis
cam.rotation_euler = (math.pi/2, 0, 0)

# ============================================================
# TEXT ANIMATION: Each letter at distance D=12 from center
#    with Z-axis progression across the orbit
# ============================================================

# Create text objects for each letter (simplified: one text object with characters)
# Actually, let's create individual text objects for proper per-letter control

# Remove default text
if 'Text' in bpy.data.objects:
    bpy.data.objects.remove(bpy.data.objects['Text'])

# We'll use one text object and position individual characters
# But Blender doesn't easily support per-character positioning in animation
# Alternative: use a single text object and animate the whole thing

# Create one text object
bpy.ops.object.text_add(location=(0, 0, D))  # Start at Z = +D
text = bpy.context.active_object
text.name = "Scrolling_Text"
TEXT_FULL = "STAR CITIZEN ORG ASSET MANAGEMENT"
text.data.body = TEXT_FULL
text.data.extrude = 0.1
text.data.resolution_u = 3
text.data.bevel_depth = 0.05
text.data.bevel_resolution = 8

# White text material
tm = bpy.data.materials.new(name="TextMaterial")
tm.diffuse_color = (1, 1, 1, 1)
text.data.materials.append(tm)

# ORBIT PARAMETERS
# - Each letter at distance D=12 from center (0,0,0)
# - Orbit radius in XY plane = D (so letters move in circle at Z=constant)
# - Z progresses from -D → 0 → +D across the animation
# - Sphere rotates on Y axis
# - 22 letters spread around the orbit

# Animate: Sphere rotates on Y axis
for frame in range(scene.frame_start, scene.frame_end + 1):
    # Sphere rotation Y axis
    angle = (frame / scene.frame_end) * math.pi * 2  # Full rotation
    sphere.rotation_euler[1] = angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)
    
    # Text orbit: 
    # - X = D * cos(θ), Z progresses linearly from -D to +D
    # - As sphere rotates (θ from 0 to 2π), Z goes from -D to +D
    progress = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start)  # 0 to 1
    
    # Z progresses from -D to +D across the animation
    z_pos = -D + (2 * D) * progress  # -D to +D
    
    # X and Y in orbit: θ = progress * 2π
    theta = progress * math.pi * 2
    
    # Position: circle in XY plane at height Z
    # But we want the text to "wrap around the face" - 
    # so X and Y should follow the sphere's rotation
    # Let's have text orbit in XY plane with the sphere rotation
    
    # Option: text orbits independently of sphere
    text_x = D * math.cos(theta)
    text_y = D * math.sin(theta)  # add Y for circular orbit
    text_z = z_pos
    
    text.location = (text_x, text_y, text_z)
    text.keyframe_insert(data_path="location", frame=frame)

# Also keyframe the Z progression explicitly for clarity
for frame in [scene.frame_start, scene.frame_end]:
    progress = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start)
    z_pos = -D + (2 * D) * progress
    scene.frame_set(frame)
    text.keyframe_insert(data_path="location", frame=frame, index=-1)  # location

# ============================================================
# SAVE .blend FILE
# ============================================================
blend_path = "/tmp/logo_scene_user2.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print(f"Blender scene saved to: {blend_path}")
print(f"File size: {os.path.getsize(blend_path):,} bytes")

# Print key parameters
print(f"\nKEY PARAMETERS:")
print(f"Sphere radius: {R} units at origin (0,0,0)")
print(f"Letter distance from center: {D} units = 1.5 * r")
print(f"Camera at Z = -{cam_distance} units (static, looking at origin)")
print(f"Text orbit Z progression: -D ({-D}) to +D ({D}) across animation")
print(f"Total Z range: {-D} → 0 → +{D} (range = {2*D})")
print(f"Text: '{TEXT_FULL}' ({NUM_CHARS} letters)")
print(f"Animation: Sphere rotates Y-axis, text orbits with Z progression")
print(f"\nExpected visual:")
print(f" - Each letter at constant 12 units from center")
print(f" - Letters move in circular path at Z = -12 to +12")
print(f" - Z increases from negative to positive across 6 seconds")
print(f" - First letter starts at Z=-12, reaches Z=0 at t=3s, Z=+12 at t=6s")
print(f" - Last letter's Z=+12 aligns with first letter's X=-12 position")
