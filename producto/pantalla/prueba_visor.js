// Prueba del visor de edificios (visor.html) en un Chromium real, con three.js servido desde una copia local y la base de datos y las
// descargas simuladas. Ver LEEME.md. Escribe SALIDA/test.html (la página dentro de un documento completo, como al publicarla) y espera
// SALIDA servida en localhost:PUERTO. Imprime lo comprobado en JSON, guarda capturas y sale con error si algo falla.
// Uso: THREE_DIR=.../package/ [PUERTO=8766] node pantalla/prueba_visor.js SALIDA DIR_CAPTURAS
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path'); const zlib = require('zlib');
const SALIDA = process.argv[2], CAPT = process.argv[3], T = process.env.THREE_DIR, PUERTO = process.env.PUERTO || '8766';
if (!SALIDA || !CAPT || !T) { console.error('Uso: THREE_DIR=.../package/ node pantalla/prueba_visor.js SALIDA DIR_CAPTURAS (SALIDA servida en localhost:' + PUERTO + ')'); process.exit(2); }
fs.mkdirSync(CAPT, { recursive: true });
const ESQUELETO = ['<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover">'
  + '<style>:root{color-scheme:light}body{margin:0;font:14px system-ui,sans-serif}img{max-width:100%}[hidden]{display:none!important}</style></head><body>', '</body></html>'];
fs.writeFileSync(path.join(SALIDA, 'test.html'), ESQUELETO[0] + fs.readFileSync(path.join(SALIDA, 'visor.html'), 'utf8') + ESQUELETO[1]);
const DATOS = JSON.parse(fs.readFileSync(path.join(SALIDA, 'datos.json'), 'utf8'));
const URL = `http://localhost:${PUERTO}/test.html`;
const SIN_DB = 'En esta vista no se pueden guardar las medidas; escríbelas en el chat.';

// La base de datos (colección, add, orderBy, onSnapshot, doc().update/delete) y las descargas, simuladas. use() responde más tarde, nunca
// en la primera pasada del script, como en el visor de verdad.
const SIMULADO = `(() => {
  const docs = {}, subs = []; let n = 0; window.__colecciones = [];
  const snap = () => { const ds = Object.entries(docs).map(([id, d]) => ({ id, exists: true, data: () => d, metadata: { fromCache: false, hasPendingWrites: false } }))
    .sort((a, b) => a.data().creada - b.data().creada); return { docs: ds, size: ds.length, empty: !ds.length, metadata: { fromCache: false, hasPendingWrites: false }, docChanges: () => [] }; };
  const emitir = () => subs.forEach(f => f(snap()));
  const coll = { orderBy: () => coll, onSnapshot: f => { subs.push(f); window.__subs = subs.length; setTimeout(() => f(snap()), 0); return () => {}; },
    add: async d => { const id = 'm' + (++n); docs[id] = JSON.parse(JSON.stringify(d)); setTimeout(emitir, 0); return { id }; },
    doc: id => ({ update: async p => { Object.assign(docs[id], p); emitir(); }, delete: async () => { delete docs[id]; emitir(); } }) };
  window.__db = docs; window.__emitir = emitir; window.__subs = 0; window.__descargas = []; window.__rechazar = null;
  const db = { collection: c => { window.__colecciones.push(c); return coll; } };
  const dl = { save: async ({ filename, data }) => {
    const u = new Uint8Array(await data.arrayBuffer()), rechazo = window.__rechazar; window.__rechazar = null;
    window.__descargas.push({ filename, n: u.length, bytes: Array.from(u), rechazo });
    if (rechazo) throw { code: rechazo, message: 'simulado' };
    return { status: 'saved' };
  } };
  window.claude = { use: name => new Promise(res => setTimeout(() => res(name === 'db' ? db : name === 'downloads' ? dl : null), 50)) };
})();`;

const r = {}, fallos = [], errores = [];
const comprueba = (ok, que) => { if (!ok) fallos.push(que); return ok; };
async function abrir(b, ancho, alto, { simular = true, oscuro = false } = {}) {
  const ctx = await b.newContext({ viewport: { width: ancho, height: alto }, deviceScaleFactor: 1, colorScheme: oscuro ? 'dark' : 'light' }); const p = await ctx.newPage();
  p.on('pageerror', e => errores.push(`${ancho}px pageerror: ${e.message}`));
  p.on('console', m => { if (m.type() === 'error') errores.push(`${ancho}px console: ${m.text()}`); });
  await p.route(/cdn\.jsdelivr\.net\/npm\/three@0\.128\.0\/(.*)/, rt => rt.fulfill({ path: path.join(T, rt.request().url().split('0.128.0/')[1]), contentType: 'application/javascript' }));
  await p.route(/fonts\.(googleapis|gstatic)\.com/, rt => rt.fulfill({ body: '', contentType: 'text/css' }));
  await p.route(/favicon\.ico/, rt => rt.fulfill({ status: 204, body: '' }));
  if (simular) await p.addInitScript(SIMULADO);
  await p.goto(URL);
  await p.waitForFunction(() => window.__visor && window.__visor.listo, null, { timeout: 20000 });
  return p;
}
const estado = p => p.evaluate(() => window.__visor.estado());
const captura = (p, n) => p.screenshot({ path: path.join(CAPT, n + '.png') });
const desborda = p => p.evaluate(() => {                 // nada más ancho que la pantalla, salvo dentro de algo que recorta o se desplaza
  const W = document.documentElement.clientWidth, malos = [];
  if (document.documentElement.scrollWidth > W) malos.push('scrollWidth ' + document.documentElement.scrollWidth + ' > ' + W);
  for (const e of document.body.querySelectorAll('*')) {
    if (e.closest('[hidden]') || e.closest('svg')) continue;
    let a = e.parentElement, dentro = false;
    while (a && a !== document.body) { if (getComputedStyle(a).overflowX !== 'visible') { dentro = true; break; } a = a.parentElement; }
    if (dentro) continue;
    const q = e.getBoundingClientRect(); if (q.width && (q.right > W + 0.5 || q.left < -0.5)) malos.push(`${e.id || e.className || e.tagName}: ${Math.round(q.left)}..${Math.round(q.right)}`);
  }
  return malos.slice(0, 6);
});
const botonesBajos = p => p.evaluate(() => [...document.querySelectorAll('button,select,input[type=text],summary')]
  .filter(b => b.offsetParent && !b.closest('[hidden]')).map(b => [b.textContent.trim().slice(0, 24) || b.id, Math.round(b.getBoundingClientRect().height)]).filter(([, h]) => h < 44));
async function moverCorte(p, fraccion) {
  await p.evaluate(f => { const s = document.getElementById('deslizador'); s.value = String(+s.min + f * (+s.max - +s.min)); s.dispatchEvent(new Event('input', { bubbles: true })); }, fraccion);
  return estado(p);
}
function plataforma() {                                    // el edificio con «Plataforma de las salas» y los dos extremos de su diámetro arriba
  const ed = DATOS.edificios.find(e => e.piezas.some(q => q.nombre === 'Plataforma de las salas'));
  if (!ed) return null;
  const pz = ed.piezas.find(q => q.nombre === 'Plataforma de las salas'), v = pz.malla.v, P = [];
  for (let i = 0; i < v.length; i += 3) P.push([v[i], v[i + 1], v[i + 2]]);
  const zt = Math.max(...P.map(q => q[2])), arriba = P.filter(q => Math.abs(q[2] - zt) < 1e-6);
  const a = arriba.reduce((m, q) => q[0] < m[0] ? q : m), b = arriba.reduce((m, q) => q[0] > m[0] ? q : m);
  const xc = (Math.min(...P.map(q => q[0])) + Math.max(...P.map(q => q[0]))) / 2, yc = (Math.min(...P.map(q => q[1])) + Math.max(...P.map(q => q[1]))) / 2;
  return { ed, pz, a, b, dentro: [xc + 0.9 * (b[0] - xc), yc, zt] };
}
function revisaZip(bytes) {
  const u = Buffer.from(bytes), nl = u.readUInt16LE(26), xl = u.readUInt16LE(28), tam = u.readUInt32LE(18), datos = u.subarray(30 + nl + xl, 30 + nl + xl + tam);
  return { firma: u.readUInt32LE(0) === 0x04034b50, metodo: u.readUInt16LE(8), nombre: u.subarray(30, 30 + nl).toString('utf8'), crc: zlib.crc32 ? zlib.crc32(datos) === u.readUInt32LE(14) : 'sin zlib.crc32',
           triangulos: datos.readUInt32LE(80), stl: datos.length === 84 + 50 * datos.readUInt32LE(80), fin: u.readUInt32LE(u.length - 22) === 0x06054b50 };
}

(async () => {
  const b = await chromium.launch();
  /* ---------------- portátil, 1280 × 800 */
  let p = await abrir(b, 1280, 800);
  r.inicial = (await estado(p)).edificio; comprueba(r.inicial === DATOS.edificios[0].id, 'el edificio inicial es el primero de datos.json');
  r.botones = await p.locator('#edificios button').count(); comprueba(r.botones === DATOS.edificios.length, 'un botón por edificio');
  r.edificios = [];
  for (const [i, e] of DATOS.edificios.entries()) {
    await p.click(`#edificios button >> nth=${i}`); await p.waitForTimeout(150);
    const s = await estado(p), caj = await p.locator('#cajEd').innerText(), frase = await p.locator('#frase').innerText();
    r.edificios.push({ id: s.edificio, piezas: s.piezas, cajetin: caj });
    comprueba(s.edificio === e.id && s.piezas === e.piezas.length, `cambia al edificio ${i + 1} con todas sus piezas`);
    comprueba(frase === e.frase && caj.length > 0, `frase y cajetín del edificio ${i + 1}`);
    await captura(p, `escritorio_3d_${i + 1}`);
  }
  const PL = plataforma(); comprueba(PL, 'hay un edificio con «Plataforma de las salas»');
  await p.click(`#edificios button[data-id="${PL.ed.id}"]`); await p.waitForTimeout(150);
  // planta, con el corte que se mueve
  await p.click('#modos [data-modo="planta"]'); await p.waitForTimeout(150);
  let s = await estado(p); r.planta = { corte: s.corte, tapas: s.tapas };
  comprueba(s.modo === 'planta' && await p.locator('#deslizador').isVisible(), 'planta con deslizador');
  comprueba(s.tapas.lazos > 0 && s.tapas.abiertos === 0, 'la planta corta piezas y todos los lazos cierran');
  await captura(p, 'escritorio_planta');
  s = await moverCorte(p, 0.03); r.planta.bajo = { corte: s.corte, tapas: s.tapas, texto: await p.locator('#valorCorte').innerText() };
  comprueba(s.corte !== r.planta.corte && s.tapas.lazos > 0 && s.tapas.abiertos === 0 && /,\d\d m$/.test(r.planta.bajo.texto), 'el deslizador mueve el corte (valor en metros con coma)');
  await captura(p, 'escritorio_planta_baja');
  s = await moverCorte(p, 1); comprueba(s.tapas.lazos === 0, 'con el corte arriba del todo no se corta nada (planta de cubiertas)');
  await p.evaluate(v => { const e = document.getElementById('deslizador'); e.value = String(v); e.dispatchEvent(new Event('input', { bubbles: true })); }, r.planta.corte);
  comprueba((await estado(p)).corte === r.planta.corte, 'el corte vuelve a su altura de partida');       // se mide con las salas cortadas: lo difícil para el enganche
  // medir el diámetro de la plataforma con dos clics
  await p.click('#bMedir'); await p.click('#bEncuadrar'); await p.waitForTimeout(150);
  for (const q of [PL.a, PL.b]) { const xy = await p.evaluate(q => window.__visor.aPantalla(q), q); await p.mouse.click(xy.x, xy.y); await p.waitForTimeout(80); }
  s = await estado(p); r.medida = { ...s.medida, lectura: await p.locator('#lectura').innerText(), cota: await p.locator('#cota').innerText(), W: PL.pz.medidas.find(m => m.variable === 'W') };
  comprueba(s.medida && s.medida.d > 45.3 && s.medida.d < 46.6 && Math.abs(s.medida.h - s.medida.d) < 0.5, 'la plataforma mide unos 46 m en planta');
  comprueba(/m$/.test(r.medida.cota) && r.medida.lectura.includes('Horizontal') && r.medida.lectura.includes('Vertical'), 'la cota y la lectura dicen metros, horizontal y vertical');
  await captura(p, 'escritorio_medida');
  // tocar una pieza: su ficha
  await p.click('#bMedir');
  const xy = await p.evaluate(q => window.__visor.aPantalla(q), PL.dentro); await p.mouse.click(xy.x, xy.y); await p.waitForTimeout(150);
  s = await estado(p); const ficha = await p.locator('#ficha').innerText();
  r.ficha = { seleccion: s.seleccion, texto: ficha.slice(0, 260) };
  comprueba(s.seleccion === PL.pz.id && ficha.includes('Plataforma de las salas') && ficha.includes('Medidas') && ficha.includes('Dónde está') && ficha.includes('Cuánto mide')
    && ficha.includes('A qué altura empieza') && ficha.includes('Fuentes:') && ficha.includes(' ± ') && (!PL.pz.siguiente || ficha.includes('Lo siguiente')) && (!PL.pz.quien_dicho || ficha.includes('Quién')),
    'al tocar la pieza sale su ficha: estado, las tres preguntas, medidas con margen y fuentes, lo siguiente y quién');
  await captura(p, 'escritorio_ficha');
  await p.click('#ficha button:has-text("Cerrar")'); comprueba(!(await p.locator('#ficha').isVisible()) && (await estado(p)).seleccion === null, 'la ficha se cierra');
  // color según
  r.colores = [];
  for (const v of ['posicion', 'altura', 'estado', 'tamano']) { await p.selectOption('#colorSegun', v); r.colores.push([(await estado(p)).color, (await p.locator('#leyenda .t').innerText())]); }
  comprueba(r.colores.every(([c]) => c) && r.colores[3][1] === 'Lo que mide', 'el selector de color cambia la leyenda');
  // alzados y secciones
  await p.click('#modos [data-modo="alzado"]');
  const NOMBRE_ALZADO = { este: 'derecho', norte: 'de atrás', oeste: 'izquierdo', sur: 'de frente' };      // como las caras del tablero, sin norte geográfico
  for (const a of ['este', 'norte', 'oeste', 'sur']) { await p.click(`#subAlzado [data-alzado="${a}"]`); comprueba((await estado(p)).alzado === a && (await p.locator('#cajVista').innerText()).toLowerCase().includes(NOMBRE_ALZADO[a]), `alzado ${NOMBRE_ALZADO[a]}`); }
  comprueba(await p.locator('#escBarra').isVisible(), 'el alzado tiene escala gráfica');
  await captura(p, 'escritorio_alzado');
  const escala = () => p.evaluate(() => [document.getElementById('escN').lastChild.textContent, document.getElementById('escBarra').style.width]);
  const escala1 = await escala();
  await p.mouse.move(400, 380); for (let i = 0; i < 16; i++) { await p.mouse.wheel(0, -120); await p.waitForTimeout(20); }      // OrbitControls: un paso por rueda
  await p.waitForTimeout(250); const escala2 = await escala();
  r.escala = [escala1, escala2, (await estado(p)).zoom]; comprueba(escala1[0] !== escala2[0] && r.escala[2] > 1.5, 'la escala gráfica sigue al zoom');
  await captura(p, 'escritorio_alzado_acercado');
  await p.click('#modos [data-modo="seccion"]'); await p.waitForTimeout(100);
  for (const e of ['x', 'y']) {
    await p.click(`#subSeccion [data-eje="${e}"]`); s = await estado(p);
    comprueba(s.eje === e && s.tapas.lazos > 0 && s.tapas.abiertos === 0, 'sección ' + e + ' con poché cerrada');
    const s2 = await moverCorte(p, 0.45); comprueba(s2.corte !== s.corte && s2.tapas.abiertos === 0, 'la sección ' + e + ' se mueve');
  }
  await p.click('#subSeccion [data-eje="y"]'); await captura(p, 'escritorio_seccion');
  await p.click('#bVolteo'); s = await estado(p); comprueba(s.volteo && s.tapas.abiertos === 0, 'la sección se mira desde el otro lado');
  await captura(p, 'escritorio_seccion_otro_lado');
  r.secciones = s.tapas;
  // la ficha de una pieza que no sale en 3D, desde «Qué le queda»
  const conFuera = DATOS.edificios.find(e => e.fuera.length);
  if (conFuera) {
    await p.click(`#edificios button[data-id="${conFuera.id}"]`); await p.click('#fuera button:has-text("Ver ficha") >> nth=0'); await p.waitForTimeout(100);
    r.fichaFuera = (await p.locator('#ficha').innerText()).slice(0, 160);
    comprueba(r.fichaFuera.includes(conFuera.fuera[0].nombre) && r.fichaFuera.includes('No sale en 3D: falta'), 'una pieza sin dibujar tiene ficha con lo que le falta');
    await captura(p, 'escritorio_ficha_sin_dibujar');
  }
  // las medidas de Google Earth, en la base de datos simulada
  const conPasos = DATOS.edificios.find(e => e.para_ti.length);
  comprueba(conPasos, 'algún edificio tiene pasos para Google Earth');
  await p.click(`#edificios button[data-id="${conPasos.id}"]`);
  await p.waitForFunction(() => window.__visor.estado().db === 'conectada');
  const paso = conPasos.para_ti[0];
  await p.fill('#paso0m', 'abc'); await p.click('#pasos form.paso >> nth=0 >> button[type=submit]');
  r.invalida = await p.locator('#pasos form.paso >> nth=0 >> .paso-msg').innerText();
  comprueba(r.invalida.startsWith('Escribe') && (await p.evaluate(() => Object.keys(window.__db).length)) === 0, 'un número mal escrito no se guarda');
  await p.fill('#paso0m', '12,5'); await p.fill('#paso0d', '0.3'); await p.fill('#paso0n', 'prueba'); await p.click('#pasos form.paso >> nth=0 >> button[type=submit]');
  await p.waitForFunction(() => Object.keys(window.__db).length === 1);
  const fila = await p.evaluate(() => Object.values(window.__db)[0]); r.fila = fila;
  comprueba(fila.edificio === conPasos.id && fila.paso === paso.id && fila.pieza === paso.pieza && fila.variable === paso.variable && fila.factor === paso.factor
    && fila.medido === 12.5 && fila.margen_medido === 0.3 && fila.nota === 'prueba' && fila.tipo === 'medida' && typeof fila.creada === 'number', 'la medida se guarda con todos sus campos (coma o punto)');
  await p.waitForFunction(() => document.querySelector('#guardadas').innerText.includes('Pendiente de recoger'));
  comprueba(await p.locator('#guardadas li button:has-text("Borrar")').count() === 1, 'una medida pendiente se puede borrar');
  await p.click('#pasos form.paso >> nth=0 >> button:has-text("Aquí no se puede")'); await p.fill('#paso0r', 'Lo tapa un árbol'); await p.click('#pasos form.paso >> nth=0 >> button:has-text("Guardar el motivo")');
  await p.waitForFunction(() => Object.keys(window.__db).length === 2);
  const nose = await p.evaluate(() => Object.values(window.__db).find(f => f.tipo === 'no_se_puede'));
  comprueba(nose && nose.motivo === 'Lo tapa un árbol' && nose.medido === null && nose.paso === paso.id, '«Aquí no se puede» se guarda con su motivo');
  await p.selectOption('#otraQue', 'alto'); await p.fill('#otraMedido', '3,25'); await p.click('#otra button[type=submit]');
  await p.waitForFunction(() => Object.keys(window.__db).length === 3);
  const otra = await p.evaluate(() => Object.values(window.__db).find(f => f.paso === null));
  comprueba(otra && otra.variable === 'H' && otra.medido === 3.25 && otra.margen_medido === 0.5 && otra.pieza, '«Otra medida» se guarda (alto, margen por defecto 0,5)');
  await p.evaluate(() => { const [id] = Object.keys(window.__db); window.__db[id].recogida = '2026-12-06'; window.__emitir(); });
  await p.waitForFunction(() => document.querySelector('#guardadas').innerText.includes('Recogida'));
  r.guardadas = await p.locator('#guardadas').innerText();
  comprueba(await p.locator('#guardadas li button:has-text("Borrar")').count() === 2, 'una medida recogida ya no se puede borrar');
  await p.click('#guardadas li:has-text("Aquí no se puede") button:has-text("Borrar")');
  await p.waitForFunction(() => Object.keys(window.__db).length === 2);
  r.suscripciones = await p.evaluate(() => [window.__subs, [...new Set(window.__colecciones)]]);
  comprueba(r.suscripciones[0] === 1 && r.suscripciones[1].join() === 'medidas', 'una sola suscripción, a la colección «medidas»');
  await captura(p, 'escritorio_medidas_guardadas');
  await p.locator('#tuyo').scrollIntoViewIfNeeded(); await captura(p, 'escritorio_panel_tuyo');
  // descargas: STL en zip y la vista en PNG; un rechazo se dice una vez y no se reintenta
  await p.click(`#edificios button[data-id="${PL.ed.id}"]`); await p.click('#modos [data-modo="planta"]');
  comprueba(await p.locator('#bStl').isVisible() && await p.locator('#bPng').isVisible(), 'con descargas, los botones se ven');
  await p.click('#bStl'); await p.waitForFunction(() => window.__descargas.length === 1);
  const z = await p.evaluate(() => window.__descargas[0]); r.zip = { archivo: z.filename, ...revisaZip(z.bytes) };
  const caras = PL.ed.piezas.reduce((s, q) => s + q.malla.f.length / 3, 0);
  comprueba(r.zip.firma && r.zip.metodo === 0 && r.zip.crc === true && r.zip.stl && r.zip.fin && r.zip.triangulos === caras && r.zip.nombre.endsWith('.stl') && z.filename.endsWith('.zip'), 'el zip lleva un STL binario con todas las caras');
  await p.click('#bMedir');                                // la imagen lleva también la cota, la lectura, la leyenda y el cajetín
  for (const q of [PL.a, PL.b]) { const c = await p.evaluate(q => window.__visor.aPantalla(q), q); await p.mouse.click(c.x, c.y); await p.waitForTimeout(80); }
  await p.click('#bPng'); await p.waitForFunction(() => window.__descargas.length === 2);
  const png = await p.evaluate(() => window.__descargas[1]); r.png = { archivo: png.filename, bytes: png.n };
  comprueba(png.filename.endsWith('.png') && png.bytes.slice(0, 8).join() === '137,80,78,71,13,10,26,10' && png.n > 5000, 'la vista sale en PNG');
  fs.writeFileSync(path.join(CAPT, 'descarga_vista.png'), Buffer.from(png.bytes));
  await p.evaluate(() => { window.__rechazar = 'declined'; }); await p.click('#bPng'); await p.waitForFunction(() => window.__descargas.length === 3); await p.waitForTimeout(800);
  r.rechazo = [await p.locator('#estado').innerText(), await p.evaluate(() => window.__descargas.length)];
  comprueba(r.rechazo[0] === 'No se ha descargado.' && r.rechazo[1] === 3, 'si se rechaza la descarga se dice y no se reintenta');
  r.botonesBajos = await botonesBajos(p); comprueba(!r.botonesBajos.length, 'todos los controles miden al menos 44 px');
  await p.close();

  /* ---------------- móvil, 390 × 844 */
  p = await abrir(b, 390, 844);
  await captura(p, 'movil_inicio');
  r.movil = { desborda: await desborda(p), alto_hoja: await p.evaluate(() => Math.round(document.getElementById('hoja').getBoundingClientRect().height)) };
  const orden = await p.evaluate(() => ['.cab h1', '#edificios', '#hoja', '#herr', '#lado'].map(s => Math.round(document.querySelector(s).getBoundingClientRect().top)));
  r.movil.orden = orden;
  comprueba(!r.movil.desborda.length, 'móvil: nada se sale por los lados');
  comprueba(Math.abs(r.movil.alto_hoja - 0.6 * 844) < 12, 'móvil: el dibujo ocupa unos 60svh');
  comprueba(orden.every((t, i) => i === 0 || t > orden[i - 1]), 'móvil: título, edificios, dibujo, herramientas y paneles, en ese orden');
  await p.click(`#edificios button[data-id="${PL.ed.id}"]`); await p.click('#modos [data-modo="planta"]'); await p.waitForTimeout(150);
  await p.locator('#hoja').scrollIntoViewIfNeeded();
  const xym = await p.evaluate(q => window.__visor.aPantalla(q), PL.dentro); await p.mouse.click(xym.x, xym.y); await p.waitForTimeout(150);
  comprueba((await estado(p)).seleccion === PL.pz.id && await p.locator('#elegida').isVisible(), 'móvil: al tocar una pieza sale su nombre en el dibujo');
  await captura(p, 'movil_planta_pieza');
  await p.click('#elegida'); await p.waitForTimeout(200); await captura(p, 'movil_ficha');
  r.movil.botonesBajos = await botonesBajos(p); comprueba(!r.movil.botonesBajos.length, 'móvil: todos los controles miden al menos 44 px');
  await p.locator('#queda').scrollIntoViewIfNeeded(); await captura(p, 'movil_que_le_queda');
  await p.locator('#tuyo').scrollIntoViewIfNeeded(); await captura(p, 'movil_tuyo');
  await p.click('#modos [data-modo="seccion"]'); r.movil.desborda2 = await desborda(p); comprueba(!r.movil.desborda2.length, 'móvil: tampoco se sale con la sección abierta');
  await p.locator('#hoja').scrollIntoViewIfNeeded(); await captura(p, 'movil_seccion');
  await p.close();
  for (const [w, h] of [[400, 800], [700, 900]]) {
    p = await abrir(b, w, h); await p.click('#modos [data-modo="seccion"]');
    const d = await desborda(p); r['desborda_' + w] = d; comprueba(!d.length, `${w} px: nada se sale por los lados`);
    await captura(p, `ancho_${w}`); await p.close();
  }

  /* ---------------- sin base de datos ni descargas, y de noche */
  p = await abrir(b, 1280, 800, { simular: false });
  await p.waitForFunction(() => window.__visor.estado().db === 'no', null, { timeout: 15000 });
  r.sinDb = await p.locator('#avisoDb').innerText();
  comprueba(r.sinDb === SIN_DB && !(await p.locator('#bStl').isVisible()) && await p.locator('#otra button[type=submit]').isDisabled(), 'sin base de datos lo dice, y sin descargas no hay botones');
  await p.close();
  p = await abrir(b, 1280, 800, { oscuro: true }); await p.click('#modos [data-modo="planta"]'); await captura(p, 'escritorio_oscuro'); await p.close();

  r.errores = errores; comprueba(!errores.length, 'sin errores en la consola');
  r.fallos = fallos;
  console.log(JSON.stringify(r, null, 1));
  await b.close();
  fs.rmSync(path.join(SALIDA, 'test.html'), { force: true });       // que no se publique por descuido junto a visor.html y datos.json
  process.exit(fallos.length ? 1 : 0);
})().catch(e => {
  console.error('FALLO', e); console.log(JSON.stringify({ ...r, fallos, errores }, null, 1));
  fs.rmSync(path.join(SALIDA, 'test.html'), { force: true }); process.exit(1);
});
