#!/usr/bin/env python3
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
scene.render.engine = 'CYCLES'

# ============================================================
# WORLD: Deep space background
# ============================================================
world = scene.world
world.use_nodes = True
wn = world.node_tree.nodes

for n in wn:
    if n.type == 'BACKGROUND':
        n.inputs['Color'].default_value = (0.0, 0.0, 0.01, 1.0)  # Deep space
        n.inputs['Strength'].default_value = 1.0

# ============================================================
# CAMERA: L1 Observatory view - positioned at Z=-80 looking toward origin
# ============================================================
CAM_DIST = 80
bpy.ops.object.camera_add(location=(0, 0, -CAM_DIST))
cam = bpy.context.active_object
cam.name = "L1_Camera"
scene.camera = cam
cam.rotation_euler = (math.pi, 0, 0)  # Look toward +Z (origin)
cam.data.clip_start = 1.0
cam.data.clip_end = 200.0

# ============================================================
# SPHERE (Planet Nyx I) with texture
# ============================================================
R = 12  # Sphere radius
bpy.ops.mesh.primitive_uv_sphere_add(radius=R, location=(0, 0, 0))
sphere = bpy.context.active_object
sphere.name = "Nyx_I"

subsurf = sphere.modifiers.new(name="Subdivision", type='SUBSURF')
subsurf.levels = 4
subsurf.render_levels = 4

# ============================================================
# LOAD TEXTURE (Nyx albedo) and PACK into .blend
# ============================================================
texture_path = "/Users/colin/Development/sc-oam-app/tools/blender-assets/nyx-i_albedo.png"
nx = bpy.data.images.load(texture_path)
nx.colorspace_settings.name = 'Non-Color'
nx.pack()  # Pack into .blend file
print(f"Texture loaded and packed, size: {nx.size}")

# Create material with proper node setup
mat = bpy.data.materials.new(name="PlanetMaterial")
mat.use_nodes = True
ns = mat.node_tree.nodes
links = mat.node_tree.links
ns.clear()

tc = ns.new(type='ShaderNodeTexCoord')
tc.name = "TexCoord"
tc.location = (-800, 0)

mp = ns.new(type='ShaderNodeMapping')
mp.name = "Mapping"
mp.location = (-600, 0)

tx = ns.new(type='ShaderNodeTexImage')
tx.name = "TextureImage"
tx.location = (-200, 0)
tx.image = nx

bsdf = ns.new(type='ShaderNodeBsdfPrincipled')
bsdf.name = "Principled BSDF"
bsdf.location = (200, 0)
bsdf.inputs['Base Color'].default_value = (1.0, 1.0, 1.0, 1.0)
bsdf.inputs['Roughness'].default_value = 0.3
bsdf.inputs['Metallic'].default_value = 0.0

output = ns.new(type='ShaderNodeOutputMaterial')
output.name = "Material Output"
output.location = (600, 0)

links.new(tc.outputs['UV'], mp.inputs['Vector'])
links.new(mp.outputs['Vector'], tx.inputs['Vector'])
links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

if sphere.data.materials:
    sphere.data.materials[0] = mat
else:
    sphere.data.materials.append(mat)

sphere.data.shade_smooth()
print(f"Sphere radius: {R}, texture applied via nodes")

# ============================================================
# LIGHTING: Sun positioned behind and offset from camera
# ============================================================
# Camera at Z=-CAM_DIST looking toward origin (+Z direction)
# "Behind the camera" means Z < -CAM_DIST (further from origin)
# "Offset" means not directly behind but at an angle from camera center
#
# Sun positioned behind camera at Z=-100 with XY offset (-40, -30)
# This creates side-lighting from behind viewer, giving strong
# day/night contrast as planet rotates

SUN_DIST_BEHIND = CAM_DIST + 20  # 100 - behind camera
SUN_X_OFFSET = -40
SUN_Y_OFFSET = -30
SUN_Z = -SUN_DIST_BEHIND

sun = bpy.data.lights.new("Sun", 'SUN')
sun.energy = 50.0  # Bright for strong day/night contrast
sun.color = (1.0, 0.95, 0.85)  # Warm daylight
sun_obj = bpy.data.objects.new("Sun", sun)
sun_obj.location = (SUN_X_OFFSET, SUN_Y_OFFSET, SUN_Z)

# Point sun at origin (0,0,0)
# Direction from sun to origin: (0 - SUN_X_OFFSET, 0 - SUN_Y_OFFSET, 0 - SUN_Z)
# = (40, 30, 100)
# Use track-to constraint to point at origin
bpy.ops.object.empty_add(location=(0, 0, 0))
track_target = bpy.context.active_object
track_target.name = "Sun_Target"
sun_obj.constraints.new(type='TRACK_TO')
sun_obj.constraints["Track To"].target = track_target
sun_obj.constraints["Track To"].track_axis = 'TRACK_NEGATIVE_Z'
sun_obj.constraints["Track To"].up_axis = 'UP_Y'
scene.collection.objects.link(sun_obj)

# Fill light - positioned opposite the sun, on the camera side
fill = bpy.data.lights.new("Fill", 'AREA')
fill.energy = 80.0
fill.color = (0.4, 0.5, 0.7)
fill.size = 80
fill_obj = bpy.data.objects.new("Fill", fill)
# Fill on opposite side from sun, but closer to camera plane
fill_obj.location = (-SUN_X_OFFSET * 0.5, -SUN_Y_OFFSET * 0.5, -40)
fill_target = bpy.data.objects.new("Fill_Target", None)
fill_target.location = (0, 0, 0)
scene.collection.objects.link(fill_target)
fill_obj.constraints.new(type='TRACK_TO')
fill_obj.constraints["Track To"].target = fill_target
fill_obj.constraints["Track To"].track_axis = 'TRACK_NEGATIVE_Z'
fill_obj.constraints["Track To"].up_axis = 'UP_Y'
scene.collection.objects.link(fill_obj)

# ============================================================
# ANIMATION: Sphere Y-axis rotation (3 rotations over 6 seconds)
# ============================================================
sphere_rot_speed = (2 * math.pi * 3) / (scene.frame_end - scene.frame_start)  # rad/frame

for frame in range(scene.frame_start, scene.frame_end + 1):
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    sphere.rotation_euler[1] = sphere_angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

for frame in [scene.frame_start, scene.frame_end]:
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    scene.frame_set(frame)
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

# ============================================================
# SAVE .blend FILE
# ============================================================
blend_path = "/tmp/logo_final_v11.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("Saved: " + blend_path)
print("File size: " + str(os.path.getsize(blend_path)) + " bytes")
print(f"Camera at Z=-{CAM_DIST}, Sun behind at Z={SUN_Z} offset ({SUN_X_OFFSET}, {SUN_Y_OFFSET})")

# ============================================================
# RENDER ALL FRAMES
# ============================================================
print("\nRendering all 180 frames...")
for i in range(1, 181):
    scene.frame_set(i)
    scene.render.filepath = f"/tmp/frame_v11_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
    if i % 30 == 0:
        print(f"  {i}/180 frames rendered")

print("\nDone!")