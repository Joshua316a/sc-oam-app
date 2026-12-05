import bpy
import os
import math
import subprocess

# Clean state
for obj in bpy.data.objects:
    obj.user_clear()
    bpy.data.objects.remove(obj)
for mat in bpy.data.materials:
    mat.user_clear()
    bpy.data.materials.remove(mat)
for tex in bpy.data.textures:
    tex.user_clear()
    bpy.data.textures.remove(tex)
for img in bpy.data.images:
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

# Add Camera with PROPER FOV and DISTANCE
# Sphere radius = 8
# For a 75° horizontal FOV, to see full sphere diameter 16:
# distance = radius / sin(FOV/2) = 8 / sin(37.5°) = 8 / 0.6088 = 13.14
# But we want some room, so use 20 units minimum
# Vertical FOV for 800x450 sensor: 2*atan(height/(2*focal_length))
# Default focal length = 35mm, sensor width = 32mm, sensor height = 18mm
# At distance 20, vertical field = 2*atan(18/(2*35)*20) ... actually Blender calc is different

# Add Camera
bpy.ops.object.camera_add(location=(0, -20, 0))
cam = bpy.context.active_object
cam.name = "Planet_Camera"
scene.camera = cam

# Set explicit 75° horizontal FOV (more natural)
cam.data.lens = 35  # standard lens
# To set FOV directly:
# cam.data.angle = math.radians(75)  # horizontal FOV

# Add Sun light
sun_data = bpy.data.lights.new(name="Sun", type='SUN')
sun_data.energy = 5.0
sun_obj = bpy.data.objects.new("SunObj", sun_data)
scene.collection.objects.link(sun_obj)
sun_obj.location = (5, -5, 5)

# Add Fill light
light_data = bpy.data.lights.new(name="FillLight", type='AREA')
light_data.energy = 200
light_obj = bpy.data.objects.new("FillLightObj", light_data)
scene.collection.objects.link(light_obj)
light_obj.location = (10, -10, 10)

# Load Nyx texture
texture_path = "/Users/colin/Development/sc-oam-app/web/public/blender-assets/nyx-i_albedo.png"
nx = bpy.data.images.load(texture_path)
print(f"Loaded texture: {nx.name}, size: {nx.size}")

# Planet material with equirectangular mapping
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

# UV Sphere radius 8, subdivision 4 for smoothness
bpy.ops.mesh.primitive_uv_sphere_add(radius=8, location=(0, 0, 0))
sphere = bpy.context.active_object
sphere.name = "Nyx_Planet"
sphere.data.shade_smooth()

subsurf = sphere.modifiers.new(name="Subdivision", type='SUBSURF')
subsurf.levels = 4
subsurf.render_levels = 4

if sphere.data.materials:
    sphere.data.materials[0] = mat
else:
    sphere.data.materials.append(mat)

# TEXT ANIMATION
text_body = "STAR CITIZEN ORG ASSET MANAGEMENT"
bpy.ops.object.text_add(location=(0, 0, 8))
text = bpy.context.active_object
text.name = "Scrolling_Text"
text.data.body = text_body
text.data.extrude = 0.1
text.data.resolution_u = 3
text.data.bevel_depth = 0.05
text.data.bevel_resolution = 8
tm = bpy.data.materials.new(name="TextMaterial")
tm.diffuse_color = (1, 1, 1, 1)
text.data.materials.append(tm)

# ANIMATION: Planet rotation + Text scrolling + Camera pull-back
# Key calculations:
# - Sphere radius = 8
# - Camera minimum distance = 20 (safely shows full sphere)
# - Camera maximum distance = 35 (wide view for opening shot)
# - Camera sweeps 180 degrees left-to-right
# - Text orbits at radius 8 (same as sphere)

for frame in range(scene.frame_start, scene.frame_end + 1):
    # Planet rotation: left-to-right full rotation
    angle = (frame / scene.frame_end) * math.pi * 2
    sphere.rotation_euler[2] = angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=2)
    
    # Text scrolling: right-to-left along equator
    progress = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start)
    lon_start = math.radians(170)
    lon_end = math.radians(-170)
    lon = lon_start + (lon_end - lon_start) * progress
    
    text_x = 8 * math.cos(lon)
    text_z = 8 * math.sin(lon)
    text.location = (text_x, 0, text_z)
    
    # Scale: dot -> legible -> dot
    if progress < 0.5:
        sp = progress * 2
        scale = 0.1 + (2.0 - 0.1) * sp * sp
    else:
        sp = (1 - progress) * 2
        scale = 2.0 - (2.0 - 0.1) * (1 - sp * sp)
    
    text.scale = (scale, scale, scale)
    text.keyframe_insert(data_path="location", frame=frame)
    text.keyframe_insert(data_path="scale", frame=frame)
    
    # CAMERA: Pull back from 20 to 35 over the animation
    # while sweeping 180 degrees left-to-right
    cam_progress = progress
    # Distance: 20 (start) -> 35 (end), eased
    cam_dist = 20 + 15 * cam_progress  # linear: 20 to 35
    # Angle: 0 (right side) -> pi (left side)
    cam_angle = cam_progress * math.pi
    
    # Position in arc: (x, -distance, z)
    cam.location = (cam_dist * math.sin(cam_angle), -cam_dist * math.cos(cam_angle), 0)
    # Always point at origin (sphere center)
    to_middle = (-cam.location.x, -cam.location.y, -cam.location.z)
    cam.rotation_euler = (math.pi/2, 0, math.atan2(to_middle[1], to_middle[0]) + math.pi/2)
    
    cam.keyframe_insert(data_path="location", frame=frame)
    cam.keyframe_insert(data_path="rotation_euler", frame=frame)

# RENDER PNG SEQUENCE
print("Rendering PNG sequence...")
for frame in range(scene.frame_start, scene.frame_end + 1):
    scene.frame_set(frame)
    scene.render.filepath = os.path.join("/tmp", f"logo_frame_{frame:03d}.png")
    bpy.ops.render.render(write_still=True)
    if 'Render Result' in bpy.data.images:
        rendered = bpy.data.images['Render Result']
        rendered.filepath = os.path.join("/tmp", f"logo_frame_{frame:03d}.png")
        rendered.save()

# CREATE VIDEO WITH FFMPEG
print("Creating video with FFMPEG...")
result = subprocess.run([
    'ffmpeg', '-framerate', '30',
    '-i', '/tmp/logo_frame_%03d.png',
    '-c:v', 'libx264',
    '-pix_fmt', 'yuv420p',
    '-y', '/tmp/logo_animation_final.mp4'
], capture_output=True, text=True)

if result.returncode == 0:
    print("Video created successfully!")
    print(f"Video size: {os.path.getsize('/tmp/logo_animation_final.mp4'):,} bytes")
else:
    print(f"FFmpeg error: {result.stderr[-500:]}")

print("Done! 180 frames rendered")
