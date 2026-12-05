import { useRef, useEffect } from 'react';
import * as THREE from 'three';

// Logo paths - black background versions for visibility on dark navy theme
const STAR_CITIZEN_LOGO = '/logos/star-citizen-black.png';
const COMMUNITY_LOGO = '/logos/community-black.png';

// Logo dimensions (native pixel sizes - not resized per CIG fan kit requirements, quarter of original for display)
const STAR_CITIZEN_WIDTH = 147;
const STAR_CITIZEN_HEIGHT = 179;
const COMMUNITY_WIDTH = 354;
const COMMUNITY_HEIGHT = 354;

// Coin dimensions (quarter of original 1420x1420)
const COIN_DIAMETER = 355;   // 355x355 disc
const COIN_RADIUS = COIN_DIAMETER / 2;  // 177
const COIN_THICKNESS = 8;
const CONTAINER_SIZE = 357;  // 357x357 container box

// Logo scaled dimensions: ~3px gap between logo edge and circle edge
// Max logo dimension = 355 - 6 = 349px
const LOGO_MAX_SIZE = 349;

// Scale Star Citizen logo proportionally: max height = 349
const SC_ASPECT = STAR_CITIZEN_WIDTH / STAR_CITIZEN_HEIGHT;  // 147/179 ≈ 0.82
const SC_HEIGHT = LOGO_MAX_SIZE;  // 349
const SC_WIDTH = LOGO_MAX_SIZE * SC_ASPECT;  // ~287

// Scale Community logo: square, max dimension = 349
const CB_SIZE = LOGO_MAX_SIZE;  // 349

// Timing constants (in milliseconds)
const HOLD_TIME = 30000;    // 30 seconds showing each face
const SPIN_TIME = 2000;     // 2 seconds spinning between faces

export function LogoCoin() {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!ref.current) return;

    const container = ref.current;
    const width = container.clientWidth;
    const height = container.clientHeight;

    // Scene - transparent background so page navy shows through
    const scene = new THREE.Scene();

    // Camera - orthographic preserves exact pixel proportions
    const camera = new THREE.OrthographicCamera(
      width / -2, width / 2,
      height / 2, height / -2,
      0.1, 1000
    );
    camera.position.z = 100;

    // Renderer - transparent so page background shows through
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(window.devicePixelRatio);
    renderer.setClearColor(0x000000, 0); // fully transparent
    container.appendChild(renderer.domElement);


    // Create coin group
    const coinGroup = new THREE.Group();
    scene.add(coinGroup);

    // Load textures
    const textureLoader = new THREE.TextureLoader();
    let starCitizenTexture: THREE.Texture | null = null;
    let communityTexture: THREE.Texture | null = null;

    try {
      starCitizenTexture = textureLoader.load(STAR_CITIZEN_LOGO);
      starCitizenTexture.colorSpace = THREE.SRGBColorSpace;
    } catch (e) {
      console.warn('Failed to load Star Citizen logo texture', e);
    }

    try {
      communityTexture = textureLoader.load(COMMUNITY_LOGO);
      communityTexture.colorSpace = THREE.SRGBColorSpace;
    } catch (e) {
      console.warn('Failed to load Community logo texture', e);
    }

    // Create gradient canvas texture for disc faces (silver/chrome gradient)
    const gradCanvas = document.createElement('canvas');
    gradCanvas.width = 512;
    gradCanvas.height = 512;
    const gradCtx = gradCanvas.getContext('2d')!;

    // Radial gradient: bright center, darker edges for chrome effect
    const grad = gradCtx.createRadialGradient(256, 256, 0, 256, 256, 256);
    grad.addColorStop(0, '#FFFFFF');   // Bright center
    grad.addColorStop(0.4, '#E0E0E0'); // Mid-tone
    grad.addColorStop(0.7, '#B0B0B0'); // Darker mid
    grad.addColorStop(1, '#808080');   // Dark edge
    gradCtx.fillStyle = grad;
    gradCtx.fillRect(0, 0, 512, 512);

    // Add subtle horizontal brushed-metal streaks
    gradCtx.strokeStyle = 'rgba(255, 255, 255, 0.15)';
    gradCtx.lineWidth = 2;
    for (let i = 0; i < 12; i++) {
      const y = (i / 12) * 512 + 10;
      gradCtx.beginPath();
      gradCtx.moveTo(0, y);
      gradCtx.bezierCurveTo(100, y - 30, 400, y + 30, 512, y);
      gradCtx.stroke();
    }

    const discTexture = new THREE.CanvasTexture(gradCanvas);
    discTexture.colorSpace = THREE.SRGBColorSpace;

    // Disc material - uses gradient texture
    const discMaterial = new THREE.MeshStandardMaterial({ 
      map: discTexture,
      metalness: 0.9,
      roughness: 0.15
    });

    // Edge material (side of coin) - darker for depth when viewed edge-on
    const edgeMaterial = new THREE.MeshStandardMaterial({ 
      color: 0x707070,   // Darker silver for edge contrast
      metalness: 0.8,
      roughness: 0.2
    });

    // Ambient light - subtle fill
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.3);
    scene.add(ambientLight);

    // Main key light - from top-right (shiny chrome effect)
    const keyLight = new THREE.DirectionalLight(0xffffff, 1.2);
    keyLight.position.set(3, 3, 4);
    keyLight.castShadow = true;
    scene.add(keyLight);

    // Fill light - from top-left to soften shadows
    const fillLight = new THREE.DirectionalLight(0xffffff, 0.5);
    fillLight.position.set(-2, 2, 2);
    scene.add(fillLight);

    // Rim light - from behind top-right for chrome edge highlight
    const rimLight = new THREE.DirectionalLight(0xffffff, 0.8);
    rimLight.position.set(2, 4, -3);
    scene.add(rimLight);
    // === Disc (bronze cylinder) ===
    const discGeometry = new THREE.CylinderGeometry(
      COIN_RADIUS, COIN_RADIUS, COIN_THICKNESS, 64
    );
    const disc = new THREE.Mesh(discGeometry, [
      edgeMaterial,   // side
      discMaterial,   // top/front face
      edgeMaterial    // bottom/back face
    ]);
    disc.rotation.x = Math.PI / 2;
    disc.position.z = COIN_THICKNESS / 2;
    coinGroup.add(disc);

    // === Star Citizen logo plane (front face) ===
    // Scale: 147x179 → 287x349 (max dimension fits within 349px, 3px gap from circle edge)
    const scPlaneGeometry = new THREE.PlaneGeometry(SC_WIDTH, SC_HEIGHT);
    const scMaterial = starCitizenTexture
      ? new THREE.MeshStandardMaterial({ 
          map: starCitizenTexture, 
          side: THREE.FrontSide,
          transparent: true,
          opacity: 1.0
        })
      : new THREE.MeshStandardMaterial({ color: 0xff6b2c, side: THREE.FrontSide });
    const scPlane = new THREE.Mesh(scPlaneGeometry, scMaterial);
    scPlane.position.z = COIN_THICKNESS / 2 + 0.1;  // just past disc face
    coinGroup.add(scPlane);

    // === Community logo plane (back face) ===
    // Scale: 354x354 → 349x349 (max dimension fits within 349px, 3px gap from circle edge)
    const cbPlaneGeometry = new THREE.PlaneGeometry(CB_SIZE, CB_SIZE);
    const cbMaterial = communityTexture
      ? new THREE.MeshStandardMaterial({ 
          map: communityTexture, 
          side: THREE.BackSide,
          transparent: true,
          opacity: 1.0
        })
      : new THREE.MeshStandardMaterial({ color: 0x00d4aa, side: THREE.BackSide });
    const cbPlane = new THREE.Mesh(cbPlaneGeometry, cbMaterial);
    cbPlane.position.z = -(COIN_THICKNESS / 2 + 0.1);  // just past back disc face
    cbPlane.rotation.y = Math.PI;  // face away from camera
    coinGroup.add(cbPlane);

    // Initially hide back face
    cbPlane.visible = false;

    // Animation state
    let state = 'HOLD_FRONT'; // HOLD_FRONT | SPIN_TO_BACK | HOLD_BACK | SPIN_TO_FRONT
    let stateStartTime = Date.now();

    const animate = () => {
      requestAnimationFrame(animate);

      const now = Date.now();
      const elapsed = now - stateStartTime;

      switch (state) {
        case 'HOLD_FRONT':
          if (elapsed >= HOLD_TIME) {
            state = 'SPIN_TO_BACK';
            stateStartTime = now;
          }
          break;

        case 'SPIN_TO_BACK':
          const spinProgress = Math.min(elapsed / SPIN_TIME, 1);
          coinGroup.rotation.y = spinProgress * Math.PI * 2; // full spin on Y-axis

          if (spinProgress >= 0.5 && cbPlane.visible === false) {
            cbPlane.visible = true;
            scPlane.visible = false;
          }

          if (elapsed >= SPIN_TIME) {
            state = 'HOLD_BACK';
            stateStartTime = now;
            coinGroup.rotation.y = 0;
          }
          break;

        case 'HOLD_BACK':
          if (elapsed >= HOLD_TIME) {
            state = 'SPIN_TO_FRONT';
            stateStartTime = now;
          }
          break;

        case 'SPIN_TO_FRONT':
          const frontSpinProgress = Math.min(elapsed / SPIN_TIME, 1);
          coinGroup.rotation.y = frontSpinProgress * Math.PI * 2;

          if (frontSpinProgress >= 0.5 && scPlane.visible === false) {
            scPlane.visible = true;
            cbPlane.visible = false;
          }

          if (elapsed >= SPIN_TIME) {
            state = 'HOLD_FRONT';
            stateStartTime = now;
            coinGroup.rotation.y = 0;
          }
          break;
      }

      renderer.render(scene, camera);
    };

    animate();

    // Handle resize
    window.addEventListener('resize', () => {
      const newWidth = container.clientWidth;
      const newHeight = container.clientHeight;
      camera.left = newWidth / -2;
      camera.right = newWidth / 2;
      camera.top = newHeight / 2;
      camera.bottom = newHeight / -2;
      camera.updateProjectionMatrix();
      renderer.setSize(newWidth, newHeight);
    });

    // Cleanup
    return () => {
      window.removeEventListener('resize', () => {});
      discGeometry.dispose();
      scPlaneGeometry.dispose();
      cbPlaneGeometry.dispose();
      edgeMaterial.dispose();
      discMaterial.dispose();
      discTexture.dispose();
      scMaterial.dispose();
      cbMaterial.dispose();
      renderer.dispose();
      if (starCitizenTexture) starCitizenTexture.dispose();
      if (communityTexture) communityTexture.dispose();
    };
  }, []);

  return (
    <div 
      ref={ref} 
      style={{ 
        width: `${CONTAINER_SIZE}px`, 
        height: `${CONTAINER_SIZE}px`, 
        display: 'block' 
      }} 
    />
  );
}
