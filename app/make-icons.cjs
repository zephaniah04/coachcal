// Creates the source images that `npx @capacitor/assets generate` turns into Android icons + splash.
const sharp = require('sharp');
const path = require('path');
const IMG = path.join(__dirname, '..', 'assets', 'img');
const NAVY = '#011E46';
const out = (f) => path.join(__dirname, 'assets', f);

async function canvas(size, bg) {
  return sharp({ create: { width: size, height: size, channels: 4, background: bg } });
}
async function fit(file, width) {
  return sharp(path.join(IMG, file)).resize({ width, kernel: 'lanczos3' }).png().toBuffer();
}
(async () => {
  const crest = await fit('CSRTeamlogo.png', 640);
  const crestSmall = await fit('CSRTeamlogo.png', 560);
  // Legacy / round icon: crest on navy
  await (await canvas(1024, NAVY)).composite([{ input: crest, gravity: 'center' }]).png().toFile(out('icon-only.png'));
  // Adaptive icon: transparent foreground (kept inside the safe zone) + navy background
  await (await canvas(1024, { r: 0, g: 0, b: 0, alpha: 0 })).composite([{ input: crestSmall, gravity: 'center' }]).png().toFile(out('icon-foreground.png'));
  await (await canvas(1024, NAVY)).png().toFile(out('icon-background.png'));
  // Splash: reversed wordmark on navy
  const word = await fit('cslogofinalwhitered2026.webp', 1100);
  for (const f of ['splash.png', 'splash-dark.png']) {
    await (await canvas(2732, NAVY)).composite([{ input: word, gravity: 'center' }]).png().toFile(out(f));
  }
  console.log('icon sources written');
})();
