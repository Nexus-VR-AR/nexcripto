// Gera favicons PNG a partir de favicon.svg: node tools/build_icons.js
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
(async () => {
  const root = path.resolve(__dirname, '..');
  const svg = fs.readFileSync(path.join(root, 'favicon.svg'), 'utf8');
  const b = await chromium.launch();
  const p = await b.newPage();
  const shot = async (size, file, opts = {}) => {
    const pad = opts.pad || 0, bg = opts.bg || 'transparent';
    const inner = size - pad * 2;
    await p.setViewportSize({ width: size, height: size });
    await p.setContent(`<html><body style="margin:0;background:${bg};width:${size}px;height:${size}px;display:flex;align-items:center;justify-content:center">${svg.replace('<svg ', `<svg width="${Math.round(inner * 100 / 110)}" height="${inner}" `)}</body></html>`);
    await p.screenshot({ path: path.join(root, file), omitBackground: bg === 'transparent' });
  };
  await shot(16, 'favicon-16.png');
  await shot(32, 'favicon-32.png');
  await shot(48, 'favicon-48.png');
  await shot(180, 'apple-touch-icon.png', { bg: '#0B0D12', pad: 26 });
  await shot(192, 'icon-192.png', { bg: '#0B0D12', pad: 28 });
  await shot(512, 'icon-512.png', { bg: '#0B0D12', pad: 76 });
  await b.close();
  console.log('ok');
})();
