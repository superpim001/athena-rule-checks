// Shared helper for the ui-skills page checks (17-20, 23). No dependencies: Node 24 built-in fetch + WebSocket, plus the box's headless Chrome.
// Opens one page in a fresh headless Chrome over CDP, at a phone viewport, and gives evaluate / setViewport / screenshot / close.
// It never deletes anything. Chrome's profile goes in $UI_CHECK_WORK (default /tmp/athena-ui-checks/chrome-profile) and is reused each run.
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export function args(argv, defaults) {
  const out = { _: [], ...defaults };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const k = a.slice(2);
      const next = argv[i + 1];
      if (next === undefined || next.startsWith('--')) out[k] = true;
      else { out[k] = next; i++; }
    } else out._.push(a);
  }
  return out;
}

export function toUrl(t) {
  return /^(https?|file):/.test(t) ? t : pathToFileURL(path.resolve(t)).href;
}

// In-page library, injected once per document. Self-contained on purpose.
const PAGE_LIB = '(' + function () {
  if (window.__uic) return;
  const cv = document.createElement('canvas'); cv.width = cv.height = 1;
  const cx = cv.getContext('2d', { willReadFrequently: true });
  // Any CSS colour (oklch, lab, color-mix...) to sRGB [r,g,b,a 0-1] by painting one pixel.
  function rgba(c) {
    if (!c || c === 'transparent') return [0, 0, 0, 0];
    cx.clearRect(0, 0, 1, 1); cx.fillStyle = 'rgba(1,2,3,0)'; cx.fillStyle = c;
    cx.fillRect(0, 0, 1, 1);
    const d = cx.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], d[3] / 255];
  }
  function vis(el) {
    const s = getComputedStyle(el);
    if (s.display === 'none' || s.visibility === 'hidden' || s.contentVisibility === 'hidden') return false;
    for (let e = el; e; e = e.parentElement) if (parseFloat(getComputedStyle(e).opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 1 && r.height > 1;
  }
  function sel(el) {
    const parts = [];
    while (el && el.nodeType === 1 && parts.length < 4) {
      let p = el.tagName.toLowerCase();
      if (el.id) { parts.unshift(p + '#' + el.id); break; }
      const al = el.getAttribute('aria-label') || el.getAttribute('title');
      if (al) p += '[' + (el.getAttribute('aria-label') ? 'aria-label' : 'title') + '="' + al.slice(0, 32) + '"]';
      else if (el.classList.length) p += '.' + [...el.classList].slice(0, 2).join('.');
      parts.unshift(p); el = el.parentElement;
    }
    return parts.join(' > ');
  }
  function label(el) {
    return (el.getAttribute('aria-label') || el.getAttribute('title') || el.innerText || el.value || el.getAttribute('placeholder') || '')
      .trim().replace(/\s+/g, ' ').slice(0, 48);
  }
  function opacityChain(el) { let o = 1; for (let e = el; e; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity); return o; }
  // Background behind el: composite ancestor background colours. Stops at the first opaque one.
  // unknown = an image or gradient sits in the stack, so the number needs a person.
  function bgOf(el) {
    const layers = []; let unknown = null;
    for (let e = el; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.backgroundImage && s.backgroundImage !== 'none' && !unknown) unknown = 'background-image on ' + sel(e);
      const c = rgba(s.backgroundColor);
      if (c[3] > 0) { layers.push(c); if (c[3] >= 0.999) break; }
    }
    let base = [255, 255, 255];
    let assumed = !(layers.length && layers[layers.length - 1][3] >= 0.999);
    for (const c of layers.reverse()) base = base.map((v, i) => c[i] * c[3] + v * (1 - c[3]));
    return { rgb: base, unknown, assumedWhite: assumed };
  }
  function lum(rgb) {
    const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2]);
  }
  function ratio(a, b) { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function hex(rgb) { return '#' + rgb.map((v) => Math.round(v).toString(16).padStart(2, '0')).join(''); }
  function textEls() {
    const out = [];
    for (const el of document.body.querySelectorAll('*')) {
      if (/^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|SVG|PATH)$/i.test(el.tagName)) continue;
      const own = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim().length);
      if (own && vis(el)) out.push(el);
    }
    return out;
  }
  const INTERACTIVE = 'a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[role=link],[role=tab],[role=checkbox],[role=switch],[role=menuitem],[role=radio],[role=slider],[role=option],[onclick],[tabindex]:not([tabindex="-1"])';
  window.__uic = { rgba, vis, sel, label, bgOf, lum, ratio, hex, textEls, opacityChain, INTERACTIVE };
}.toString() + ')()';

export async function openPage(target, opts = {}) {
  const width = +(opts.width || 390), height = +(opts.height || 844), dsf = +(opts.dsf || 1);
  const work = process.env.UI_CHECK_WORK || '/tmp/athena-ui-checks';
  const profile = path.join(work, 'chrome-profile');
  mkdirSync(profile, { recursive: true });
  const chrome = spawn(process.env.CHROME || '/usr/bin/google-chrome', [
    '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
    '--no-default-browser-check', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank',
  ], { stdio: ['ignore', 'ignore', 'pipe'] });
  const wsUrl = await new Promise((res, rej) => {
    let buf = '';
    const t = setTimeout(() => rej(new Error('chrome did not start in 20 s')), 20000);
    chrome.stderr.on('data', (d) => { buf += d; const m = buf.match(/DevTools listening on (ws:\/\/\S+)/); if (m) { clearTimeout(t); res(m[1]); } });
    chrome.on('exit', (c) => rej(new Error('chrome exited ' + c + ': ' + buf.slice(-300))));
  });
  const port = new URL(wsUrl).port;
  let pageT = null;
  for (let i = 0; i < 20 && !pageT; i++) {
    const list = await (await fetch('http://127.0.0.1:' + port + '/json/list')).json();
    pageT = list.find((t) => t.type === 'page');
    if (!pageT) await sleep(200);
  }
  const ws = new WebSocket(pageT.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = () => rej(new Error('cdp socket failed')); });
  let id = 0; const pending = new Map(); const listeners = new Set();
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(new Error(m.error.message)) : p.res(m.result); }
    else for (const f of listeners) f(m);
  };
  const send = (method, params = {}) => new Promise((res, rej) => { const i = ++id; pending.set(i, { res, rej }); ws.send(JSON.stringify({ id: i, method, params })); });
  await send('Page.enable'); await send('Runtime.enable');
  const setViewport = async (w, h = height) => {
    await send('Emulation.setDeviceMetricsOverride', { width: +w, height: +h, deviceScaleFactor: dsf, mobile: true });
    await sleep(500);
  };
  const goto = async (url) => {
    const loaded = new Promise((res) => { const f = (m) => { if (m.method === 'Page.loadEventFired') { listeners.delete(f); res(); } }; listeners.add(f); });
    await send('Page.navigate', { url: toUrl(url) });
    await Promise.race([loaded, sleep(30000)]);
    await sleep(+(opts.settle || 1200));
    await send('Runtime.evaluate', { expression: PAGE_LIB });
  };
  const evaluate = async (fn, arg) => {
    await send('Runtime.evaluate', { expression: PAGE_LIB });
    const r = await send('Runtime.evaluate', { expression: '(' + fn.toString() + ')(' + JSON.stringify(arg === undefined ? null : arg) + ')', returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error((r.exceptionDetails.exception && r.exceptionDetails.exception.description) || r.exceptionDetails.text);
    return r.result.value;
  };
  const key = async (k, code, vk, modifiers = 0) => {
    await send('Input.dispatchKeyEvent', { type: 'keyDown', key: k, code, windowsVirtualKeyCode: vk, modifiers });
    await send('Input.dispatchKeyEvent', { type: 'keyUp', key: k, code, windowsVirtualKeyCode: vk, modifiers });
  };
  const screenshot = async (file, full = false) => {
    const p = { format: 'png', captureBeyondViewport: !!full };
    const r = await send('Page.captureScreenshot', p);
    mkdirSync(path.dirname(file), { recursive: true });
    writeFileSync(file, Buffer.from(r.data, 'base64'));
  };
  const close = async () => { try { ws.close(); } catch {} chrome.kill('SIGTERM'); await new Promise((r) => { chrome.once('exit', r); setTimeout(r, 3000); }); };
  await setViewport(width, height);
  await goto(target);
  return { send, evaluate, setViewport, goto, key, screenshot, close, width, height };
}

// Shared exit: prints RESULT line, writes optional json, exits 0 PASS / 1 BLOCK.
export function finish(name, data, fails, summary, jsonPath) {
  if (jsonPath) { mkdirSync(path.dirname(path.resolve(jsonPath)), { recursive: true }); writeFileSync(jsonPath, JSON.stringify(data, null, 2)); }
  console.log('RESULT: ' + (fails ? 'BLOCK' : 'PASS') + ' ' + name + ' ' + summary);
  process.exit(fails ? 1 : 0);
}

export function usage(line) { console.error('usage: ' + line); process.exit(2); }
