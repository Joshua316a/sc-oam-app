# Blender Logo Animation Pipeline — Sc-OAM App

## Overview

This directory contains the Blender scripts and assets used to generate the animated logo for the Star Citizen ORG Asset Management (Sc-OAM) web application. The animation depicts a textured planet (Nyx I) rotating on its Y-axis with a Day/Night terminator, viewed from an L1 Observatory position.

## Architecture

### Directory Structure

```
tools/
├── blender-scripts/          # All Blender Python scripts (iterative versions)
│   ├── create_logo_final_v*.py  # Blender render scripts (v1-v23)
│   └── README.md              # This file
└── blender-assets/            # Blender intermediate files (NOT deployed to container)
    ├── nyx-i_albedo.png       # Planet texture input (18MB)
    ├── logo_scene_user2.blend # Latest .blend file
    └── frame_final_0001.png   # Render test frame
```

### Deployment Path (Container Assets Only)

```
web/public/assets/
├── logo_animation.mp4         # Final rendered video (deployed to Nginx, served at /assets/)
└── favicon.ico                # Site favicon
```

**Rule**: Only final MP4 output files are deployed to the container. Blender scripts (`.py`), `.blend` files, and input textures (`.png`) stay in `tools/` and are never copied to the Docker container.

---

## Script Versions

| Version | Date | Status | Key Changes |
|---------|------|--------|-------------|
| v1-v18 | Various | Obsolete | Early iterations with bugs (grayscale texture, 50/50 terminator, static cube only, etc.) |
| v19 | Nov 21 | Obsolete | Full color restored, but day side too bright (max 255) |
| v20 | Nov 21 | Obsolete | Added ColorRamp contrast boost, but broke color (grayscale again) |
| v21 | Nov 21 | Obsolete | Full 30-second seamless loop, ColorRamp + Gamma contrast |
| v22 | Nov 22 | Obsolete | Fixed grayscale bug (direct color connection), 30s loop |
| **v22** | **Nov 22** | **ACTIVE** | Sun energy reduced to 8, Base Color to 0.8 — day side darker, less blown-out highlights |

## How to Generate a New Animation

### Prerequisites
- Blender 5.2+ installed
- `nyx-i_albedo.png` texture in `tools/blender-assets/`
- Python with `bpy` module (bundled with Blender)

### Steps

1. **Edit the script** (`create_logo_final_v23.py` or copy to a new version):
   - Adjust `SUN_ENERGY` for day/night brightness
   - Adjust `FILL_ENERGY` for dusk/dawn fill
   - Adjust sun position/rotation for terminator placement
   - Adjust sphere rotation speed for walk pace vs fast spin
   - Adjust texture Base Color for overall tint/brightness

2. **Run the script**:
   ```bash
   /Applications/Blender.app/Contents/MacOS/blender \
     --background --python tools/blender-scripts/create_logo_final_v23.py
   ```

3. **Rendered frames** go to `/tmp/frame_v23_####.png`

4. **Create video**:
   ```bash
   ffmpeg -framerate 30 -i /tmp/frame_v23_%04d.png \
     -c:v libx264 -pix_fmt yuv420p \
     logo_animation.mp4
   ```

5. **Deploy to container**:
   ```bash
   cp logo_animation.mp4 web/public/assets/
   docker cp logo_animation.mp4 sc-oam-app-qa-frontend-1:/usr/share/nginx/html/assets/
   ```

6. **Rebuild frontend** if web code changed:
   ```bash
   cd web && npm run build && npm run postbuild
   ```

---

## Material Node Setup

```
TexCoord (UV) → Mapping → TextureImage(Color) → BSDF(Base Color) → Material Output
```

**Key: TextureImage.Color connects DIRECTLY to BSDF.Base Color.** Do NOT insert a ColorRamp or ValToRGB node between them — that converts RGBA to luminance and produces grayscale.

### Contrast Control
- Adjust texture image colors externally (Photoshop/GIMP) before loading
- Adjust material Base Color tint (e.g., 0.8, 0.8, 0.8 = darker overall)
- Adjust sun energy (higher = brighter day side, lower = darker)

---

## Lighting Setup

| Light | Type | Energy | Position | Purpose |
|-------|------|--------|----------|---------|
| Sun | SUN | 8 | (70, 0, 0) | Primary daylight from viewer's right |
| Fill | AREA | 6 | (-70, 0, 0) | Subtle dusk/dawn on viewer's left |

**Terminator Control**: The sun rotation angle determines how much of the visible disk is in night:
- `rotation_euler = (0, π/2, 0)` — Pure side-lighting → ~50% night
- `rotation_euler = (0, π/2 + 0.35, 0)` — Front-right → ~13% night (current)
- `rotation_euler = (0, π, 0)` — Directly behind camera → ~0% night (fully lit)

---

## Animation Parameters

| Parameter | Value | Effect |
|-----------|-------|--------|
| Duration | 30 seconds (900 frames @ 30fps) | Full rotation for seamless loop |
| Sphere rotation | 2π radians over 900 frames | 1 turn per 30s (walking pace) |
| Frame 1 == Frame 900 | Yes | Seamless loop when played |
| Sphere radius | 12 units | Scaled to fill camera view |
| Camera distance | Z=-80 | L1 Observatory view |
| Camera rotation | (π, 0, 0) | Looks toward origin (+Z) |

---

## Web Integration

### MainCanvas.tsx Changes
- Video source: `/assets/logo_animation.mp4`
- Video attributes: `autoPlay`, `muted`, `loop`
- Max width: 800px with border radius 8px
- Text overlay below video: "System: NYX" / "Planet: Nyx I"

### SidebarPanel.tsx Changes
- Sidebar positioned at `top: 55` (below header at 48px)
- Sidebar floats above canvas (outside `<main>` element)
- Does not scroll with canvas content

### Post-Build Verification
Runs automatically after `npm run build`:
- ThreeCanvas must be absent (deprecated code removed)
- `Pp` / LogoCanvas must be present (2 references)
- `video` must be present (branding)
- `muted` must be present (autoplay requirement)
- `width="80%"` must appear 5+ times (group boxes)

---

## Future Reuse — Generating Other Planets

To create a new planet animation:

1. **Copy** `create_logo_final_v23.py` to `create_logo_newplanet.py`
2. **Replace** `nyx-i_albedo.png` with your planet's albedo texture
3. **Adjust**:
   - `texture_path` → new PNG path
   - `SUN_ENERGY` / `FILL_ENERGY` → lighting balance
   - `sun_obj.rotation_euler` → terminator angle
   - `sphere_rot_speed` → rotation speed
   - `R` → sphere size relative to camera distance
   - Material Base Color → overall planet tint
4. **Render** and deploy MP4 to `web/public/assets/`
5. **Update** MainCanvas.tsx video source and text overlay labels

### Known Limitations / Enhancement Ideas
- [ ] Starfield background (procedural noise broke CYCLES rendering — use image texture instead)
- [ ] Atmospheric glow / halo around planet limb
- [ ] Cloud layer with separate texture and alpha
- [ ] City lights on night side (emissive texture)
- [ ] Multiple planets in same scene
- [ ] Camera orbit instead of static camera

---

## Files NOT in Container

The following are intentionally excluded from the Docker container (per project rule: only tool outputs deployed):

- `tools/blender-scripts/create_logo_final_v*.py` — All script versions
- `tools/blender-assets/nyx-i_albedo.png` — Input texture (18MB)
- `tools/blender-assets/logo_scene_user2.blend` — Blender scene file

---

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| Grayscale planet | Texture Color connected to ColorRamp.Fac | Connect TextureImage.Color directly to BSDF.Base Color |
| Day side blown out (max 255) | Sun energy too high or Base Color = 1.0 | Reduce SUN_ENERGY and/or Base Color to 0.8 |
| 50/50 day/night | Sun rotation = pure side-lighting (π/2) | Increase rotation angle toward π (more behind camera) |
| Static cube only | Old ThreeCanvas code still present | Verify ThreeCanvas absent from bundle; remove deprecated code |
| Jump at loop end | Frame 1 ≠ Frame 900 | Set frame_end = 900 for exact 1 rotation at 30fps |
| Video not playing | Missing `muted` attribute | Add `muted` to `<video>` element (autoplay requirement) |
