// Prueba de la Mesa del edificio (antes: python3 pantalla/preparar_prueba_mesa.py; después: node pantalla/prueba_mesa.js DIR_CAPTURAS). Ver LEEME.md.
// Qué mira: cuatro visores, dibujar en todas las fotos, varias fotos por visor, escala, pieza, referencia, altura, 3D, guardar, colocar los visores.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const H = path.join(__dirname, '_prueba_mesa');
const SITE = H + '/site', OUT = process.argv[2] || (H + '/capturas');
fs.mkdirSync(OUT, { recursive: true });
const TIPOS = { '.html': 'text/html', '.js': 'application/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp' };
const MOCK = `
(() => {
  window.__db = {}; const subs = {}, csubs = {};
  const snap = p => { const d = window.__db[p]; return { id: p.split('/').pop(), exists: !!d, data: () => d ? JSON.parse(JSON.stringify(d)) : undefined, metadata: { fromCache: false, hasPendingWrites: false } }; };
  const avisar = p => { (subs[p] || []).forEach(cb => setTimeout(() => cb(snap(p)), 0)); Object.keys(csubs).forEach(c => { if (p.startsWith(c + '/')) csubs[c].forEach(f => setTimeout(f, 0)); }); };
  const db = {
    doc(p) { return { id: p.split('/').pop(), path: p, get: async () => snap(p),
      set: async d => { window.__db[p] = JSON.parse(JSON.stringify(d)); avisar(p); },
      update: async d => { window.__db[p] = Object.assign(window.__db[p] || {}, JSON.parse(JSON.stringify(d))); avisar(p); },
      delete: async () => { delete window.__db[p]; avisar(p); },
      onSnapshot(cb) { (subs[p] = subs[p] || []).push(cb); setTimeout(() => cb(snap(p)), 0); return () => { subs[p] = subs[p].filter(x => x !== cb); }; } }; },
    collection(c) { return { path: c, doc: id => db.doc(c + '/' + id),
      onSnapshot(cb) { const f = () => cb({ docs: Object.keys(window.__db).filter(k => k.startsWith(c + '/') && k.split('/').length === c.split('/').length + 1).map(snap), size: 0, empty: false, docChanges: () => [], metadata: {} });
        (csubs[c] = csubs[c] || []).push(f); setTimeout(f, 0); return () => {}; } }; } };
  const assets = { upload: async b => ({ id: 'ab' + Math.random().toString(16).slice(2, 12).padEnd(30, '0'), url: '', sizeBytes: b.size, contentType: b.type }) };
  const downloads = { save: async r => { window.__descarga = { filename: r.filename, n: r.data.length, cab: Array.from(r.data.slice(0, 4)), texto: new TextDecoder().decode(r.data), b64: btoa(Array.from(r.data, c => String.fromCharCode(c)).join('')) }; return { status: 'saved' }; } };
  window.claude = { use: async n => n === 'db' ? db : n === 'assets' ? assets : n === 'downloads' ? downloads : null };
})();`;

(async () => {
  const browser = await chromium.launch();
  const errores = [];
  async function pagina(vp, extra = {}) {
    const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1, ...extra });
    const page = await ctx.newPage();
    page.on('pageerror', e => errores.push('pageerror: ' + e.message));
    page.on('console', m => { if (m.type() === 'error') errores.push('console: ' + m.text()); });
    await page.addInitScript(MOCK);
    await page.route('**/*', async route => {
      const u = new URL(route.request().url());
      if (u.hostname === 'fonts.googleapis.com') return route.fulfill({ status: 200, contentType: 'text/css', body: '' });
      if (u.hostname === 'cdn.jsdelivr.net') return route.fulfill({ status: 200, contentType: 'application/javascript', body: fs.readFileSync(H + '/vendor/' + path.basename(u.pathname)) });
      if (u.pathname.startsWith('/_blob/')) return route.fulfill({ status: 200, contentType: 'image/jpeg', body: fs.readFileSync(SITE + '/g/instituto/inst5.jpg') });
      let f = SITE + decodeURIComponent(u.pathname); if (f.endsWith('/')) f += 'index.html';
      if (!fs.existsSync(f)) return route.fulfill({ status: 404, body: 'no' });
      route.fulfill({ status: 200, contentType: TIPOS[path.extname(f)] || 'application/octet-stream', body: fs.readFileSync(f) });
    });
    await page.goto('http://mesa.test/index.html');
    await page.waitForFunction(() => window.__mesa && window.__mesa.VP.img, null, { timeout: 15000 });
    await page.waitForTimeout(500);
    return page;
  }
  const E = p => p.evaluate(() => JSON.parse(JSON.stringify(window.__mesa.E)));
  const ok = (c, t) => { console.log((c ? 'OK   ' : 'FALLA') + ' ' + t); if (!c) process.exitCode = 1; };

  const page = await pagina({ width: 1440, height: 900 });
  const bb = id => page.locator('#' + id).boundingBox();
  const lienzo = async id => page.locator('#' + id + ' canvas').boundingBox();
  let P = await lienzo('lPlanta'), A = await lienzo('lAlzado'), Q = await lienzo('lPersp');
  const en = (R, fx, fy) => page.mouse.click(R.x + R.width * fx, R.y + R.height * fy);
  const arrastreEn = async (R, pts) => { await page.mouse.move(R.x + R.width * pts[0][0], R.y + R.height * pts[0][1]); await page.mouse.down();
    for (const [fx, fy] of pts.slice(1)) await page.mouse.move(R.x + R.width * fx, R.y + R.height * fy, { steps: 4 }); await page.mouse.up(); };

  // los cuatro visores, dos por dos
  const [bP, bA, bQ, b3] = await Promise.all(['vPlanta', 'vAlzado', 'vPersp', 'v3D'].map(bb));
  ok(Math.abs(bP.y - bA.y) < 2 && Math.abs(bQ.y - b3.y) < 2 && bQ.y > bP.y && Math.abs(bP.x - bQ.x) < 2, 'cuatro visores, dos por dos: planta y alzado arriba, perspectiva y 3D abajo');
  // planta: escala, medida, pieza
  await page.click('.herr[data-visor=planta] button[data-t=escala]'); await en(P, 0.30, 0.75); await en(P, 0.60, 0.75);
  await page.waitForSelector('.flota input'); await page.fill('.flota input', '27,55'); await page.keyboard.press('Enter');
  let e = await E(page); ok(e.planta.escala && Math.abs(e.planta.escala.m - 27.55) < 1e-9, 'escala 27,55 m (con coma)');
  await page.click('.herr[data-visor=planta] button[data-t=pieza]');
  for (const [x, y] of [[0.40, 0.35], [0.55, 0.35], [0.55, 0.55], [0.40, 0.55], [0.40, 0.35]]) await en(P, x, y);
  e = await E(page); ok(e.planta.piezas.length === 1 && e.planta.piezas[0].pts.length === 4, 'pieza P1 de cuatro esquinas');
  // dibujar en la planta: línea recta y trazo a mano, con color
  await page.click('.herr[data-visor=planta] button[data-t=linea]');
  ok(await page.locator('.colores[data-visor=planta]').isVisible(), 'al dibujar salen los colores');
  await en(P, 0.15, 0.20); await en(P, 0.25, 0.30); await en(P, 0.35, 0.20); await page.keyboard.press('Enter');
  e = await E(page); ok(e.planta.dibujos.length === 1 && e.planta.dibujos[0].tipo === 'linea' && e.planta.dibujos[0].pts.length === 3, 'línea de tres puntos en la planta');
  await page.click('.colores[data-visor=planta] button >> nth=1');
  await page.click('.herr[data-visor=planta] button[data-t=trazo]');
  await arrastreEn(P, [[0.62, 0.20], [0.66, 0.26], [0.72, 0.22], [0.78, 0.30], [0.82, 0.24]]);
  e = await E(page); const tr = e.planta.dibujos[1];
  ok(e.planta.dibujos.length === 2 && tr.tipo === 'trazo' && tr.pts.length > 5 && tr.color === '#4d8dff', 'trazo a mano en azul: ' + (tr ? tr.pts.length : 0) + ' puntos');
  await page.click('.herr[data-visor=planta] button[data-t=borrar]'); await en(P, 0.20, 0.25);
  e = await E(page); ok(e.planta.dibujos.length === 1 && e.planta.dibujos[0].tipo === 'trazo', 'borrar la línea');
  // el 3D sale aunque falten datos: la pieza sin altura, en rojo, y dice qué falta
  let est3 = await page.evaluate(() => window.__mesa.T.g.children.filter(o => o.userData.pieza).map(o => o.userData.estado));
  ok(est3.length === 1 && est3[0] === 'rojo', 'el 3D levanta P1 sin altura medida, en rojo (supuesta)');
  ok((await page.locator('#p3d').textContent()).includes('altura de P1'), 'el 3D dice qué falta: «' + (await page.locator('#p3d').textContent()) + '»');
  const lineas3 = await page.evaluate(() => window.__mesa.T.g.children.filter(o => o.type === 'Line').length);
  ok(lineas3 >= 2, 'lo dibujado y la escala de la planta salen en el 3D: ' + lineas3 + ' líneas');
  // alzado con varias fotos: tocar, arrastrar con el ratón y el «+»
  await page.click('#tira .f >> nth=0'); await page.waitForFunction(() => window.__mesa.VA.img);
  await page.click('#tira .f >> nth=1'); await page.waitForTimeout(300);
  const t2 = await page.locator('#tira .f >> nth=2').boundingBox(); A = await lienzo('lAlzado');
  await page.mouse.move(t2.x + t2.width / 2, t2.y + t2.height / 2); await page.mouse.down();
  await page.mouse.move(t2.x + t2.width / 2, t2.y - 60, { steps: 4 }); await page.mouse.move(A.x + A.width / 2, A.y + A.height / 2, { steps: 8 });
  ok(await page.locator('.fantasma').count() === 1 && await page.locator('#lAlzado.sobre').count() === 1, 'al arrastrar, la foto va con el ratón y el alzado se marca');
  await page.mouse.up(); await page.waitForTimeout(300);
  e = await E(page); ok(e.alzados.length === 3, 'arrastrar una tercera foto de la tira al alzado: ' + e.alzados.length + ' fotos');
  await page.click('#vtabsAlzado button[title="Añadir fotos"]'); await page.waitForSelector('#selector');
  await page.click('#selector .rejilla button >> nth=4'); await page.waitForTimeout(300);
  e = await E(page); ok(e.alzados.length === 4 && await page.locator('#vtabsAlzado .mini').count() === 4 && !(await page.locator('#selector').count()), 'el «+» del alzado deja elegir otra foto: ' + e.alzados.length + ' fotos');
  await page.click('#vtabsAlzado .mini >> nth=0'); await page.waitForTimeout(300);
  ok(await page.evaluate(() => window.__mesa.S.az) === 0, 'se pasa de una foto a otra');
  A = await lienzo('lAlzado');
  await page.click('.herr[data-visor=alzado] button[data-t=ref]'); await en(A, 0.30, 0.80); await en(A, 0.70, 0.80);
  await page.waitForSelector('.flota .op'); await page.locator('.flota .op', { hasText: 'P1 lado 1' }).click();
  await page.click('.herr[data-visor=alzado] button[data-t=altura]'); await en(A, 0.50, 0.80); await en(A, 0.50, 0.60);
  e = await E(page); ok(e.planta.piezas[0].h > 0 && e.planta.piezas[0].estado === 'ambar', 'altura de P1 desde el alzado: ' + e.planta.piezas[0].h + ' m, en ámbar (una medida)');
  ok(e.alzados[0].ref.plan && e.alzados[0].ref.plan.pieza === e.planta.piezas[0].id, 'la referencia sabe en qué lado de la planta está');
  await page.waitForFunction(() => window.__mesa.T.g.children.some(o => o.userData.alzado), null, { timeout: 8000 }).catch(() => {});
  ok(await page.evaluate(() => window.__mesa.T.g.children.some(o => o.userData.alzado)), 'la foto del alzado se levanta en el 3D sobre su lado de la planta');
  await page.evaluate(() => { const E = window.__mesa.E; E.alzados[1].ref = JSON.parse(JSON.stringify(E.alzados[0].ref)); E.alzados[1].alturas = [Object.assign(JSON.parse(JSON.stringify(E.alzados[0].alturas[0])), { id: 'x2' })]; window.__mesa.cambio(); });
  e = await E(page); ok(e.planta.piezas[0].estado === 'verde', 'dos alzados que dan la misma altura: P1 en verde');
  await page.click('.herr[data-visor=planta] button[data-t=pieza]');
  for (const [x, y] of [[0.62, 0.45], [0.75, 0.45], [0.75, 0.6], [0.62, 0.6], [0.62, 0.45]]) await en(P, x, y);
  ok((await page.locator('#p3d').textContent()).includes('altura de P2'), 'con una pieza nueva, el 3D pide su altura: «' + (await page.locator('#p3d').textContent()) + '»');
  ok((await page.locator('#ley').textContent()).replace(/\s/g, '') === '101', 'leyenda del 3D: 1 verde, 0 ámbar, 1 rojo');
  await page.click('.herr[data-visor=alzado] button[data-t=linea]'); await en(A, 0.2, 0.3); await en(A, 0.4, 0.3); await page.mouse.dblclick(A.x + A.width * 0.4, A.y + A.height * 0.3);
  e = await E(page); ok(e.alzados[0].dibujos.length === 1, 'dibujar sobre la foto del alzado');
  // perspectiva: tocar su hueco, tocar una foto de la tira, dibujar
  await page.click('#vacioPersp', { position: { x: 30, y: 30 } }); await page.click('#tira .f >> nth=3');
  await page.waitForFunction(() => window.__mesa.VPe.img, null, { timeout: 8000 });
  e = await E(page); ok(e.perspectivas.length === 1 && e.alzados.length === 4, 'la foto va a la perspectiva');
  Q = await lienzo('lPersp');
  await page.click('.herr[data-visor=persp] button[data-t=linea]'); await en(Q, 0.2, 0.2); await en(Q, 0.5, 0.4); await en(Q, 0.7, 0.2); await page.mouse.dblclick(Q.x + Q.width * 0.7, Q.y + Q.height * 0.2);
  await page.click('.herr[data-visor=persp] button[data-t=trazo]'); await arrastreEn(Q, [[0.2, 0.6], [0.3, 0.7], [0.45, 0.62], [0.6, 0.75]]);
  e = await E(page); ok(e.perspectivas[0].dibujos.length === 2, 'dibujar en la perspectiva: línea y trazo');
  // 3D hecho por el sistema
  const n3 = await page.evaluate(() => window.__mesa.T.g.children.filter(o => o.userData.pieza).length); ok(n3 === 2, '3D con las dos piezas: ' + n3);
  // guardar
  await page.waitForTimeout(1600);
  const g = await page.evaluate(() => window.__db['edificios/crematorio']);
  ok(g && g.planta.dibujos.length === 1 && g.alzados.length === 4 && g.perspectivas[0].dibujos.length === 2 && g.planta.piezas[0].h > 0 && g.planta.piezas.length === 2, 'todo guardado: planta, cuatro alzados, perspectiva y dibujos');
  ok(!JSON.stringify(g).match(/\[\s*\[/), 'sin listas dentro de listas');
  ok(await page.locator('#estado').textContent() === 'Guardado', 'el indicador dice Guardado');
  await page.screenshot({ path: OUT + '/cuadro.png' });
  await page.click('#bDeshacer'); e = await E(page); ok(e.perspectivas[0].dibujos.length === 1, 'deshacer quita el último trazo');
  await page.setInputFiles('#archivo', SITE + '/g/instituto/inst10.jpg'); await page.waitForFunction(() => window.__mesa.E.fotos.length === 1); ok(true, 'subir una foto a la tira');
  await page.click('#edif button:has-text("Instituto")'); await page.waitForTimeout(700); e = await E(page); ok(e.planta.piezas.length === 0 && e.perspectivas.length === 0, 'el Instituto empieza vacío');
  await page.click('#edif button:has-text("Crematorio")'); await page.waitForTimeout(900); e = await E(page); ok(e.planta.piezas.length === 2 && e.alzados.length === 4 && e.perspectivas.length === 1, 'al volver, el Crematorio sigue igual');

  // colocar los visores
  const arrastrar = async (sel, dx, dy) => { const s = await page.locator(sel).boundingBox(); const x = s.x + s.width / 2, y = s.y + s.height / 2;
    await page.mouse.move(x, y); await page.mouse.down(); await page.mouse.move(x + dx, y + dy, { steps: 6 }); await page.mouse.up(); await page.waitForTimeout(150); };
  let a1 = await bb('vPlanta'), a2 = await bb('vAlzado'); await arrastrar('#s1', -150, 0); let c1 = await bb('vPlanta'), c2 = await bb('vAlzado');
  ok(c1.width < a1.width - 100 && c2.width > a2.width + 100, `separación vertical: planta ${Math.round(a1.width)}→${Math.round(c1.width)} px`);
  a1 = await bb('vPlanta'); await arrastrar('#s2', 0, 80); c1 = await bb('vPlanta'); ok(c1.height > a1.height + 50, `separación horizontal: planta ${Math.round(a1.height)}→${Math.round(c1.height)} px de alto`);
  await page.click('#disp button[data-m=grande]'); await page.waitForTimeout(250);
  const VV = await bb('visores'); let [gP, gA, gQ, g3] = await Promise.all(['vPlanta', 'vAlzado', 'vPersp', 'v3D'].map(bb));
  ok(gP.width > VV.width * 0.55 && Math.abs(gA.x - gQ.x) < 2 && Math.abs(gQ.x - g3.x) < 2 && gA.y < gQ.y && gQ.y < g3.y, 'una grande y tres al lado');
  await page.click('#v3D .mx'); await page.waitForTimeout(250); g3 = await bb('v3D'); ok(g3.width > VV.width * 0.55, 'el 3D pasa a ser el grande');
  await page.click('#disp button[data-m=arriba]'); await page.waitForTimeout(250); [gP, gA, gQ, g3] = await Promise.all(['vPlanta', 'vAlzado', 'vPersp', 'v3D'].map(bb));
  ok(g3.width > VV.width * 0.95 && Math.abs(gP.y - gA.y) < 2 && Math.abs(gA.y - gQ.y) < 2 && gP.y > g3.y, 'una grande arriba y tres debajo');
  const h0 = g3.height; await arrastrar('#s1', 0, 90); g3 = await bb('v3D'); ok(g3.height > h0 + 60, 'arriba: arrastrar la hace más alta');
  await page.click('#disp button[data-m=fila]'); await page.waitForTimeout(250); [gP, gA, gQ, g3] = await Promise.all(['vPlanta', 'vAlzado', 'vPersp', 'v3D'].map(bb));
  ok(Math.abs(gP.y - g3.y) < 2 && gP.x < gA.x && gA.x < gQ.x && gQ.x < g3.x, 'cuatro en fila');
  ok(await page.locator('#vPlanta .herr .tx >> nth=0').evaluate(x => getComputedStyle(x).display) === 'none', 'en un visor estrecho los botones quedan solo con dibujo');
  await page.screenshot({ path: OUT + '/fila.png' });
  await page.reload(); await page.waitForFunction(() => window.__mesa && window.__mesa.VP.img, null, { timeout: 15000 }); await page.waitForTimeout(300);
  ok(await page.evaluate(() => window.__mesa.D.modo) === 'fila', 'al volver a abrir, sigue como lo dejaste');
  for (const s of ['#s1', '#s2', '#s3']) await page.dblclick(s); await page.waitForTimeout(150);
  const w = await Promise.all(['vPlanta', 'vAlzado', 'vPersp', 'v3D'].map(bb)); ok(Math.max(...w.map(x => x.width)) - Math.min(...w.map(x => x.width)) < 4, 'doble clic en las separaciones: iguales');


  // editar y crear: encuadrar, arrastrar esquinas, imán, ángulo recto, piezas encima, círculo, descargar
  await page.click('#disp button[data-m=cuadro]'); await page.waitForTimeout(300);
  await page.click('.herr[data-visor=planta] button[data-t=mover]');
  const enImg = async (x, y) => page.evaluate(([x, y]) => { const V = window.__mesa.VP, r = V.cv.getBoundingClientRect(), q = V.aP({ x, y }); return [r.left + q.x, r.top + q.y]; }, [x, y]);
  const clicImg = async (x, y, dx = 0, dy = 0) => { const [X, Y] = await enImg(x, y); await page.mouse.click(X + dx, Y + dy); };
  const sFit = await page.evaluate(() => window.__mesa.VP.v.s); P = await lienzo('lPlanta');
  await page.mouse.move(P.x + P.width / 2, P.y + P.height / 2); await page.mouse.wheel(0, -400); await page.waitForTimeout(100);
  const sZoom = await page.evaluate(() => window.__mesa.VP.v.s);
  await page.mouse.dblclick(P.x + 12, P.y + 12); await page.waitForTimeout(100);
  ok(sZoom > sFit * 1.2 && Math.abs(await page.evaluate(() => window.__mesa.VP.v.s) - sFit) < 1e-6, 'doble clic con Mover encuadra la planta');
  // tras volver a abrir, el edificio está vacío (la base de datos de prueba se reinicia): escala y P1 otra vez
  await page.click('.herr[data-visor=planta] button[data-t=escala]'); await clicImg(300, 800); await clicImg(600, 800);
  await page.waitForSelector('.flota input'); await page.fill('.flota input', '57,1'); await page.keyboard.press('Enter');
  await page.click('.herr[data-visor=planta] button[data-t=pieza]'); for (const [x, y] of [[400, 350], [550, 350], [550, 550], [400, 550], [400, 350]]) await clicImg(x, y);
  await page.click('.herr[data-visor=planta] button[data-t=mover]');
  let p1 = (await E(page)).planta.piezas[0]; const v0 = p1.pts[0]; const hist0 = await page.evaluate(() => window.__mesa.S.hist.length);
  let [X0, Y0] = await enImg(v0.x, v0.y); await page.mouse.move(X0, Y0); await page.mouse.down(); await page.mouse.move(X0 + 40, Y0 + 5, { steps: 5 }); await page.mouse.up(); await page.waitForTimeout(200);
  p1 = (await E(page)).planta.piezas[0];
  ok(p1.pts[0].x > v0.x + 5 && await page.evaluate(() => window.__mesa.S.hist.length) === hist0 + 1, 'arrastrar una esquina de P1 la mueve (' + v0.x.toFixed(0) + '→' + p1.pts[0].x.toFixed(0) + ' px)');
  await page.click('#bDeshacer'); p1 = (await E(page)).planta.piezas[0]; ok(Math.abs(p1.pts[0].x - v0.x) < 1e-6, 'deshacer devuelve la esquina a su sitio');
  const v1 = p1.pts[1];
  await page.click('.herr[data-visor=planta] button[data-t=pieza]');
  await clicImg(v1.x, v1.y, 4, 3); await clicImg(v1.x, v1.y, 4, 70);
  await page.click('#bRecto'); ok(await page.locator('#bRecto').getAttribute('aria-pressed') === 'true', 'botón de ángulo recto');
  await clicImg(v1.x, v1.y, 70, 80); await clicImg(v1.x, v1.y, 72, -5); await clicImg(v1.x, v1.y, 2, 1);
  await page.click('#bRecto');
  e = await E(page); const pz = e.planta.piezas[e.planta.piezas.length - 1];
  const dot = (() => { const [a, b, c] = pz.pts; const u = [b.x - a.x, b.y - a.y], w = [c.x - b.x, c.y - b.y]; return (u[0] * w[0] + u[1] * w[1]) / Math.hypot(...u) / Math.hypot(...w); })();
  ok(pz.pts.length === 4 && pz.pts[0].x === v1.x && pz.pts[0].y === v1.y, 'imán: la pieza nueva empieza justo en la esquina de P1');
  ok(Math.abs(dot) < 0.01, 'ángulo recto: el segundo lado sale a 90° del primero (coseno ' + dot.toFixed(4) + ')');
  const cP1 = (() => { let x = 0, y = 0; p1.pts.forEach(q => { x += q.x; y += q.y; }); return { x: x / p1.pts.length, y: y / p1.pts.length }; })();
  for (const [dx, dy] of [[-12, -10], [12, -10], [12, 10], [-12, 10], [-12, -10]]) await clicImg(cP1.x, cP1.y, dx, dy);
  await page.waitForTimeout(200);
  const encima = await page.evaluate(() => { const E = window.__mesa.E, n = E.planta.piezas[E.planta.piezas.length - 1].id, p1 = E.planta.piezas[0].id; const ms = window.__mesa.T.g.children.filter(o => o.userData.pieza);
    const m = ms.find(o => o.userData.pieza === n), b = ms.find(o => o.userData.pieza === p1); return [m.userData.base, b.userData.base + b.userData.altura]; });
  ok(encima[0] > 0 && Math.abs(encima[0] - encima[1]) < 0.01, 'una pieza dibujada dentro de P1 se pone encima en el 3D (base ' + encima[0].toFixed(2) + ' m)');
  await page.click('.herr[data-visor=planta] button[data-t=circulo]');
  await clicImg(cP1.x, cP1.y, -140, 90); await clicImg(cP1.x, cP1.y, -100, 90); await page.waitForTimeout(200);
  e = await E(page); const ci = e.planta.piezas[e.planta.piezas.length - 1];
  ok(ci.forma === 'circulo' && ci.pts.length === 48, 'pieza redonda: centro y borde (' + ci.nombre + ')');
  await page.click('#vacioAlzado', { position: { x: 20, y: 20 } }); await page.click('#tira .f >> nth=0'); await page.waitForFunction(() => window.__mesa.VA.img, null, { timeout: 8000 });
  A = await lienzo('lAlzado'); await page.click('.herr[data-visor=alzado] button[data-t=ref]'); await en(A, 0.3, 0.9); await en(A, 0.6, 0.9);
  await page.waitForSelector('.flota .op'); ok(await page.locator('.flota .op', { hasText: ci.nombre + ' diámetro' }).count() === 1, 'la referencia del alzado ofrece el diámetro de la pieza redonda');
  await page.keyboard.press('Escape');
  ok(await page.locator('#bDescargar').isVisible(), 'botón para descargar el 3D');
  await page.click('#bDescargar'); await page.waitForTimeout(400);
  const dsc = await page.evaluate(() => window.__descarga);
  ok(dsc && dsc.filename === 'crematorio_3d.zip' && dsc.cab[0] === 0x50 && dsc.cab[1] === 0x4b && dsc.texto.includes('crematorio.stl') && dsc.texto.includes('medidas.json'), 'descarga: un .zip con el STL y las medidas (' + (dsc ? dsc.n : 0) + ' bytes)');

  if (dsc) fs.writeFileSync(OUT + '/descarga.zip', Buffer.from(dsc.b64, 'base64'));
  const estrecha = await pagina({ width: 760, height: 850 });
  ok(await estrecha.locator('#vPlanta').isVisible() && await estrecha.locator('#vAlzado').isVisible() && await estrecha.locator('#v3D').isVisible() && !(await estrecha.locator('.tabs').isVisible()), 'ventana estrecha (760 px, al lado del chat): se ven los cuatro visores');
  await estrecha.screenshot({ path: OUT + '/estrecha.png' });


  // ---- perfil desde el alzado: la pieza toma la forma del contorno (planta × alzado); con dos perfiles, la cara de arriba es la más baja; en una pieza redonda, el perfil gira
  const pg = await pagina({ width: 1440, height: 900 });
  const cvp = id => pg.locator('#' + id + ' canvas').boundingBox(), clicp = (R, fx, fy) => pg.mouse.click(R.x + R.width * fx, R.y + R.height * fy);
  const fvol = id => { const m = window.__mesa.T.g.children.find(o => o.userData.pieza === id); if (!m) return null; const P = m.geometry.getAttribute('position'), g = i => [P.getX(i), P.getY(i), P.getZ(i)]; let v = 0;
    for (let i = 0; i < P.count; i += 3) { const a = g(i), b = g(i + 1), c = g(i + 2); v += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6; } return { v, perfil: m.userData.perfil, cubierta: m.userData.cubierta }; };
  const volumen = id => pg.evaluate(fvol, id);
  const datos = () => pg.evaluate(() => { const E = window.__mesa.E, k = E.planta.escala.m / Math.hypot(E.planta.escala.a.x - E.planta.escala.b.x, E.planta.escala.a.y - E.planta.escala.b.y), d = (a, b) => Math.hypot(a.x - b.x, a.y - b.y) * k, p = E.planta.piezas[0];
    return { W: d(p.pts[0], p.pts[1]), D: d(p.pts[1], p.pts[2]), hs: p.hs, h: p.h, estado: p.estado, id: p.id }; });
  const Pp = await cvp('lPlanta'), Ap = await cvp('lAlzado');
  await pg.click('.herr[data-visor=planta] button[data-t=escala]'); await clicp(Pp, 0.30, 0.75); await clicp(Pp, 0.60, 0.75); await pg.waitForSelector('.flota input'); await pg.fill('.flota input', '57,1'); await pg.keyboard.press('Enter');
  await pg.click('.herr[data-visor=planta] button[data-t=pieza]'); for (const [x, y] of [[0.40, 0.35], [0.55, 0.35], [0.55, 0.55], [0.40, 0.55], [0.40, 0.35]]) await clicp(Pp, x, y);
  await pg.click('#tira .f >> nth=0'); await pg.waitForFunction(() => window.__mesa.VA.img);
  await pg.click('.herr[data-visor=alzado] button[data-t=perfil]'); await clicp(Ap, 0.5, 0.5);
  ok((await pg.locator('#lAlzado .pista').textContent()).includes('referencia') && await pg.evaluate(() => window.__mesa.VA.tmp.length) === 0, 'perfil sin referencia: avisa y no apunta nada');
  await pg.click('.herr[data-visor=alzado] button[data-t=ref]'); await clicp(Ap, 0.3, 0.8); await clicp(Ap, 0.7, 0.8); await pg.waitForSelector('.flota .op'); await pg.locator('.flota .op', { hasText: 'P1 lado 1' }).click();
  await pg.click('.herr[data-visor=alzado] button[data-t=perfil]'); ok(await pg.locator('#chips .chip[aria-pressed=true]').count() === 1, 'con Perfil sale la pieza elegida (P1)');
  for (const [x, y] of [[0.3, 0.8], [0.5, 0.4], [0.7, 0.8]]) await clicp(Ap, x, y);
  ok(await pg.locator('#lAlzado .acciones button:has-text("Acabar")').isVisible(), 'con dos puntos o más sale «Acabar»'); await pg.keyboard.press('Enter'); await pg.waitForTimeout(250);
  const pd1 = await datos(), pv1 = await volumen(pd1.id), pexp1 = 0.5 * pd1.W * pd1.h * pd1.D;
  ok(pd1.hs.length === 1 && Math.abs(pd1.hs[0] - pd1.h) < 1e-6 && pd1.estado === 'ambar', 'el perfil da la altura de la pieza (' + pd1.h + ' m, en ámbar)');
  ok(pv1 && pv1.perfil && Math.abs(pv1.v - pexp1) / pexp1 < 0.01, 'a dos aguas: volumen ' + pv1.v.toFixed(1) + ' m³, esperado ' + pexp1.toFixed(1) + ' (base × alto / 2 × fondo)');
  await pg.click('.herr[data-visor=alzado] button[data-t=mover]'); await pg.mouse.move(Ap.x + Ap.width * 0.5, Ap.y + Ap.height * 0.4); await pg.mouse.down();
  await pg.mouse.move(Ap.x + Ap.width * 0.5, Ap.y + Ap.height * 0.4 - 40, { steps: 5 }); await pg.mouse.up(); await pg.waitForTimeout(250);
  const pd2 = await datos(), pv2 = await volumen(pd1.id);
  ok(pd2.h > pd1.h * 1.05 && Math.abs(pv2.v / pv1.v - pd2.h / pd1.h) < 0.01, 'arrastrar el vértice de arriba sube la pieza (' + pd1.h + ' → ' + pd2.h + ' m) y el volumen la sigue');
  await pg.click('#bDeshacer'); await pg.waitForTimeout(250); const pd3 = await datos(), pv3 = await volumen(pd1.id);
  ok(Math.abs(pd3.h - pd1.h) < 1e-6 && Math.abs(pv3.v - pv1.v) / pv1.v < 1e-6, 'deshacer devuelve el perfil');
  await pg.click('#tira .f >> nth=1'); await pg.waitForFunction(() => window.__mesa.S.az === 1);
  await pg.click('.herr[data-visor=alzado] button[data-t=ref]'); await clicp(Ap, 0.25, 0.85); await clicp(Ap, 0.75, 0.85); await pg.waitForSelector('.flota .op'); await pg.locator('.flota .op', { hasText: 'P1 lado 2' }).click();
  await pg.click('.herr[data-visor=alzado] button[data-t=perfil]'); for (const [x, y] of [[0.25, 0.85], [0.5, 0.35], [0.75, 0.85]]) await clicp(Ap, x, y); await pg.keyboard.press('Enter'); await pg.waitForTimeout(250);
  const pd4 = await datos(), pv4 = await volumen(pd1.id);
  const integral = await pg.evaluate(([W, D, H1, H2]) => { let s = 0; const n = 500, tent = u => 1 - Math.abs(2 * u - 1); for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) s += Math.min(H1 * tent((i + .5) / n), H2 * tent((j + .5) / n)); return W * D * s / (n * n); }, [pd4.W, pd4.D, pd4.hs[0], pd4.hs[1]]);
  ok(pd4.hs.length === 2 && pv4.perfil && Math.abs(pv4.v - integral) / integral < 0.015, 'dos perfiles (frontal y lateral): volumen ' + pv4.v.toFixed(1) + ' m³, esperado ' + integral.toFixed(1) + ' (arriba, el más bajo de los dos)');
  await pg.screenshot({ path: OUT + '/perfil.png' });
  await pg.click('.herr[data-visor=alzado] button[data-t=borrar]'); await clicp(Ap, 0.375, 0.6); await pg.waitForTimeout(250);
  const pd5 = await datos(), pv5 = await volumen(pd1.id);
  ok(pd5.hs.length === 1 && Math.abs(pv5.v - pv1.v) / pv1.v < 0.001, 'borrar el perfil del segundo alzado devuelve el volumen del primero');
  await pg.click('.herr[data-visor=planta] button[data-t=circulo]'); await clicp(Pp, 0.75, 0.30); await clicp(Pp, 0.85, 0.30); await pg.waitForTimeout(200);
  await pg.click('#tira .f >> nth=2'); await pg.waitForFunction(() => window.__mesa.S.az === 2);
  await pg.click('.herr[data-visor=alzado] button[data-t=ref]'); await clicp(Ap, 0.3, 0.85); await clicp(Ap, 0.7, 0.85); await pg.waitForSelector('.flota .op'); await pg.locator('.flota .op', { hasText: 'diámetro' }).click();
  await pg.click('.herr[data-visor=alzado] button[data-t=perfil]'); for (const [x, y] of [[0.3, 0.85], [0.5, 0.3], [0.7, 0.85]]) await clicp(Ap, x, y); await pg.keyboard.press('Enter'); await pg.waitForTimeout(250);
  const cono = await pg.evaluate(() => { const E = window.__mesa.E, p = E.planta.piezas.find(q => q.forma === 'circulo'), k = E.planta.escala.m / Math.hypot(E.planta.escala.a.x - E.planta.escala.b.x, E.planta.escala.a.y - E.planta.escala.b.y);
    return { id: p.id, R: Math.hypot(p.borde.x - p.c.x, p.borde.y - p.c.y) * k, H: p.h }; });
  const vc = await volumen(cono.id), expc = 48 / 2 * cono.R * cono.R * Math.sin(2 * Math.PI / 48) * cono.H / 3;
  ok(vc && vc.perfil && Math.abs(vc.v - expc) / expc < 0.01, 'pieza redonda: el perfil la gira y sale un cono de ' + vc.v.toFixed(1) + ' m³ (esperado ' + expc.toFixed(1) + ')');
  await pg.click('.herr[data-visor=planta] button[data-t=mover]'); await clicp(Pp, 0.475, 0.45);
  ok(await pg.locator('#ficha').isVisible() && (await pg.locator('#fNom').textContent()).includes('perfil del alzado') && await pg.locator('#ficha button[data-c]:visible').count() === 0, 'una pieza con perfil dibujado no ofrece cubierta: manda el perfil');

  // ---- cubiertas: la pieza lleva su tejado (plana, una agua, dos aguas, cuatro aguas, bóveda; cono y cúpula si es redonda)
  const pc = await pagina({ width: 1440, height: 900 });
  const Pc = await pc.locator('#lPlanta canvas').boundingBox(), clic = (fx, fy) => pc.mouse.click(Pc.x + Pc.width * fx, Pc.y + Pc.height * fy), volc = id => pc.evaluate(fvol, id);
  const dat = () => pc.evaluate(() => { const E = window.__mesa.E, e = E.planta.escala, k = e.m / Math.hypot(e.a.x - e.b.x, e.a.y - e.b.y), d = (a, b) => Math.hypot(a.x - b.x, a.y - b.y) * k, p = E.planta.piezas[0];
    return { wl: d(p.pts[0], p.pts[1]), wc: d(p.pts[1], p.pts[2]), id: p.id, cub: p.cub || null }; });
  await pc.click('.herr[data-visor=planta] button[data-t=escala]'); await clic(0.30, 0.75); await clic(0.60, 0.75); await pc.waitForSelector('.flota input'); await pc.fill('.flota input', '57,1'); await pc.keyboard.press('Enter');
  await pc.click('.herr[data-visor=planta] button[data-t=pieza]'); for (const [x, y] of [[0.40, 0.35], [0.55, 0.35], [0.55, 0.55], [0.40, 0.55], [0.40, 0.35]]) await clic(x, y); await pc.waitForTimeout(250);
  const d0 = await dat(), hA = 6, tg30 = Math.tan(Math.PI / 6), wl = d0.wl, wc = d0.wc, base = wl * wc * hA;      // wl es el lado largo; wc, el corto; sin altura medida, la pieza sale con 6 m supuestos
  const elegir = async c => { await pc.click('#ficha button[data-c=' + c + ']'); await pc.waitForTimeout(250); };
  let vq = await volc(d0.id), rq, esp;
  ok(await pc.locator('#ficha').isVisible() && await pc.locator('#ficha button[data-c]:visible').count() === 5, 'al elegir una pieza sale su ficha: plana, una agua, dos aguas, cuatro aguas y bóveda');
  ok(Math.abs(vq.v - base) / base < 0.001 && !vq.cubierta, 'sin cubierta la pieza es un prisma: ' + vq.v.toFixed(1) + ' m³ (esperado ' + base.toFixed(1) + ')');
  await elegir('dos'); vq = await volc(d0.id); rq = tg30 * wc / 2; esp = base + 0.5 * wc * rq * wl;
  ok(vq.cubierta === 'dos' && Math.abs(vq.v - esp) / esp < 0.005, 'a dos aguas (30°, caballete por el lado largo): ' + vq.v.toFixed(1) + ' m³, esperado ' + esp.toFixed(1));
  await pc.click('#fGirar'); await pc.waitForTimeout(250); vq = await volc(d0.id); rq = tg30 * wl / 2; esp = base + 0.5 * wl * rq * wc;
  ok(Math.abs(vq.v - esp) / esp < 0.005, 'girada (caballete por el lado corto): ' + vq.v.toFixed(1) + ' m³, esperado ' + esp.toFixed(1));
  await pc.click('#fGirar'); await pc.waitForTimeout(200);
  await pc.fill('#fR', '3'); await pc.keyboard.press('Enter'); await pc.waitForTimeout(300); vq = await volc(d0.id); esp = base + 0.5 * wc * 3 * wl;
  ok(Math.abs(vq.v - esp) / esp < 0.005 && (await dat()).cub.r === 3, 'la cubierta sube los metros que se escriben (3 m): ' + vq.v.toFixed(1) + ' m³, esperado ' + esp.toFixed(1));
  await pc.click('#bDeshacer'); await pc.waitForTimeout(250); vq = await volc(d0.id); rq = tg30 * wc / 2; esp = base + 0.5 * wc * rq * wl;
  ok(Math.abs(vq.v - esp) / esp < 0.005 && (await dat()).cub.r == null, 'deshacer devuelve la subida por defecto');
  await pc.screenshot({ path: OUT + '/cubierta.png' });
  await elegir('cuatro'); vq = await volc(d0.id); rq = tg30 * wc / 2; esp = base + rq * wc * (3 * wl - wc) / 6;
  ok(vq.cubierta === 'cuatro' && Math.abs(vq.v - esp) / esp < 0.005, 'a cuatro aguas: ' + vq.v.toFixed(1) + ' m³, esperado ' + esp.toFixed(1) + ' (r·w·(3·l − w)/6 sobre el prisma)');
  await elegir('una'); vq = await volc(d0.id); rq = tg30 * wc; esp = base + 0.5 * wc * rq * wl;
  ok(Math.abs(vq.v - esp) / esp < 0.005, 'a una agua: ' + vq.v.toFixed(1) + ' m³, esperado ' + esp.toFixed(1));
  await elegir('boveda'); vq = await volc(d0.id); rq = wc / 2; let trap = 0; const fq = x => Math.sqrt(Math.max(0, 1 - x * x)); for (let i = 0; i < 16; i++) trap += (fq(2 * i / 16 - 1) + fq(2 * (i + 1) / 16 - 1)) / 2 / 8; esp = base + wl * rq * (wc / 2) * trap;
  ok(Math.abs(vq.v - esp) / esp < 0.005, 'bóveda de cañón (medio círculo): ' + vq.v.toFixed(1) + ' m³, esperado ' + esp.toFixed(1));
  await elegir('plana'); vq = await volc(d0.id); ok(Math.abs(vq.v - base) / base < 0.001 && !vq.cubierta && (await dat()).cub === null, 'plana devuelve el prisma');
  await pc.click('.herr[data-visor=planta] button[data-t=circulo]'); await clic(0.75, 0.30); await clic(0.85, 0.30); await pc.waitForTimeout(250);
  ok(await pc.locator('#ficha button[data-c]:visible').count() === 3, 'una pieza redonda ofrece plana, cono y cúpula');
  const dc = await pc.evaluate(() => { const E = window.__mesa.E, e = E.planta.escala, k = e.m / Math.hypot(e.a.x - e.b.x, e.a.y - e.b.y), p = E.planta.piezas.find(q => q.forma === 'circulo'); return { id: p.id, R: Math.hypot(p.borde.x - p.c.x, p.borde.y - p.c.y) * k }; });
  const f48 = 48 / 2 * Math.sin(2 * Math.PI / 48);
  await elegir('cono'); vq = await volc(dc.id); rq = tg30 * dc.R; esp = f48 * dc.R * dc.R * (hA + rq / 3);
  ok(vq.cubierta === 'cono' && Math.abs(vq.v - esp) / esp < 0.01, 'cono (30°): ' + vq.v.toFixed(1) + ' m³, esperado ' + esp.toFixed(1));
  await elegir('cupula'); vq = await volc(dc.id); rq = dc.R; let integ = 0; const nM = 12;
  for (let i = 0; i < nM; i++) { const r0 = i / nM * dc.R, r1 = (i + 1) / nM * dc.R, z0 = rq * Math.sqrt(1 - (i / nM) ** 2), z1 = rq * Math.sqrt(Math.max(0, 1 - ((i + 1) / nM) ** 2)), pend = (z1 - z0) / (r1 - r0);
    integ += z0 * (r1 * r1 - r0 * r0) / 2 + pend * ((r1 ** 3 - r0 ** 3) / 3 - r0 * (r1 * r1 - r0 * r0) / 2); }
  esp = f48 * dc.R * dc.R * hA + 2 * f48 * integ;
  ok(vq.cubierta === 'cupula' && Math.abs(vq.v - esp) / esp < 0.01, 'cúpula (medio círculo): ' + vq.v.toFixed(1) + ' m³, esperado ' + esp.toFixed(1));
  await pc.screenshot({ path: OUT + '/cupula.png' });
  await pc.waitForTimeout(1300); const gc = await pc.evaluate(() => window.__db['edificios/' + window.__mesa.S.id]);
  ok(gc && gc.planta.piezas.some(p => p.cub && p.cub.t === 'cupula'), 'la cubierta se guarda en la base de datos');
  await pc.click('#bDescargar'); await pc.waitForFunction(() => window.__descarga, null, { timeout: 5000 }).catch(() => {}); const dz = await pc.evaluate(() => window.__descarga);
  ok(dz && dz.texto.includes('"tipo": "cúpula"') && dz.texto.includes('sube_m'), 'las medidas del .zip dicen la cubierta de cada pieza');
  await pc.click('.herr[data-visor=planta] button[data-t=linea]'); ok(!(await pc.locator('#ficha').isVisible()), 'con Línea o Trazo la ficha se esconde y deja sitio a los colores');
  await pc.click('.herr[data-visor=planta] button[data-t=mover]'); ok(await pc.locator('#ficha').isVisible(), 'con Mover vuelve la ficha de la pieza elegida');

  // ---- perfil a mano alzada: un arco dibujado con el ratón se queda en pocos puntos y la pieza toma su forma
  const pf = await pagina({ width: 1440, height: 900 });
  const Pf = await pf.locator('#lPlanta canvas').boundingBox(), Af = await pf.locator('#lAlzado canvas').boundingBox(), clicf = (R, fx, fy) => pf.mouse.click(R.x + R.width * fx, R.y + R.height * fy);
  await pf.click('.herr[data-visor=planta] button[data-t=escala]'); await clicf(Pf, 0.30, 0.75); await clicf(Pf, 0.60, 0.75); await pf.waitForSelector('.flota input'); await pf.fill('.flota input', '57,1'); await pf.keyboard.press('Enter');
  await pf.click('.herr[data-visor=planta] button[data-t=pieza]'); for (const [x, y] of [[0.40, 0.35], [0.55, 0.35], [0.55, 0.55], [0.40, 0.55], [0.40, 0.35]]) await clicf(Pf, x, y);
  await pf.click('#tira .f >> nth=0'); await pf.waitForFunction(() => window.__mesa.VA.img);
  await pf.click('.herr[data-visor=alzado] button[data-t=ref]'); await clicf(Af, 0.3, 0.9); await clicf(Af, 0.7, 0.9); await pf.waitForSelector('.flota .op'); await pf.locator('.flota .op', { hasText: 'P1 lado 1' }).click();
  await pf.click('.herr[data-visor=alzado] button[data-t=perfil]');
  const px0 = Af.x + Af.width * 0.3, py0 = Af.y + Af.height * 0.9; await pf.mouse.move(px0, py0); await pf.mouse.down(); await pf.mouse.move(px0 + 3, py0 + 1); await pf.mouse.up();
  ok(await pf.evaluate(() => window.__mesa.VA.tmp.length) === 1, 'con Perfil, un toque con un temblor de 3 px sigue siendo un toque (un punto)'); await pf.keyboard.press('Escape');
  const cxA = Af.x + Af.width * 0.5, ybA = Af.y + Af.height * 0.9, RA = Af.width * 0.2;
  await pf.mouse.move(cxA - RA, ybA); await pf.mouse.down(); for (let i = 0; i <= 60; i++) { const th = Math.PI - Math.PI * i / 60; await pf.mouse.move(cxA + RA * Math.cos(th), ybA - RA * Math.sin(th)); } await pf.mouse.up(); await pf.waitForTimeout(300);
  const fa = await pf.evaluate(() => { const E = window.__mesa.E, a = E.alzados[0], p = E.planta.piezas[0], e = E.planta.escala, k = e.m / Math.hypot(e.a.x - e.b.x, e.a.y - e.b.y), d = (u, v) => Math.hypot(u.x - v.x, u.y - v.y) * k;
    return { n: a.perfiles.length, pts: a.perfiles[0] ? a.perfiles[0].pts.length : 0, W: d(p.pts[0], p.pts[1]), D: d(p.pts[1], p.pts[2]), id: p.id, h: p.h }; });
  const vf = await pf.evaluate(fvol, fa.id), espf = fa.D * Math.PI * fa.W * fa.W / 8;
  ok(fa.n === 1 && fa.pts >= 4 && fa.pts <= 40, 'un arco dibujado a mano alzada se queda en ' + fa.pts + ' puntos');
  ok(vf && vf.perfil && Math.abs(vf.v - espf) / espf < 0.06, 'la pieza toma la forma del arco: ' + vf.v.toFixed(1) + ' m³, esperado ' + espf.toFixed(1) + ' (bóveda de medio círculo, ±6 %)');
  ok(Math.abs(fa.h - fa.W / 2) / (fa.W / 2) < 0.03, 'y su altura es la del arco: ' + fa.h + ' m (esperado ' + (fa.W / 2).toFixed(1) + ')');
  await pf.screenshot({ path: OUT + '/arco.png' });

  // ---- huecos: ventanas y puertas dibujadas en el alzado, con sus metros y su marca en el 3D
  const pH = await pagina({ width: 1440, height: 900 });
  const bPh = await pH.locator('#lPlanta canvas').boundingBox(), bAh = await pH.locator('#lAlzado canvas').boundingBox(), clh = (R, fx, fy) => pH.mouse.click(R.x + R.width * fx, R.y + R.height * fy);
  await pH.click('.herr[data-visor=planta] button[data-t=escala]'); await clh(bPh, 0.30, 0.75); await clh(bPh, 0.60, 0.75); await pH.waitForSelector('.flota input'); await pH.fill('.flota input', '57,1'); await pH.keyboard.press('Enter');
  await pH.click('.herr[data-visor=planta] button[data-t=pieza]'); for (const [x, y] of [[0.40, 0.35], [0.55, 0.35], [0.55, 0.55], [0.40, 0.55], [0.40, 0.35]]) await clh(bPh, x, y);
  await pH.click('#tira .f >> nth=0'); await pH.waitForFunction(() => window.__mesa.VA.img);
  await pH.click('.herr[data-visor=alzado] button[data-t=hueco]'); await clh(bAh, 0.5, 0.5);
  ok((await pH.locator('#lAlzado .pista').textContent()).includes('referencia') && await pH.evaluate(() => window.__mesa.VA.tmp.length) === 0, 'hueco sin referencia: avisa y no apunta nada');
  await pH.click('.herr[data-visor=alzado] button[data-t=ref]'); await clh(bAh, 0.3, 0.9); await clh(bAh, 0.7, 0.9); await pH.waitForSelector('.flota .op'); await pH.locator('.flota .op', { hasText: 'P1 lado 1' }).click();
  await pH.click('.herr[data-visor=alzado] button[data-t=hueco]'); ok(await pH.locator('#chips .chip[aria-pressed=true]').count() === 1, 'con Hueco sale la pieza elegida (P1)');
  await clh(bAh, 0.40, 0.50); await pH.waitForTimeout(80); ok(await pH.evaluate(() => window.__mesa.VA.tmp.length) === 1 && await pH.locator('#lAlzado .acciones button:has-text("Cancelar")').isVisible(), 'con la primera esquina sale «Cancelar»');
  await clh(bAh, 0.48, 0.70); await clh(bAh, 0.55, 0.65); await clh(bAh, 0.62, 0.90); await pH.waitForTimeout(250);
  const huh = await pH.evaluate(() => { const M = window.__mesa, a = M.E.alzados[0]; return { n: a.huecos.length, m: a.huecos.map(h => M.huecoDe(a, h)), W: a.ref.m }; });
  const kSh = huh.W / (0.4 * bAh.width), esVh = { desde: 0.10 * bAh.width * kSh, ancho: 0.08 * bAh.width * kSh, alto: 0.20 * bAh.height * kSh, antepecho: 0.20 * bAh.height * kSh };
  ok(huh.n === 2 && ['desde', 'ancho', 'alto', 'antepecho'].every(c => Math.abs(huh.m[0][c] - esVh[c]) / esVh[c] < 0.01), 'la ventana mide ' + huh.m[0].ancho.toFixed(2) + ' × ' + huh.m[0].alto.toFixed(2) + ' m, a ' + huh.m[0].antepecho.toFixed(2) + ' m del suelo y a ' + huh.m[0].desde.toFixed(2) + ' m del borde (esperado ' + esVh.ancho.toFixed(2) + ' × ' + esVh.alto.toFixed(2) + ', ' + esVh.antepecho.toFixed(2) + ' y ' + esVh.desde.toFixed(2) + ')');
  ok(huh.m[0].tipo === 'ventana' && huh.m[1].tipo === 'puerta' && huh.m[1].antepecho < 0.4, 'la que toca el suelo es una puerta y la otra, una ventana');
  const d3h = await pH.evaluate(() => { const M = window.__mesa, E = M.E, pl = E.alzados[0].ref.plan, im = M.VP.img, Wi = im.naturalWidth, Hi = im.naturalHeight, e = E.planta.escala, k = e.m / Math.hypot(e.a.x - e.b.x, e.a.y - e.b.y);
    const A = { x: (pl.a.x - Wi / 2) * k, y: -(pl.a.y - Hi / 2) * k }, B = { x: (pl.b.x - Wi / 2) * k, y: -(pl.b.y - Hi / 2) * k }, d = { x: B.x - A.x, y: B.y - A.y }, L = Math.hypot(d.x, d.y);
    return M.T.g.children.filter(o => o.userData.hueco).map(m => { const P = m.geometry.getAttribute('position'), c = i => [P.getX(i), P.getY(i), P.getZ(i)], p0 = c(0), p1 = c(1), p2 = c(2);
      return { w: Math.hypot(p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]), h: Math.hypot(p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]), zmin: Math.min(c(0)[2], c(1)[2], c(2)[2], c(3)[2]), lej: Math.abs((p0[0] - A.x) * d.y - (p0[1] - A.y) * d.x) / L }; }); });
  ok(d3h.length === 2 && Math.abs(d3h[0].w - huh.m[0].ancho) / huh.m[0].ancho < 0.01 && Math.abs(d3h[0].h - huh.m[0].alto) / huh.m[0].alto < 0.01 && Math.abs(d3h[0].zmin - huh.m[0].antepecho) < 0.05 && Math.abs(d3h[0].lej - 0.1) < 0.01, 'en el 3D, la ventana es una marca de ' + d3h[0].w.toFixed(2) + ' × ' + d3h[0].h.toFixed(2) + ' m, a ' + d3h[0].zmin.toFixed(2) + ' m del suelo y a ' + d3h[0].lej.toFixed(2) + ' m de la pared');
  await pH.screenshot({ path: OUT + '/huecos.png' });
  await pH.click('.herr[data-visor=alzado] button[data-t=mover]'); const bxh = bAh.x + bAh.width * 0.48, byh = bAh.y + bAh.height * 0.70;
  await pH.mouse.move(bxh, byh); await pH.mouse.down(); await pH.mouse.move(bxh + 40, byh, { steps: 5 }); await pH.mouse.up(); await pH.waitForTimeout(250);
  const hmh = await pH.evaluate(() => { const M = window.__mesa, a = M.E.alzados[0]; return M.huecoDe(a, a.huecos[0]); });
  ok(Math.abs(hmh.ancho - (huh.m[0].ancho + 40 * kSh)) / hmh.ancho < 0.02, 'arrastrar la esquina agranda la ventana: ' + huh.m[0].ancho.toFixed(2) + ' → ' + hmh.ancho.toFixed(2) + ' m');
  await pH.click('#bDeshacer'); await pH.waitForTimeout(250); const hm2h = await pH.evaluate(() => { const M = window.__mesa, a = M.E.alzados[0]; return M.huecoDe(a, a.huecos[0]); });
  ok(Math.abs(hm2h.ancho - huh.m[0].ancho) < 1e-6, 'deshacer devuelve el tamaño');
  await pH.click('.herr[data-visor=alzado] button[data-t=borrar]'); await clh(bAh, 0.585, 0.78); await pH.waitForTimeout(250);
  ok(await pH.evaluate(() => window.__mesa.E.alzados[0].huecos.length) === 1 && await pH.evaluate(() => window.__mesa.T.g.children.filter(o => o.userData.hueco).length) === 1, 'borrar un hueco (tocando dentro) lo quita también del 3D');
  await pH.click('#bDescargar'); await pH.waitForFunction(() => window.__descarga, null, { timeout: 5000 }).catch(() => {}); const dzh = await pH.evaluate(() => window.__descarga);
  ok(dzh && dzh.texto.includes('"huecos"') && dzh.texto.includes('"ancho_m"') && dzh.texto.includes('"tipo": "ventana"'), 'las medidas del .zip llevan los huecos de cada pieza, en metros');

  // ---- con el dedo (tableta): tocar, dibujar, acabar/cancelar, ángulo recto suelto; y al final arrastrar fotos y deslizar la tira
  const tab = await pagina({ width: 810, height: 1080 }, { hasTouch: true });
  const cdp = await tab.context().newCDPSession(tab);
  const dedo = async (pts, pasos = 10) => { const t = (type, q) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x: q[0], y: q[1], id: 1 }] });
    await t('touchStart', pts[0]); for (let i = 1; i < pts.length; i++) for (let k = 1; k <= pasos; k++) await t('touchMove', [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * k / pasos, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * k / pasos]);
    await t('touchEnd', pts[pts.length - 1]); await tab.waitForTimeout(250); };
  const tbb = id => tab.locator('#' + id).boundingBox(), centro = b => [b.x + b.width / 2, b.y + b.height / 2];
  ok(await tab.evaluate(() => document.getElementById('tira').scrollLeft) === 0 && await tab.locator('#tira .sub').isVisible(), 'la tira empieza con «Subir fotos» a la vista');
  let f0 = await tab.locator('#tira .f >> nth=0').boundingBox(); await tab.touchscreen.tap(...centro(f0)); await tab.waitForTimeout(300);
  ok(await tab.evaluate(() => window.__mesa.E.alzados.length) === 1, 'con el dedo: tocar una foto la manda al alzado');
  const toca = async (R, fx, fy) => { await tab.touchscreen.tap(R.x + R.width * fx, R.y + R.height * fy); await tab.waitForTimeout(90); };
  await tab.locator('.herr[data-visor=alzado] button[data-t=linea]').tap(); let La = await tbb('lAlzado');
  await toca(La, 0.3, 0.3); await toca(La, 0.3, 0.6); await toca(La, 0.6, 0.7);
  ok(await tab.locator('#lAlzado .acciones').isVisible(), 'con el dedo: al dibujar una línea salen «Acabar» y «Cancelar»');
  await tab.locator('#lAlzado .acciones button:has-text("Acabar")').tap(); await tab.waitForTimeout(200);
  let te = await tab.evaluate(() => window.__mesa.E.alzados[0].dibujos); ok(te.length === 1 && te[0].pts.length === 3, '«Acabar» cierra la línea de tres puntos');
  await toca(La, 0.2, 0.2); await toca(La, 0.4, 0.2); await tab.locator('#lAlzado .acciones button:has-text("Cancelar")').tap(); await tab.waitForTimeout(150);
  te = await tab.evaluate(() => ({ n: window.__mesa.E.alzados[0].dibujos.length, tmp: window.__mesa.VA.tmp.length })); ok(te.n === 1 && te.tmp === 0 && !(await tab.locator('#lAlzado .acciones').isVisible()), '«Cancelar» tira lo que llevaba y no guarda nada');
  await tab.locator('.herr[data-visor=planta] button[data-t=linea]').tap(); await tab.locator('#bRecto').tap();
  ok(await tab.locator('#bRecto').getAttribute('aria-pressed') === 'true', 'ángulo recto activado en la planta');
  const Lpl = await tbb('lPlanta');
  await toca(Lpl, 0.2, 0.2); await toca(Lpl, 0.2, 0.4); await toca(Lpl, 0.35, 0.55); await tab.locator('#lPlanta .acciones button:has-text("Acabar")').tap(); await tab.waitForTimeout(150);
  await toca(Lpl, 0.5, 0.2); await toca(Lpl, 0.5, 0.4); await toca(Lpl, 0.62, 0.41); await tab.locator('#lPlanta .acciones button:has-text("Acabar")').tap(); await tab.waitForTimeout(150);
  const dp = await tab.evaluate(() => window.__mesa.E.planta.dibujos.map(d => d.pts));
  const tol = Math.abs(dp[1][2].y - dp[1][1].y);
  const esperado = await tab.evaluate(([w, h]) => { const q = window.__mesa.VP.aI(w * 0.35, h * 0.55); return [q.x, q.y]; }, [Lpl.width, Lpl.height]);
  ok(dp.length === 2 && Math.hypot(dp[0][2].x - esperado[0], dp[0][2].y - esperado[1]) < 0.3, 'ángulo recto activo: un punto a ~50° queda donde se toca, libre');
  ok(tol < 0.2, 'ángulo recto activo: un punto a ~6° de recto se pega (diferencia de ' + tol.toFixed(2) + ' px)');
  await tab.locator('.herr[data-visor=alzado] button[data-t=linea]').tap();
  ok(await tab.locator('#bRecto').getAttribute('aria-pressed') === 'false', 'al pasar al alzado se suelta el ángulo recto');
  await tab.locator('.herr[data-visor=planta] button[data-t=linea]').tap(); await tab.locator('#bRecto').tap(); await tab.locator('.herr[data-visor=alzado] button[data-t=linea]').tap();
  await tab.locator('#bRecto').tap(); await toca(La, 0.1, 0.9); await tab.locator('#lAlzado .acciones button:has-text("Cancelar")').tap();
  ok(await tab.locator('#bRecto').getAttribute('aria-pressed') === 'false', 'tocar el alzado con el ángulo recto activo lo suelta');
  await toca(La, 0.3, 0.2); await toca(La, 0.3, 0.5); await toca(La, 0.7, 0.4); await tab.locator('#lAlzado .acciones button:has-text("Acabar")').tap(); await tab.waitForTimeout(200);
  const libre = await tab.evaluate(([w, h]) => { const V = window.__mesa.VA, d = window.__mesa.E.alzados[0].dibujos.slice(-1)[0], esp = [[0.3, 0.2], [0.3, 0.5], [0.7, 0.4]].map(([fx, fy]) => V.aI(w * fx, h * fy)); return d.pts.map((q, i) => Math.hypot(q.x - esp[i].x, q.y - esp[i].y)); }, [La.width, La.height]);
  ok(libre.length === 3 && libre.every(x => x < 0.3), 'alzado: la línea queda donde se toca, sin atarla a 90° (errores ' + libre.map(x => x.toFixed(2)).join(', ') + ' px)');
  await tab.locator('.herr[data-visor=planta] button[data-t=pieza]').tap(); const Lq = await tbb('lPlanta');
  await toca(Lq, 0.45, 0.6); await toca(Lq, 0.7, 0.6); await toca(Lq, 0.7, 0.85); await toca(Lq, 0.45, 0.85); await tab.locator('#lPlanta .acciones button:has-text("Acabar")').tap(); await tab.waitForTimeout(250);
  await tab.locator('#ficha button[data-c=dos]').tap(); await tab.waitForTimeout(250); await tab.locator('#fGirar').tap(); await tab.waitForTimeout(250);
  te = await tab.evaluate(() => { const p = window.__mesa.E.planta.piezas[0]; return { t: p.cub && p.cub.t, g: p.cub && p.cub.g }; });
  ok(te.t === 'dos' && te.g === 1, 'con el dedo: tocar los iconos de la ficha pone la cubierta y la gira');
  const bf = await tab.locator('#ficha button[data-c=dos]').boundingBox(); ok(bf.height >= 38, 'con el dedo, los iconos de la ficha miden ' + Math.round(bf.height) + ' px de alto');
  // arrastres con el dedo (al final: tras ellos, el programa de pruebas pierde los «clic» siguientes)
  let f1 = await tab.locator('#tira .f >> nth=1').boundingBox(); const Lp = await tbb('lPersp'), cf1 = centro(f1);
  await dedo([cf1, [cf1[0] + 15, cf1[1] - 20], centro(Lp)]);
  te = await tab.evaluate(() => ({ p: window.__mesa.E.perspectivas.length, a: window.__mesa.E.alzados.length, fant: document.querySelectorAll('.fantasma').length }));
  ok(te.p === 1 && te.a === 1 && te.fant === 0, 'con el dedo: arrastrar una foto de la tira a la Perspectiva vacía la pone ahí');
  const s0 = await tab.evaluate(() => document.getElementById('tira').scrollLeft); const f2 = await tab.locator('#tira .f >> nth=2').boundingBox(), cf2 = centro(f2);
  await dedo([cf2, [cf2[0] - 140, cf2[1] + 2]]);
  te = await tab.evaluate(() => ({ s: document.getElementById('tira').scrollLeft, p: window.__mesa.E.perspectivas.length, a: window.__mesa.E.alzados.length }));
  ok(te.s > s0 + 100 && te.p === 1 && te.a === 1, 'con el dedo: deslizar la tira de lado la desplaza sin mover ninguna foto (' + Math.round(s0) + '→' + Math.round(te.s) + ' px)');
  await tab.screenshot({ path: OUT + '/tableta.png' });

  const movil = await pagina({ width: 390, height: 844 });
  ok(await movil.locator('.tabs button').count() === 4, 'móvil: cuatro pestañas');
  await movil.click('.tabs button[data-v=vPersp]'); await movil.waitForTimeout(250); ok(await movil.locator('#vPersp').isVisible() && !(await movil.locator('#vPlanta').isVisible()), 'móvil: la pestaña Perspectiva enseña la perspectiva');
  const ancho = await movil.evaluate(() => document.documentElement.scrollWidth); ok(ancho <= 390, 'sin scroll lateral en móvil: ' + ancho);
  await movil.click('.tabs button[data-v=vPlanta]'); await movil.waitForTimeout(250); await movil.screenshot({ path: OUT + '/movil.png' });

  console.log(errores.length ? 'ERRORES:\n' + errores.join('\n') : 'sin errores en la consola');
  await browser.close();
})();
