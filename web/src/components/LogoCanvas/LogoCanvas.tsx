import { useRef, useEffect, useState } from 'react';

// Theme colors
const NAVY = '#0a0a0f';
const TEXT_PRIMARY = '#e0e0e8';

// Planet textures (flat map images from Versus Guide / Star Citizen lore)
// These should be replaced with actual planet texture images
const PLANET_TEXTURES = [
  '/logos/hurston.svg',
  '/Users/colin/Development/sc-oam-app/web/public/logos/crusader-black.svg',
  '/Users/colin/Development/sc-oam-app/web/src/components/LogoCanvas/blue.png',
  '/Users/colin/Development/sc-oam-app/web/src/components/LogoCanvas/microtex.svg',
  '/Users/colin/Development/sc-oam-app/web/src/components/LogoCanvas/nyx.svg',
  '/Users/colin/Development/sc-oam-app/web/src/components/LogoCanvas/bloom.svg',
  '/Users/colin/Development/sc-oam-app/web/src/components/LogoCanvas/monox.svg',
];

interface LogoCanvasProps {}

export function LogoCanvas(): React.FC<LogoCanvasProps> {
  const canvasRef = useRef<HTMLDivElement>(null);
  const [planetIndex, setPlanetIndex] = useState(0);
  const [scale, setScale] = useState(0);
  const [opacity, setOpacity] = useState(0);

  useEffect(() => {
    if (!canvasRef.current) return;

    const container = canvasRef.current;
    const width = container.clientWidth;
    const height = container.clientHeight;

    // Create canvas element for the sphere
    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    canvas.style.position = 'absolute';
    canvas.style.top = '0';
    canvas.style.left = '0';
    canvas.style.width = '100%';
    canvas.style.height = '100%';
    canvas.style.zIndex = '1';
    container.appendChild(canvas);

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // State
    let rotation = 0;
    let scale = 0;
    let opacity = 0;
    let planetIndex = 0;
    let phase = 'grow'; // 'grow' | 'hold' | 'shrink'
    let growProgress = 0;
    let holdProgress = 0;
    let shrinkProgress = 0;

    // Planet textures (using CSS radial gradients as fallback since we don't have real images)
    const planetColors = [
      '#e74c3c', // Hurston - orange/red
      '#3498db', // Crusader - blue
      '#f39c12', // ArcCorp - orange
      '#9b59b6', // Microtech - purple
      '#2c3e50', // Nyx I - dark blue/gray
      '#27ae60', // Bloom - green
      '#ecf0f1', // Monox - light gray/white
    ];

    // Create gradient circles as planet textures
    const planetGradients = planetColors.map((color) => {
      const offscreen = document.createElement('canvas');
      offscreen.width = 512;
      offscreen.height = 512;
      const ctx = offscreen.getContext('2d');
      if (ctx) {
        const gradient = ctx.createRadialGradient(256, 256, 0, 256, 256, 256);
        gradient.addColorStop(0, '#ffffff');
        gradient.addColorStop(0.4, color);
        gradient.addColorStop(0.7, color);
        gradient.addColorStop(1, '#0a0a0f');
        ctx.fillStyle = gradient;
        ctx.fillRect(0, 0, 512, 512);
      }
      return offscreen;
    });

    const planetTextures = planetGradients;

    let lastTime = performance.now();

    function animate(now: number) {
      const dt = now - lastTime;
      lastTime = now;

      // Rotation - continuous Y-axis rotation
      rotation += dt * 0.002;

      // State machine for grow/hold/shrink cycle (30 second cycle)
      if (phase === 'grow') {
        growProgress += dt / 2000; // 2 seconds to grow
        scale = Math.min(1, growProgress);
        opacity = Math.min(1, growProgress * 1.5);
        if (growProgress >= 1) {
          state = 'hold';
          growProgress = 0;
          holdProgress = 0;
        }
      } else if (state === 'hold') {
        holdProgress += dt / 5000; // 5 seconds hold
        opacity = 1;
        scale = 1;
        if (holdProgress >= 1) {
          state = 'shrink';
          holdProgress = 0;
          shrinkProgress = 0;
        }
      } else if (state === 'shrink') {
        shrinkProgress += dt / 2000; // 2 seconds to shrink
        scale = Math.max(0, 1 - shrinkProgress);
        opacity = Math.max(0, 1 - shrinkProgress * 1.5);
        if (shrinkProgress >= 1) {
          state = 'grow';
          shrinkProgress = 0;
          growProgress = 0;
          planetIndex = (planetIndex + 1) % planetTextures.length;
        }
      }

      ctx.clearRect(0, 0, width, height);

      // Center the sphere
      const cx = width / 2;
      const cy = height / 2;
      const radius = Math.min(width, height) * 0.35 * scale;

      if (scale > 0.01) {
        ctx.save();
        ctx.translate(cx, cy);

        // Draw planet texture circle
        ctx.save();
        ctx.beginPath();
        ctx.arc(0, 0, radius, 0, Math.PI * 2);
        ctx.clip();

        // Draw the planet texture (rotated for 3D effect)
        ctx.drawImage(
          planetTextures[planetIndex],
          -radius, -radius,
          radius * 2, radius * 2
        );
        ctx.restore();

        // Add subtle shading for 3D effect
        const shading = ctx.createRadialGradient(
          -radius * 0.3, -radius * 0.3, radius * 0.2,
          0, 0, radius
        );
        shading.addColorStop(0, 'rgba(255, 255, 255, 0.4)');
        shading.addColorStop(0.5, 'rgba(255, 255, 255, 0.1)');
        shading.addColorStop(1, 'rgba(0, 0, 0, 0.6)');
        ctx.fillStyle = shading;
        ctx.fill();

        ctx.restore();
      }

      requestAnimationFrame(animate);
    }

    animate();
  }, []);

  return (
    <div
      ref={canvasRef}
      style={{
        width: '100%',
        height: '400px',
        position: 'relative',
        background: '#0a0a0f',
      }}
    />
  );
}

export default LogoCanvas;