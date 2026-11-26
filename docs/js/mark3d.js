// Claude Video Workstation — 3D mark (three.js)
// A chunky extruded "play" shape with an orbiting lens ring.
// Everything is a pure function of time t, the same protocol the skill's
// HyperFrames starter scene uses, so the site hero and the demo video share it.
import * as THREE from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

function roundedTriangle(r, radius) {
  // equilateral triangle pointing right, corners rounded with quadratic curves
  const pts = [0, 1, 2].map((i) => {
    const a = (i * 2 * Math.PI) / 3;
    return new THREE.Vector2(Math.cos(a) * r, Math.sin(a) * r);
  });
  const s = new THREE.Shape();
  for (let i = 0; i < 3; i++) {
    const p = pts[i], prev = pts[(i + 2) % 3], next = pts[(i + 1) % 3];
    const a = p.clone().lerp(prev, radius), b = p.clone().lerp(next, radius);
    if (i === 0) s.moveTo(a.x, a.y); else s.lineTo(a.x, a.y);
    s.quadraticCurveTo(p.x, p.y, b.x, b.y);
  }
  s.closePath();
  return s;
}

export function createMark(canvas, opts = {}) {
  const renderer = new THREE.WebGLRenderer({
    canvas, antialias: true, alpha: true, preserveDrawingBuffer: !!opts.preserve,
  });
  renderer.setPixelRatio(opts.pixelRatio || Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.55;

  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);

  const group = new THREE.Group();
  scene.add(group);

  const geo = new THREE.ExtrudeGeometry(roundedTriangle(1.35, 0.28), {
    depth: 0.42, bevelEnabled: true, bevelThickness: 0.14, bevelSize: 0.11,
    bevelSegments: 10, curveSegments: 32,
  });
  geo.center();
  const body = new THREE.Mesh(geo, new THREE.MeshPhysicalMaterial({
    color: 0x1a1512, metalness: 0.85, roughness: 0.32, clearcoat: 0.6, clearcoatRoughness: 0.25,
  }));
  group.add(body);

  const ring = new THREE.Mesh(
    new THREE.TorusGeometry(2.05, 0.085, 32, 180),
    new THREE.MeshPhysicalMaterial({ color: 0x4dfff3, metalness: 0.6, roughness: 0.28,
      emissive: 0x00413d, emissiveIntensity: 0.35 }));
  group.add(ring);

  const dots = new THREE.Group();
  const dotMat = new THREE.MeshStandardMaterial({ color: 0xf6efe6, metalness: 0.3, roughness: 0.4 });
  for (let i = 0; i < 3; i++) {
    const d = new THREE.Mesh(new THREE.SphereGeometry(0.09, 24, 16), dotMat);
    d.userData.phase = (i * 2 * Math.PI) / 3;
    dots.add(d);
  }
  group.add(dots);

  const key = new THREE.DirectionalLight(0x7dfff6, 4.2); key.position.set(-4, 3, 4); scene.add(key);
  const rim = new THREE.DirectionalLight(0xeafffd, 2.6); rim.position.set(5, 2, -3); scene.add(rim);
  const fill = new THREE.DirectionalLight(0x18c9be, 1.4); fill.position.set(0, -4, 2); scene.add(fill);

  const ease = (x) => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);
  let pointer = { x: 0, y: 0 };
  const intro = opts.intro ?? 1.4;

  function resize(w, h) {
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }

  function renderAt(t) {
    const k = ease(t / intro);
    group.scale.setScalar(0.55 + 0.45 * k);
    body.rotation.set(0.35 * Math.sin(t * 0.6) + pointer.y * 0.35,
                      -0.2 + 0.62 * Math.sin(t * 0.5) + (1 - k) * -2.2 + pointer.x * 0.6,
                      0.12 * Math.sin(t * 0.4));
    ring.rotation.set(1.15 + 0.15 * Math.sin(t * 0.5) + pointer.y * 0.2,
                      0.25 * Math.cos(t * 0.45) + pointer.x * 0.25, t * 0.3);
    dots.children.forEach((d) => {
      const a = d.userData.phase + t * 1.1;
      d.position.set(Math.cos(a) * 2.05, Math.sin(a) * 2.05, 0);
    });
    dots.rotation.copy(ring.rotation);
    const dist = (opts.distance ?? 9.5) + 3 * (1 - k);
    camera.position.set(0, 0.2, dist);
    camera.lookAt(0, 0, 0);
    renderer.render(scene, camera);
  }

  return {
    resize, renderAt,
    setPointer(x, y) { pointer = { x, y }; },
  };
}
