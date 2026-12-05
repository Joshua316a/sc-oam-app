import { useRef, useEffect } from 'react';
import * as THREE from 'three';

// Scene renderer with theme colors: navy #0a0a0f, orange #ff6b2c, cyan #00d4aa, purple #8b5cf6, amber #fbbf24
interface ThreeCanvasProps {
  className?: string;
}

export function ThreeCanvas({ className }: ThreeCanvasProps) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!ref.current) return;

    const container = ref.current;
    const width = container.clientWidth;
    const height = container.clientHeight;

    // Scene
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0a0a0f); // Navy

    // Camera
    const camera = new THREE.PerspectiveCamera(75, width / height, 0.1, 1000);
    camera.position.z = 7;

    // Renderer
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(window.devicePixelRatio);
    container.appendChild(renderer.domElement);

    // Objects - one 3D cube per feature card (4 features: Fleet, Inventory, Blueprints, Extraction)
    const geometry = new THREE.BoxGeometry(1.2, 1.2, 1.2);
    const CUBE_COLORS = [0xff6b2c, 0x00d4aa, 0x8b5cf6, 0xfbbf24]; // orange, cyan, purple, amber
    const cubes: THREE.Mesh[] = [];

    for (let i = 0; i < 4; i++) {
      const material = new THREE.MeshStandardMaterial({ color: CUBE_COLORS[i] });
      const cube = new THREE.Mesh(geometry, material);
      // Spread cubes across X axis
      cube.position.x = -4.5 + i * 3;
      cube.position.y = 0;
      cube.position.z = 0;
      // Rotate slightly for visual interest
      cube.rotation.x = i * 0.3;
      cube.rotation.y = i * 0.2;
      scene.add(cube);
      cubes.push(cube);
    }

    // Light
    const light = new THREE.DirectionalLight(0xffffff, 1);
    light.position.set(1, 1, 1);
    scene.add(light);

    const ambientLight = new THREE.AmbientLight(0x404040);
    scene.add(ambientLight);

    // Animation loop
    const animate = () => {
      requestAnimationFrame(animate);

      cubes.forEach((cube, i) => {
        cube.rotation.y += 0.01 * (i + 1);
        cube.rotation.x += 0.005 * (i + 1);
      });

      renderer.render(scene, camera);
    };

    animate();

    // Handle resize
    window.addEventListener('resize', () => {
      const newWidth = container.clientWidth;
      const newHeight = container.clientHeight;
      camera.aspect = newWidth / newHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(newWidth, newHeight);
    });

    // Cleanup
    return () => {
      cubes.forEach((cube) => {
        cube.geometry.dispose();
        (cube.material as THREE.Material).dispose();
      });
      renderer.dispose();
      container.removeChild(renderer.domElement);
      window.removeEventListener('resize', () => {});
    };
  }, []);
  return <div ref={ref} className={`${className ?? ''}`} style={{ minHeight: 'calc(100vh - 72px)', width: '100%' }} />;
}