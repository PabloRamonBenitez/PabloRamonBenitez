// Algoritmo de dos clics (mismo que dos_clics.py). Función pura: gris Float32Array (w×h), clics p1, p2 en píxeles de esa imagen.
function medirPlantas(gray, w, h, p1, p2, nForzado) {
  const [A, B] = p1[1] <= p2[1] ? [p1, p2] : [p2, p1];
  const d = Math.hypot(B[0] - A[0], B[1] - A[1]);
  if (d < 10) return { error: "Los clics están demasiado juntos." };
  const xc = (A[0] + B[0]) / 2, half = Math.max(4, Math.round(0.12 * d));
  const a = Math.max(0, Math.round(xc - half)), b = Math.min(w, Math.round(xc + half) + 1);
  const ya = Math.max(0, Math.round(A[1] - 0.15 * d)), yb = Math.min(h, Math.round(B[1] + 0.15 * d) + 1);
  const n0 = yb - ya, q = new Float64Array(n0);
  for (let y = ya; y < yb; y++) { let s = 0; for (let x = a; x < b; x++) s += gray[y * w + x]; q[y - ya] = s / (b - a); }
  { const t = Float64Array.from(q); for (let i = 1; i < n0 - 1; i++) q[i] = 0.25 * t[i - 1] + 0.5 * t[i] + 0.25 * t[i + 1]; }   // suavizado ligero (sustituye al desenfoque previo)
  const win = Math.max(5, Math.round(d / 3)), r = Math.floor(win / 2), qq = new Float64Array(n0);
  for (let i = 0; i < n0; i++) { let s = 0, c = 0; for (let j = Math.max(0, i - r); j <= Math.min(n0 - 1, i + r); j++) { s += q[j]; c++; } qq[i] = q[i] - s / c; }
  let m = 0; for (const v of qq) m += v; m /= n0; for (let i = 0; i < n0; i++) qq[i] -= m;
  const hi = Math.min(n0 - 1, Math.round(d / 2 * 1.2)), lo = Math.max(3, Math.round(d / 14 * 0.8)), ac = new Float64Array(hi + 2);
  for (let k = 0; k <= hi + 1; k++) { let s = 0; for (let i = 0; i + k < n0; i++) s += qq[i] * qq[i + k]; ac[k] = s; }
  const ac0 = ac[0] || 1; for (let k = 0; k < ac.length; k++) ac[k] /= ac0;
  const picos = []; for (let k = Math.max(1, lo); k <= hi; k++) if (ac[k] > ac[k - 1] && ac[k] >= ac[k + 1] && ac[k] > 0.05) picos.push(k);
  let n, P = null, conf = null;
  if (nForzado) n = nForzado;
  else if (picos.length) { const top = Math.max(...picos.map(k => ac[k])); P = picos.find(k => ac[k] >= 0.6 * top); conf = ac[P]; n = Math.max(1, Math.round(d / P)); }
  else return { error: "No se ve un patrón repetido entre los clics. Prueba a hacer clic en el centro del cuerpo, sobre dos forjados." };
  const forjados = []; for (let i = 0; i <= n; i++) forjados.push([A[0] + (B[0] - A[0]) * i / n, A[1] + (B[1] - A[1]) * i / n]);
  return { plantas: n, paso: d / n, periodo: P, confianza: conf, forjados, d };
}
if (typeof module !== "undefined") module.exports = { medirPlantas };
