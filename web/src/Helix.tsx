import { useEffect, useRef } from "react";
import * as THREE from "three";

export const colors: Record<string, string> = { A: "#6af2da", C: "#89adff", G: "#c8a2ff", T: "#ff8cae" };
const complement: Record<string, string> = { A: "T", T: "A", C: "G", G: "C" };

export function Helix({ sequence, changes, fixed, start, selected, onSelect, paused, zoom, shuffleSources, replay }: {
  sequence: string; changes: number[]; fixed: boolean; start: number;
  selected: number | null; onSelect: (position: number) => void; paused: boolean; zoom: number; shuffleSources: number[]; replay: number;
}) {
  const container = useRef<HTMLDivElement>(null);
  const select = useRef(onSelect);
  select.current = onSelect;
  const rotation = useRef(0);
  const lastReplay = useRef(0);

  useEffect(() => {
    const host = container.current!;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    } catch {
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    host.appendChild(renderer.domElement);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(33, 1, 0.1, 100);
    camera.position.set(0, 0, 17);
    const group = new THREE.Group();
    scene.add(group);
    const bead = new THREE.SphereGeometry(0.13, 12, 10);
    const materials = new Map<string, THREE.MeshBasicMaterial>();
    const material = (color: string) => {
      if (!materials.has(color)) materials.set(color, new THREE.MeshBasicMaterial({ color }));
      return materials.get(color)!;
    };
    const points: THREE.Mesh[] = [];
    const groups = new Map<number, THREE.Group>();
    const left: THREE.Vector3[] = [];
    const right: THREE.Vector3[] = [];
    const stride = 9.2 / Math.max(sequence.length, 22);
    [...sequence].forEach((base, i) => {
      const groupIndex = Math.floor((start + i) / 3);
      let triplet = groups.get(groupIndex);
      if (!triplet) {
        triplet = new THREE.Group();
        groups.set(groupIndex, triplet);
        group.add(triplet);
      }
      const angle = i * 0.52;
      const x = (i - (sequence.length - 1) / 2) * stride;
      const first = new THREE.Vector3(x, Math.cos(angle) * 0.92, Math.sin(angle) * 0.92);
      const second = new THREE.Vector3(x, -first.y, -first.z);
      left.push(first);
      right.push(second);
      const damaged = changes.includes(start + i);
      const pair = [base, complement[base]];
      [first, second].forEach((position, strand) => {
        const color = damaged ? (fixed ? "#89f0a4" : "#ffc367") : colors[pair[strand]];
        const mesh = new THREE.Mesh(bead, material(color));
        mesh.position.copy(position);
        mesh.scale.setScalar(selected === start + i ? 1.65 : damaged ? 1.3 : 0.85);
        mesh.userData.position = start + i;
        triplet.add(mesh);
        points.push(mesh);
      });
      const rung = new THREE.BufferGeometry().setFromPoints([first, second]);
      triplet.add(new THREE.Line(rung, new THREE.LineBasicMaterial({
        color: damaged ? (fixed ? "#89f0a4" : "#ffc367") : "#425c90",
        transparent: true, opacity: damaged ? 0.95 : 0.65,
      })));
    });
    const backbones: THREE.Mesh[] = [];
    for (const [strand, color] of [[left, "#8be8ed"], [right, "#9d89fb"]] as const) {
      if (strand.length < 2) continue;
      const geometry = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(strand), strand.length * 5, 0.031, 7, false);
      const backbone = new THREE.Mesh(geometry, material(color));
      backbones.push(backbone);
      group.add(backbone);
    }
    const resize = () => {
      const { clientWidth: width, clientHeight: height } = host;
      if (!width || !height) return;
      renderer.setSize(width, height);
      camera.aspect = width / height;
      camera.position.z = Math.max(12, 17 / camera.aspect) / zoom;
      camera.updateProjectionMatrix();
    };
    const observer = new ResizeObserver(resize);
    observer.observe(host);
    resize();
    const reduce = matchMedia("(prefers-reduced-motion: reduce)");
    const clock = performance.now();
    const playShuffle = replay > lastReplay.current && shuffleSources.length > 0;
    lastReplay.current = replay;
    let drag: { x: number; y: number } | null = null;
    let moved = false;
    let lastFrame = clock;
    renderer.setAnimationLoop(() => {
      const now = performance.now();
      if (!paused && !reduce.matches && !drag) rotation.current += Math.min(now - lastFrame, 60) / 2900;
      lastFrame = now;
      const elapsed = now - clock;
      group.rotation.x = 0.3 + rotation.current;
      const progress = playShuffle && !paused && !reduce.matches ? Math.min(1, elapsed / 850) : 1;
      const remaining = (1 - progress) ** 3;
      for (const [destination, triplet] of groups) {
        const origin = shuffleSources[destination - Math.floor(start / 3)] ?? destination;
        const offset = Math.max(-9.5, Math.min(9.5, (origin - destination) * stride * 3));
        triplet.position.x = offset * remaining;
      }
      backbones.forEach(backbone => { backbone.visible = progress >= 1; });
      renderer.render(scene, camera);
    });
    const hit = (event: MouseEvent) => {
      if (moved) return;
      const rect = renderer.domElement.getBoundingClientRect();
      const ray = new THREE.Raycaster();
      ray.setFromCamera(new THREE.Vector2((event.clientX - rect.left) / rect.width * 2 - 1,
        1 - (event.clientY - rect.top) / rect.height * 2), camera);
      const result = ray.intersectObjects(points)[0];
      if (result) select.current(result.object.userData.position);
    };
    const pointerDown = (event: PointerEvent) => {
      drag = { x: event.clientX, y: event.clientY };
      moved = false;
      renderer.domElement.setPointerCapture(event.pointerId);
    };
    const pointerMove = (event: PointerEvent) => {
      if (!drag) return;
      const dx = event.clientX - drag.x;
      const dy = event.clientY - drag.y;
      if (Math.abs(dx) + Math.abs(dy) < 3) return;
      moved = true;
      rotation.current += (dx + dy) * 0.018;
      drag = { x: event.clientX, y: event.clientY };
    };
    const pointerUp = () => { drag = null; };
    renderer.domElement.addEventListener("pointerdown", pointerDown);
    renderer.domElement.addEventListener("pointermove", pointerMove);
    renderer.domElement.addEventListener("pointerup", pointerUp);
    renderer.domElement.addEventListener("pointercancel", pointerUp);
    renderer.domElement.addEventListener("click", hit);
    return () => {
      observer.disconnect();
      renderer.setAnimationLoop(null);
      renderer.domElement.removeEventListener("click", hit);
      renderer.domElement.removeEventListener("pointerdown", pointerDown);
      renderer.domElement.removeEventListener("pointermove", pointerMove);
      renderer.domElement.removeEventListener("pointerup", pointerUp);
      renderer.domElement.removeEventListener("pointercancel", pointerUp);
      group.traverse(object => {
        if (object instanceof THREE.Mesh || object instanceof THREE.Line) object.geometry.dispose();
        if (object instanceof THREE.Line) object.material.dispose();
      });
      materials.forEach(value => value.dispose());
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [sequence, changes, fixed, start, selected, paused, zoom, shuffleSources, replay]);

  return <div className="helix" ref={container} aria-hidden="true" />;
}
