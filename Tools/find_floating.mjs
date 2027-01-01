// Finds what hangs in the air in L_Strata: parts of a mesh that touch no other part of it, and things that touch nothing else of their place.
// Tools/run_scripts.sh export_touch has to run before, it writes Saved/Touch.
//
//   node Tools/find_floating.mjs meshes [name]          parts of a mesh, biggest first
//   node Tools/find_floating.mjs place <place> [...]    things in the level, biggest first. Several places run beside each other
//
// Two parts touch if an edge of one goes through a triangle of the other, or if they come closer than GAP. GAP=4 in the environment shows only what is clearly off. What moves is where it stands at the start.
import fs from 'node:fs'
import { spawn } from 'node:child_process'

const GAP = Number(process.env.GAP ?? 0.8) // cm
const SKIP = /Haze|Glow|Steam|Dust|Drops|Sparks|Backdrop|Wind|Far_|Sky|Mist_Sea|Water|Contact|Light|Lamp_Trail|Sphere|Drift|Shadow|Flame|Stacks_Lamp$|Cable_Line|Beam_Light/
const [, , what, ...names] = process.argv

const level = JSON.parse(fs.readFileSync('Saved/Touch/level.json', 'utf8'))
const bytes = fs.readFileSync('Saved/Touch/meshes.bin')
const data = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length)
let at = 0
const meshes = level.meshes.map(([name, points, corners]) => {
  const p = new Float32Array(data, at, points * 3)
  at += points * 12
  const t = new Int32Array(data, at, corners * 3)
  at += corners * 12
  return { name, p, t }
})

class Sets {
  constructor(n) { this.up = Int32Array.from({ length: n }, (_, i) => i) }
  find(i) { while (this.up[i] !== i) i = this.up[i] = this.up[this.up[i]]; return i }
  join(a, b) { a = this.find(a); b = this.find(b); if (a !== b) this.up[b] = a; return a !== b }
}

function box(p, tris) {
  const b = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity]
  for (let i = 0; i < tris.length; i++) for (let k = 0; k < 3; k++) {
    const v = p[3 * tris[i] + k]
    if (v < b[k]) b[k] = v
    if (v > b[k + 3]) b[k + 3] = v
  }
  return b
}
const near = (a, b, gap = GAP) => a[0] - gap <= b[3] && b[0] - gap <= a[3] && a[1] - gap <= b[4] && b[1] - gap <= a[4] && a[2] - gap <= b[5] && b[2] - gap <= a[5]
const size = (b) => Math.max(b[3] - b[0], b[4] - b[1], b[5] - b[2])

// Parts of a mesh: triangles that share a position
function parts(mesh) {
  if (mesh.parts) return mesh.parts
  const { p, t } = mesh
  const n = p.length / 3, same = new Map(), sets = new Sets(n)
  for (let i = 0; i < n; i++) {
    const key = `${Math.round(p[3 * i] * 50)},${Math.round(p[3 * i + 1] * 50)},${Math.round(p[3 * i + 2] * 50)}`
    const other = same.get(key)
    if (other === undefined) same.set(key, i); else sets.join(other, i)
  }
  for (let i = 0; i < t.length; i += 3) { sets.join(t[i], t[i + 1]); sets.join(t[i], t[i + 2]) }
  const found = new Map()
  for (let i = 0; i < t.length; i += 3) {
    const root = sets.find(t[i])
    if (!found.has(root)) found.set(root, [])
    found.get(root).push(t[i], t[i + 1], t[i + 2])
  }
  return (mesh.parts = [...found.values()].map((tris) => ({ p, tris: Int32Array.from(tris), box: box(p, tris) })))
}

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
const point = (p, i) => [p[3 * i], p[3 * i + 1], p[3 * i + 2]]

// Distance of a point to a triangle, after Ericson
function distance(p, a, b, c) {
  const ab = sub(b, a), ac = sub(c, a), ap = sub(p, a), d1 = dot(ab, ap), d2 = dot(ac, ap)
  const off = (q) => Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2])
  const mix = (o, d, t) => [o[0] + d[0] * t, o[1] + d[1] * t, o[2] + d[2] * t]
  if (d1 <= 0 && d2 <= 0) return off(a)
  const bp = sub(p, b), d3 = dot(ab, bp), d4 = dot(ac, bp)
  if (d3 >= 0 && d4 <= d3) return off(b)
  const vc = d1 * d4 - d3 * d2
  if (vc <= 0 && d1 >= 0 && d3 <= 0) return off(mix(a, ab, d1 / (d1 - d3)))
  const cp = sub(p, c), d5 = dot(ab, cp), d6 = dot(ac, cp)
  if (d6 >= 0 && d5 <= d6) return off(c)
  const vb = d5 * d2 - d1 * d6
  if (vb <= 0 && d2 >= 0 && d6 <= 0) return off(mix(a, ac, d2 / (d2 - d6)))
  const va = d3 * d6 - d5 * d4
  if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) return off(mix(b, sub(c, b), (d4 - d3) / (d4 - d3 + (d5 - d6))))
  const w = 1 / (va + vb + vc)
  return off(mix(mix(a, ab, vb * w), ac, vc * w))
}

function through(o, e, a, b, c) { // does the edge from o to e go through the triangle?
  const d = sub(e, o), ab = sub(b, a), ac = sub(c, a), h = cross(d, ac), det = dot(ab, h)
  if (Math.abs(det) < 1e-9) return false
  const s = sub(o, a), u = dot(s, h) / det
  if (u < 0 || u > 1) return false
  const q = cross(s, ab), v = dot(d, q) / det
  if (v < 0 || u + v > 1) return false
  const t = dot(ac, q) / det
  return t >= 0 && t <= 1
}

function touch(A, B) {
  const inside = (part, other) => { // triangles of `part` near the box of the other one
    const found = []
    const { p, tris } = part, b = other.box
    for (let i = 0; i < tris.length; i += 3) {
      const q = [point(p, tris[i]), point(p, tris[i + 1]), point(p, tris[i + 2])]
      const c = [0, 1, 2].map((k) => Math.min(q[0][k], q[1][k], q[2][k])).concat([0, 1, 2].map((k) => Math.max(q[0][k], q[1][k], q[2][k])))
      if (near(c, b)) found.push([q, c])
    }
    return found
  }
  const a = inside(A, B)
  if (!a.length) return false
  const b = inside(B, A)
  for (const [s, c] of a) for (const [t, d] of b) {
    if (!near(c, d)) continue
    for (let k = 0; k < 3; k++) {
      if (through(s[k], s[(k + 1) % 3], ...t) || through(t[k], t[(k + 1) % 3], ...s)) return true
      if (distance(s[k], ...t) < GAP || distance(t[k], ...s) < GAP) return true
    }
  }
  return contains(A, B) || contains(B, A)
}

function contains(A, B) { // a small part wholly inside a closed one holds on to it as well
  if (!near(A.box, B.box, 0) || size(A.box) > size(B.box)) return false
  const o = point(A.p, A.tris[0]), e = [o[0] + 1e5, o[1] + 313, o[2] + 727]
  let n = 0
  for (let i = 0; i < B.tris.length; i += 3) if (through(o, e, point(B.p, B.tris[i]), point(B.p, B.tris[i + 1]), point(B.p, B.tris[i + 2]))) n++
  return n % 2 === 1
}

// Joins everything that touches. A grid keeps it quick
function groups(list) {
  const sets = new Sets(list.length)
  const order = list.map((_, i) => i).sort((i, j) => list[i].box[0] - list[j].box[0])
  let open = []
  for (const i of order) {
    const b = list[i].box
    open = open.filter((j) => list[j].box[3] >= b[0] - GAP)
    for (const j of open) if (near(list[j].box, b) && sets.find(i) !== sets.find(j) && touch(list[i], list[j])) sets.join(i, j)
    open.push(i)
  }
  const found = new Map()
  list.forEach((_, i) => { const r = sets.find(i); found.has(r) ? found.get(r).push(i) : found.set(r, [i]) })
  return [...found.values()]
}

const whole = (boxes) => boxes.reduce((a, b) => [0, 1, 2].map((k) => Math.min(a[k], b[k])).concat([3, 4, 5].map((k) => Math.max(a[k], b[k]))))
const say = (b) => `${[0, 1, 2].map((k) => Math.round(b[k + 3] - b[k])).join(' x ')} at ${[0, 1, 2].map((k) => Math.round((b[k] + b[k + 3]) / 2)).join(', ')}`

if (what === 'meshes') {
  for (const mesh of meshes) {
    if (names.length ? !names.includes(mesh.name) : SKIP.test(mesh.name)) continue
    const list = parts(mesh)
    if (list.length < 2 || list.length > 6000) { if (list.length > 6000) console.log(`${mesh.name}: ${list.length} parts, skipped`); continue }
    const found = groups(list).map((g) => whole(g.map((i) => list[i].box))).sort((a, b) => size(b) - size(a))
    if (found.length > 1) console.log(`${mesh.name}: ${found.length} groups. ${found.slice(0, 7).map(say).join(' | ')}`)
  }
} else if (names.length > 1) {
  const queue = [...names]
  const next = async () => { while (queue.length) { const n = queue.shift(); await new Promise((done) => {
    const out = fs.openSync(`Saved/Touch/${n}.txt`, 'w')
    spawn(process.execPath, ['--max-old-space-size=8000', process.argv[1], 'place', n], { stdio: ['ignore', out, out] }).on('exit', done)
  }); console.log(n, fs.readFileSync(`Saved/Touch/${n}.txt`, 'utf8').split('\n').length - 1) } }
  await Promise.all(Array.from({ length: 6 }, next))
} else {
  const list = []
  for (const [place, label, , n, found] of level.actors) {
    const mesh = meshes[n]
    if (place !== names[0] || SKIP.test(mesh.name) || SKIP.test(label)) continue
    mesh.solid ??= groups(parts(mesh)).map((g) => { const tris = Int32Array.from(g.flatMap((i) => [...parts(mesh)[i].tris])); return { tris, box: box(mesh.p, tris) } })
    found.forEach((m, i) => {
      for (const g of mesh.solid) {
        const used = [...new Set(g.tris)], index = new Map(used.map((v, k) => [v, k])), p = new Float32Array(used.length * 3)
        used.forEach((v, k) => { for (let j = 0; j < 3; j++) p[3 * k + j] = mesh.p[3 * v] * m[j] + mesh.p[3 * v + 1] * m[3 + j] + mesh.p[3 * v + 2] * m[6 + j] + m[9 + j] })
        const tris = Int32Array.from(g.tris, (v) => index.get(v))
        list.push({ p, tris, box: box(p, tris), name: `${label}${found.length > 1 ? ` #${i}` : ''} [${mesh.name}]` })
      }
    })
  }
  const found = groups(list).map((g) => [whole(g.map((i) => list[i].box)), g]).sort((a, b) => size(b[0]) - size(a[0]))
  for (const [b, g] of found.slice(1)) console.log(`${say(b)}: ${[...new Set(g.map((i) => list[i].name))].slice(0, 4).join(', ')}${g.length > 4 ? ` and ${g.length - 4} more` : ''}`)
}
