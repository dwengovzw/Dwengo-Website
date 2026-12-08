import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const GRIPPERS = [
  { id: 'linkage', label: 'Parallellogramgrijper', file: 'steps/linkage.json' },
  { id: 'rotational', label: 'Rotatiegrijper', file: 'steps/rotational.json' },
  { id: 'bayonet', label: 'Bajonetkoppeling', file: 'steps/bayonet.json' },
];

// Same colours as the printed kit (and tools/render_parts.py).
const CATEGORIES = {
  green:  { label: 'PLA groen – plaat en vingerbasis',      color: 0x3fa34d },
  purple: { label: 'PLA paars – stangen en tandwiel',       color: 0x6a4fe0 },
  pink:   { label: 'PLA roze – rotatiearm en tandwielen',   color: 0xf0607f },
  orange: { label: 'PLA oranje – vingertop en zwaluwstaart', color: 0xf7931e },
  maroon: { label: 'PLA bordeauxrood – sensorbehuizing',    color: 0x9d2235 },
  tpu:    { label: 'TPU zwart – kapje (flexibel)',          color: 0x2a2a2a },
  metal:  { label: 'Bouten en moeren',                      color: 0x9aa3ab, metalness: 0.85, roughness: 0.35 },
  insert: { label: 'Inzetstukken (zitten al in de onderdelen)', color: 0xc9a646, metalness: 0.9, roughness: 0.3 },
  servo:  { label: 'Servo',                                 color: 0x1f4fe0 },
  pcb:    { label: 'Elektronica',                           color: 0x7fc4a0 },
};
const NEW_COLOR = new THREE.Color(0xffb000);
const FLY_MS = 900;
const NEW_GLOW = 0;

const $ = (id) => document.getElementById(id);
const ui = {
  viewport: $('viewport'), loading: $('loading'), tooltip: $('tooltip'),
  select: $('gripperSelect'), stepNr: $('stepNr'), stepTotal: $('stepTotal'),
  ficheRef: $('ficheRef'), title: $('stepTitle'), text: $('stepText'), parts: $('partsList'),
  prev: $('btnPrev'), next: $('btnNext'), slider: $('stepSlider'),
  ghost: $('optGhost'), anim: $('optAnim'), focus: $('btnFocus'), reset: $('btnReset'), legend: $('legend'),
  fingers: [...document.querySelectorAll('input[name="fingers"]')],
  fingerBox: document.querySelector('fieldset.fingers'),
};

// ---------- three.js scene ----------
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
ui.viewport.prepend(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(40, 1, 1, 5000);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

scene.add(new THREE.HemisphereLight(0xffffff, 0x8a9099, 1.6));
const key = new THREE.DirectionalLight(0xffffff, 1.8);
key.position.set(1, 2, 1.5);
scene.add(key);
const fill = new THREE.DirectionalLight(0xffffff, 0.6);
fill.position.set(-1.5, -0.5, -1);
scene.add(fill);

function resize() {
  const { clientWidth: w, clientHeight: h } = ui.viewport;
  renderer.setSize(w, h, false);
  camera.aspect = w / Math.max(h, 1);
  camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(ui.viewport);

// ---------- minimal GLB loader (POSITION + indices, as written by export_viewer_models.py) ----------
async function loadGLB(url) {
  const buf = await (await fetch(url)).arrayBuffer();
  const dv = new DataView(buf);
  if (dv.getUint32(0, true) !== 0x46546c67) throw new Error(`Geen GLB: ${url}`);
  const jsonLen = dv.getUint32(12, true);
  const json = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, jsonLen)));
  const binStart = 20 + jsonLen + 8;
  const read = (accIdx) => {
    const acc = json.accessors[accIdx];
    const view = json.bufferViews[acc.bufferView];
    const offset = binStart + (view.byteOffset || 0) + (acc.byteOffset || 0);
    const comps = { SCALAR: 1, VEC3: 3 }[acc.type];
    const Type = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array }[acc.componentType];
    return new Type(buf.slice(offset, offset + acc.count * comps * Type.BYTES_PER_ELEMENT));
  };
  const prim = json.meshes[0].primitives[0];
  const geom = new THREE.BufferGeometry();
  geom.setAttribute('position', new THREE.BufferAttribute(read(prim.attributes.POSITION), 3));
  if (prim.indices !== undefined) geom.setIndex(new THREE.BufferAttribute(read(prim.indices), 1));
  geom.computeVertexNormals();
  geom.computeBoundingSphere();
  return geom;
}

// ---------- state ----------
let cfg = null;        // step definition
let parts = [];        // { id, name, cat, mesh, base: Matrix4, step, center: Vector3 }
let root = null;       // group holding the assembly (rotated so 'up' = +Y)
let current = 0;       // 0-based step index
let assemblyBox = new THREE.Box3();
const flights = [];    // active fly-in animations
const flashes = [];    // active highlight flashes
let camAnim = null;
let loadToken = 0;
let fingerCount = 2;   // 2 fingers at 180° or 3 fingers at 120°
let clones = [];       // extra finger parts, rebuilt when fingerCount changes

function catalogEntry(id) {
  return cfg.catalog.find((c) => id.startsWith(c.match)) || { name: id, cat: 'green' };
}

function makeMaterial(cat) {
  const c = CATEGORIES[cat] || CATEGORIES.green;
  return new THREE.MeshStandardMaterial({
    color: c.color, metalness: c.metalness ?? 0.05, roughness: c.roughness ?? 0.6,
    side: THREE.DoubleSide, transparent: false,
  });
}

async function loadGripper(id, stepFromHash) {
  const token = ++loadToken;
  ui.loading.hidden = false;
  ui.loading.textContent = 'Modellen laden…';
  const entry = GRIPPERS.find((g) => g.id === id) || GRIPPERS[0];
  [...ui.select.children].forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.id === entry.id)));

  try {
    const newCfg = await (await fetch(entry.file)).json();
    const instances = await (await fetch(newCfg.models + 'instances.json')).json();
    const geomNames = [...new Set(instances.map((i) => i.geom))];
    let done = 0;
    const geoms = Object.fromEntries(await Promise.all(geomNames.map(async (g) => {
      const geom = await loadGLB(newCfg.models + g);
      ui.loading.textContent = `Modellen laden… ${++done}/${geomNames.length}`;
      return [g, geom];
    })));
    if (token !== loadToken) return;

    disposeCurrent();
    cfg = newCfg;
    const stepOf = new Map();
    cfg.steps.forEach((s, i) => s.add.forEach((a) => stepOf.set(a, i)));
    const hidden = new Set(cfg.hidden || []);

    root = new THREE.Group();
    root.quaternion.setFromUnitVectors(new THREE.Vector3(...cfg.up).normalize(), new THREE.Vector3(0, 1, 0));
    scene.add(root);

    parts = [];
    for (const inst of instances) {
      if (hidden.has(inst.id) || !stepOf.has(inst.id)) continue;
      const cat = catalogEntry(inst.id);
      const mesh = new THREE.Mesh(geoms[inst.geom], makeMaterial(cat.cat));
      const base = new THREE.Matrix4().fromArray(inst.matrix);
      mesh.matrixAutoUpdate = false;
      mesh.matrix.copy(base);
      mesh.userData.partIndex = parts.length;
      root.add(mesh);
      parts.push({ id: inst.id, name: cat.name, cat: cat.cat, pre: !!cat.pre, mesh, base, step: stepOf.get(inst.id),
        center: new THREE.Vector3(...inst.center) });
    }

    // centre the assembly on the origin
    root.updateMatrixWorld(true);
    assemblyBox = new THREE.Box3().setFromObject(root);
    const c = assemblyBox.getCenter(new THREE.Vector3());
    root.position.sub(c);
    root.updateMatrixWorld(true);
    buildClones();
    ui.fingerBox.hidden = !cfg.finger;

    ui.slider.max = cfg.steps.length;
    ui.stepTotal.textContent = cfg.steps.length;
    buildLegend();
    frameAll(true);
    ui.loading.hidden = true;
    showStep(clampStep(stepFromHash ?? 0), { animate: false });
  } catch (err) {
    console.error(err);
    ui.loading.textContent = 'Laden mislukt. Open deze pagina via een webserver (zie README).';
  }
}

function disposeCurrent() {
  if (!root) return;
  clones = [];
  const seen = new Set();
  root.traverse((o) => {
    if (o.isMesh) {
      o.material.dispose();
      if (!seen.has(o.geometry)) { seen.add(o.geometry); o.geometry.dispose(); }
    }
  });
  scene.remove(root);
  root = null;
  flights.length = 0;
  flashes.length = 0;
}

const clampStep = (s) => Math.min(Math.max(s, 0), (cfg?.steps.length ?? 1) - 1);

// Extra fingers are copies of the first finger, turned about the axis of the connection plate.
function buildClones() {
  for (const p of clones) { root.remove(p.mesh); p.mesh.material.dispose(); }
  parts = parts.filter((p) => !p.clone);
  clones = [];
  const othersStep = cfg.steps.findIndex((s) => s.others);
  if (cfg.finger && othersStep >= 0) {
    const ids = new Set(cfg.finger.ids);
    const axis = new THREE.Vector3(...cfg.finger.axis).normalize();
    const c = new THREE.Vector3(...cfg.finger.center);
    const originals = parts.filter((p) => ids.has(p.id));
    for (let k = 1; k < fingerCount; k++) {
      const rot = new THREE.Matrix4().makeTranslation(c.x, c.y, c.z)
        .multiply(new THREE.Matrix4().makeRotationAxis(axis, (2 * Math.PI * k) / fingerCount))
        .multiply(new THREE.Matrix4().makeTranslation(-c.x, -c.y, -c.z));
      for (const o of originals) {
        const mesh = new THREE.Mesh(o.mesh.geometry, makeMaterial(o.cat));
        const base = rot.clone().multiply(o.base);
        mesh.matrixAutoUpdate = false;
        mesh.matrix.copy(base);
        root.add(mesh);
        clones.push({ ...o, mesh, base, step: othersStep, clone: true, center: o.center.clone().applyMatrix4(rot) });
      }
    }
  }
  parts.push(...clones);
  parts.forEach((p, i) => { p.mesh.userData.partIndex = i; });
  root.updateMatrixWorld(true);
  assemblyBox = new THREE.Box3().setFromObject(root);
}

function setFingers(n, { refresh = true } = {}) {
  fingerCount = n === 3 ? 3 : 2;
  ui.fingers.forEach((r) => { r.checked = Number(r.value) === fingerCount; });
  if (!cfg || !refresh) return;
  buildClones();
  showStep(current, { animate: false });
}

// ---------- step display ----------
function showStep(index, { animate = ui.anim.checked } = {}) {
  if (!cfg) return;
  const prevStep = current;
  current = clampStep(index);
  const step = cfg.steps[current];
  const ghost = ui.ghost.checked;
  const now = performance.now();
  const forward = current === prevStep + 1;

  flights.length = 0;
  flashes.length = 0;
  const newParts = [];
  for (const p of parts) {
    const m = p.mesh.material;
    p.mesh.visible = p.step <= current;
    p.mesh.matrix.copy(p.base);
    if (p.step === current) {
      newParts.push(p);
      m.transparent = false; m.opacity = 1; m.depthWrite = true;
      m.emissive.copy(NEW_COLOR); m.emissiveIntensity = NEW_GLOW;
    } else {
      m.emissive.setHex(0x000000); m.emissiveIntensity = 0;
      const faded = ghost && p.step < current;
      m.transparent = faded; m.opacity = faded ? 0.22 : 1; m.depthWrite = !faded;
    }
    m.needsUpdate = true;
  }

  if (animate && (forward || prevStep === current) && newParts.length) {
    const groupCenter = newParts.reduce((v, p) => v.add(p.center), new THREE.Vector3()).divideScalar(newParts.length);
    const asmCenter = assemblyBox.getCenter(new THREE.Vector3()).applyMatrix4(new THREE.Matrix4().copy(root.matrixWorld).invert());
    const dist = assemblyBox.getSize(new THREE.Vector3()).length() * 0.35;
    const up = new THREE.Vector3(...cfg.up).normalize();
    newParts.forEach((p, i) => {
      const dir = p.center.clone().sub(groupCenter).multiplyScalar(0.6)
        .add(groupCenter.clone().sub(asmCenter).normalize()).add(up.clone().multiplyScalar(0.5));
      if (dir.lengthSq() < 1e-6) dir.copy(up);
      dir.normalize().multiplyScalar(dist);
      flights.push({ part: p, offset: dir, start: now + Math.min(i, 12) * 45 });
      flashes.push({ part: p, start: now + FLY_MS * 0.8 });
    });
  }

  ui.stepNr.textContent = current + 1;
  ui.slider.value = current + 1;
  ui.title.textContent = step.title;
  ui.text.textContent = typeof step.text === 'object' ? step.text[fingerCount] : step.text;
  ui.ficheRef.textContent = step.fiche ? `${cfg.title} · video-stap ${step.fiche} in de fiche` : cfg.title;
  ui.prev.disabled = current === 0;
  ui.next.disabled = current === cfg.steps.length - 1;
  renderPartsList(newParts);
  history.replaceState(null, '', `#${cfg.id}/${current + 1}${cfg.finger && fingerCount === 3 ? '/3' : ''}`);
  if (prevStep !== current || !animate) panTo(boxOf(newParts).getCenter(new THREE.Vector3()));
}

function renderPartsList(newParts) {
  const groups = new Map();
  for (const p of newParts) {
    if (p.pre) continue; // pre-installed inserts are part of their parent
    if (!groups.has(p.name)) groups.set(p.name, { name: p.name, cat: p.cat, items: [] });
    groups.get(p.name).items.push(p);
  }
  ui.parts.replaceChildren(...[...groups.values()].map((g) => {
    const li = document.createElement('li');
    li.tabIndex = 0;
    li.title = 'Klik om dit onderdeel te laten oplichten';
    const sw = document.createElement('span');
    sw.className = 'swatch';
    sw.style.background = '#' + new THREE.Color(CATEGORIES[g.cat]?.color ?? 0xcccccc).getHexString();
    const qty = document.createElement('span');
    qty.className = 'qty';
    qty.textContent = `${g.items.length}×`;
    const name = document.createElement('span');
    name.textContent = g.name;
    li.append(sw, qty, name);
    const flash = () => g.items.forEach((p) => flashes.push({ part: p, start: performance.now() }));
    li.addEventListener('click', flash);
    li.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); flash(); } });
    li.addEventListener('mouseenter', flash);
    return li;
  }));
}

function buildLegend() {
  const used = new Set(parts.map((p) => p.cat));
  ui.legend.replaceChildren(...Object.entries(CATEGORIES).filter(([k]) => used.has(k)).map(([k, c]) => {
    const li = document.createElement('li');
    const sw = document.createElement('span');
    sw.className = 'swatch';
    sw.style.background = '#' + new THREE.Color(c.color).getHexString();
    li.append(sw, cfg.legend?.[k] ?? c.label);
    return li;
  }));
}

// ---------- camera helpers ----------
function boxOf(list) {
  const box = new THREE.Box3();
  root.updateMatrixWorld(true);
  for (const p of list) {
    p.mesh.updateMatrixWorld(true);
    const m = new THREE.Matrix4().multiplyMatrices(root.matrixWorld, p.base);
    if (!p.mesh.geometry.boundingBox) p.mesh.geometry.computeBoundingBox();
    box.union(p.mesh.geometry.boundingBox.clone().applyMatrix4(m));
  }
  return box.isEmpty() ? assemblyBox.clone() : box;
}

function visibleBox() {
  return boxOf(parts.filter((p) => p.step <= current));
}

function frameAll(instant = false, box = assemblyBox) {
  const sphere = box.getBoundingSphere(new THREE.Sphere());
  const dist = sphere.radius / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2)) * 0.92;
  const dir = new THREE.Vector3(1, 0.55, 1.3).normalize();
  const pos = sphere.center.clone().add(dir.multiplyScalar(dist));
  camera.near = dist / 100; camera.far = dist * 20; camera.updateProjectionMatrix();
  moveCamera(pos, sphere.center, instant);
}

function focusNew() {
  const list = parts.filter((p) => p.step === current);
  const sphere = boxOf(list).getBoundingSphere(new THREE.Sphere());
  const radius = Math.max(sphere.radius, assemblyBox.getSize(new THREE.Vector3()).length() * 0.18);
  const dist = radius / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2)) * 1.2;
  const dir = camera.position.clone().sub(controls.target).normalize();
  moveCamera(sphere.center.clone().add(dir.multiplyScalar(dist)), sphere.center, false);
}

function panTo(target) {
  // shift view gently towards the new parts while keeping viewing angle and distance
  const blended = visibleBox().getCenter(new THREE.Vector3()).lerp(target, 0.3);
  const delta = blended.clone().sub(controls.target);
  moveCamera(camera.position.clone().add(delta), blended, false);
}

function moveCamera(pos, target, instant) {
  if (instant) {
    camera.position.copy(pos); controls.target.copy(target); controls.update(); camAnim = null; return;
  }
  camAnim = { p0: camera.position.clone(), t0: controls.target.clone(), p1: pos, t1: target, start: performance.now(), dur: 600 };
}

// ---------- interaction ----------
const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
renderer.domElement.addEventListener('pointermove', (e) => {
  if (!root || e.buttons) { ui.tooltip.hidden = true; return; }
  const r = renderer.domElement.getBoundingClientRect();
  pointer.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(root.children, false)
    .filter((h) => h.object.visible && !h.object.material.transparent);
  if (!hits.length) { ui.tooltip.hidden = true; return; }
  const p = parts[hits[0].object.userData.partIndex];
  ui.tooltip.textContent = `${p.name} (stap ${p.step + 1})`;
  ui.tooltip.style.left = `${e.clientX - r.left + 14}px`;
  ui.tooltip.style.top = `${e.clientY - r.top + 14}px`;
  ui.tooltip.hidden = false;
});
renderer.domElement.addEventListener('pointerleave', () => { ui.tooltip.hidden = true; });

ui.prev.addEventListener('click', () => showStep(current - 1));
ui.next.addEventListener('click', () => showStep(current + 1));
ui.slider.addEventListener('input', () => showStep(Number(ui.slider.value) - 1, { animate: false }));
ui.ghost.addEventListener('change', () => showStep(current, { animate: false }));
ui.focus.addEventListener('click', focusNew);
ui.reset.addEventListener('click', () => frameAll(false, visibleBox()));
window.addEventListener('keydown', (e) => {
  if (e.target.closest('input, select, textarea')) return;
  if (e.key === 'ArrowRight' || e.key === 'PageDown') { e.preventDefault(); showStep(current + 1); }
  if (e.key === 'ArrowLeft' || e.key === 'PageUp') { e.preventDefault(); showStep(current - 1); }
});

function parseHash() {
  const [g, s, f] = location.hash.replace('#', '').split('/');
  return { gripper: GRIPPERS.some((x) => x.id === g) ? g : GRIPPERS[0].id, step: s ? Number(s) - 1 : 0, fingers: f === '3' ? 3 : 2 };
}
window.addEventListener('hashchange', () => {
  const h = parseHash();
  if (h.fingers !== fingerCount) setFingers(h.fingers, { refresh: !!cfg && h.gripper === cfg.id });
  if (!cfg || h.gripper !== cfg.id) loadGripper(h.gripper, h.step);
  else if (h.step !== current) showStep(h.step, { animate: false });
});
ui.fingers.forEach((r) => r.addEventListener('change', () => { if (r.checked) setFingers(Number(r.value)); }));

for (const g of GRIPPERS) {
  const b = document.createElement('button');
  b.type = 'button'; b.textContent = g.label; b.dataset.id = g.id;
  b.addEventListener('click', () => { if (!cfg || cfg.id !== g.id) loadGripper(g.id, 0); });
  ui.select.append(b);
}

// ---------- render loop ----------
const ease = (t) => 1 - Math.pow(1 - t, 3);
renderer.setAnimationLoop((now) => {
  for (let i = flights.length - 1; i >= 0; i--) {
    const f = flights[i];
    const t = Math.min(Math.max((now - f.start) / FLY_MS, 0), 1);
    const off = f.offset.clone().multiplyScalar(1 - ease(t));
    f.part.mesh.matrix.makeTranslation(off.x, off.y, off.z).multiply(f.part.base);
    if (t >= 1) flights.splice(i, 1);
  }
  for (let i = flashes.length - 1; i >= 0; i--) {
    const f = flashes[i];
    const t = (now - f.start) / 1200;
    if (t < 0) continue;
    const m = f.part.mesh.material;
    if (t >= 1) {
      m.emissiveIntensity = f.part.step === current ? NEW_GLOW : 0;
      if (f.part.step !== current) m.emissive.setHex(0x000000);
      flashes.splice(i, 1);
    } else {
      m.emissive.copy(NEW_COLOR);
      m.emissiveIntensity = NEW_GLOW + 0.7 * Math.abs(Math.sin(t * Math.PI * 3));
    }
  }
  if (camAnim) {
    const t = Math.min((now - camAnim.start) / camAnim.dur, 1);
    const k = ease(t);
    camera.position.lerpVectors(camAnim.p0, camAnim.p1, k);
    controls.target.lerpVectors(camAnim.t0, camAnim.t1, k);
    if (t >= 1) camAnim = null;
  }
  controls.update();
  renderer.render(scene, camera);
});

resize();
const start = parseHash();
setFingers(start.fingers, { refresh: false });
loadGripper(start.gripper, start.step);
