#!/usr/bin/env node
// 用 Android Chrome 视口读取真实 computed style，验证 MiSans 优先、同源字体回退和 KaTeX 隔离。
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const YAML = require('yaml');
let chromium;
try {
  ({ chromium } = require(process.env.KB_PLAYWRIGHT || 'playwright'));
} catch (error) {
  console.error('需要 Playwright：请安装 playwright 或设置 KB_PLAYWRIGHT。');
  console.error(String(error).slice(0, 300));
  process.exit(2);
}

const base = process.env.KB_URL || 'http://127.0.0.1:8080';
const out = process.env.KB_FONT_OUT || 'evidence/playwright-fonts.json';
let siteConfig;
try {
  siteConfig = YAML.parse(fs.readFileSync('quartz.config.yaml', 'utf8'));
} catch (error) {
  console.error('无法读取或解析 quartz.config.yaml；请确认在仓库根目录执行并检查 YAML 语法。');
  console.error(String(error).slice(0, 300));
  process.exit(2);
}
const configuredHost = String(siteConfig?.configuration?.baseUrl || '').replace(/^https?:\/\//i, '').replace(/\/$/, '');
if (!configuredHost) {
  console.error('quartz.config.yaml 的 configuration.baseUrl 不能为空；拒绝在未识别站点地址时执行生产环境字体验收。');
  process.exit(2);
}
const productionHost = new RegExp(`^https://${configuredHost.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}/?$`, 'i');
const pages = ['/player/antimatter-dimensions', '/developer/architecture', '/developer/architecture/web', '/player/original/ow-infinity', '/player/original/ow-v'];

const sampleKinds = {
  body: 'ordinary',
  heading: 'ordinary',
  ordinary: 'ordinary',
  explorer: 'ordinary',
  search: 'ordinary',
  table: 'ordinary',
  code: 'code',
  math: 'math',
};

const requiredByPage = {
  '/player/antimatter-dimensions': new Set(['body', 'heading', 'ordinary', 'explorer', 'search']),
  '/developer/architecture': new Set(['body', 'heading', 'ordinary', 'explorer', 'search']),
  '/developer/architecture/web': new Set(['body', 'heading', 'ordinary', 'explorer', 'search', 'code']),
  '/player/original/ow-infinity': new Set(['body', 'heading', 'ordinary', 'explorer', 'search', 'math']),
  '/player/original/ow-v': new Set(['body', 'heading', 'ordinary', 'explorer', 'search', 'table']),
};

function familyAllowed(kind, family) {
  const value = String(family || '').toLowerCase();
  if (kind === 'code') return /oreki jetbrains mono\b/.test(value) && /ui-monospace/.test(value);
  if (kind === 'math') return /\bkatex[-_ ]?(?:ams|cal(?:igraphic)?|fraktur|main|math|sans[- ]?serif|script|size[1-4]|typewriter)\b/i.test(value)
    && !/^\s*sans-serif\b/i.test(value.trim());
  return /^"?misans (?:tc )?variable\b/.test(value) && /oreki noto cjk/.test(value) && /system-ui/.test(value)
    && !/source sans|schibsted|roboto|ibm plex|inter|open sans|lato|poppins|nunito/.test(value);
}

async function inspect(page) {
  return page.evaluate(() => {
    const ordinary = [...document.querySelectorAll('body *')]
      .filter((el) => {
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0 && (el.textContent || '').trim()
          && !el.closest('pre, code, kbd, samp, .katex, .math-inline, .math-block')
          && !['SCRIPT', 'STYLE', 'SVG', 'PATH'].includes(el.tagName);
      })
      .map((el) => getComputedStyle(el).fontFamily);
    const scientific = [...document.querySelectorAll('body *')]
      .filter((el) => el.children.length === 0)
      .filter((el) => {
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0 && (el.textContent || '').trim()
          && /(?<![A-Za-z0-9])(?:\d{1,3}(?:\.\d+)?)\s*[eE][+-]?\d+(?![A-Za-z0-9])|(?<!\d)e\d{2,}|(?<![A-Za-z0-9])\d{1,3}(?:\.\d+)?\s*[×x]\s*10\^\d/.test(el.textContent)
          && !el.closest('pre, code, kbd, samp, .katex, .math-inline, .math-block')
          && !['SCRIPT', 'STYLE', 'SVG', 'PATH'].includes(el.tagName);
      })
      .map((el) => ({ text: (el.textContent || '').trim().slice(0, 120), fontFamily: getComputedStyle(el).fontFamily }));
    const sample = (name, selector) => {
      const el = document.querySelector(selector);
      if (!el) return { name, selector, missing: true, text: '', fontFamily: '' };
      const style = getComputedStyle(el);
      return { name, selector, missing: false, text: (el.textContent || '').trim().slice(0, 100), fontFamily: style.fontFamily };
    };
    return {
      samples: [
        ['body', 'body'],
        ['heading', 'article h1, h1'],
        ['ordinary', 'article p, article li, article td, article blockquote'],
        ['explorer', '.explorer'],
        ['search', '.search input'],
        ['table', 'article table'],
        ['code', 'article pre code'],
        ['math', '.katex'],
      ].map(([name, selector]) => sample(name, selector)),
      ordinaryFamilies: [...new Set(ordinary)],
      scientific,
      thirdPartyFonts: performance.getEntriesByType('resource').map((entry) => entry.name)
        .filter((name) => /fonts\.(googleapis|gstatic)|typekit/i.test(name)),
    };
  });
}

async function verifyOpenFonts(context, page) {
  const probes = [
    { id: 'font-probe-sc', lang: 'zh-CN', text: '骨直令', family: 'Noto Sans SC' },
    { id: 'font-probe-tc', lang: 'zh-Hant', text: '骨直令', family: 'Noto Sans TC' },
    { id: 'font-probe-code', text: 'const save = 123;', family: 'JetBrains Mono', code: true },
  ];
  await page.evaluate((samples) => {
    for (const sample of samples) {
      const node = document.createElement(sample.code ? 'code' : 'span');
      node.id = sample.id;
      node.textContent = sample.text;
      if (sample.lang) node.lang = sample.lang;
      const container = document.querySelector('article');
      if (!container) throw new Error('字形测试页面没有正文容器');
      container.append(node);
    }
  }, probes);
  await page.evaluate(() => document.fonts.ready);
  const session = await context.newCDPSession(page);
  try {
    await session.send('DOM.enable');
    await session.send('CSS.enable');
    const { root } = await session.send('DOM.getDocument');
    const errors = [];
    for (const sample of probes) {
      const { nodeId } = await session.send('DOM.querySelector', { nodeId: root.nodeId, selector: '#' + sample.id });
      const { fonts } = await session.send('CSS.getPlatformFontsForNode', { nodeId });
      const 已渲染字形数 = fonts.reduce((sum, font) => sum + font.glyphCount, 0);
      if (已渲染字形数 !== [...sample.text].length
        || fonts.some((font) => !font.familyName.includes(sample.family) || !font.isCustomFont)) {
        errors.push('rendered-fallback:' + sample.id + ':' + JSON.stringify(fonts));
      }
    }
    return errors;
  } finally {
    await session.detach();
  }
}

async function main() {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    viewport: { width: 412, height: 915 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2,
    userAgent: 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/141.0 Mobile Safari/537.36',
  });
  const page = await context.newPage();
  const result = { base, viewport: { width: 412, height: 915 }, pages: {}, errors: [] };
  if (productionHost.test(base) && process.env.KB_ALLOW_PRODUCTION !== '1') {
    result.errors.push('production-url-requires-KB_ALLOW_PRODUCTION=1');
  }
  for (const slug of pages) {
    const response = await page.goto(base + slug, { waitUntil: 'networkidle' });
    if (!response || response.status() !== 200) {
      result.errors.push(`http:${slug}:${response ? response.status() : 'no-response'}`);
    }
    const inspected = await inspect(page);
    result.pages[slug] = inspected;
    for (const name of requiredByPage[slug]) {
      const sample = inspected.samples.find((item) => item.name === name);
      if (!sample || sample.missing) result.errors.push(`missing-sample:${slug}:${name}`);
      else if (!familyAllowed(sampleKinds[name], sample.fontFamily)) {
        result.errors.push(`font-family:${slug}:${name}:${sample.fontFamily}`);
      }
    }
    for (const sample of inspected.scientific) {
      if (!familyAllowed('ordinary', sample.fontFamily))
        result.errors.push(`scientific-font:${slug}:${sample.text}:${sample.fontFamily}`);
    }
    fs.mkdirSync(path.dirname(out), { recursive: true });
    await page.screenshot({ path: `${path.dirname(out)}/font-${slug.replace(/\W+/g, '-').replace(/^-|-$/g, '')}.png`, fullPage: true });
  }
  if (process.platform === 'linux') {
    // Chromium needs a default face for layout. Limit lookup to DejaVu on this runner.
    const isolated = fs.mkdtempSync(path.join(os.tmpdir(), 'wiki-fontconfig-'));
    const config = path.join(isolated, 'fonts.conf');
    try {
      fs.writeFileSync(config, [
        '<?xml version="1.0"?>',
        '<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">',
        '<fontconfig>',
        '<dir>/usr/share/fonts/truetype/dejavu</dir>',
        '<cachedir prefix="relative">cache</cachedir>',
        '</fontconfig>',
      ].join('\n'));
      const fallbackBrowser = await chromium.launch({
        headless: true,
        env: { ...process.env, FONTCONFIG_FILE: config },
      });
      try {
        const fallbackContext = await fallbackBrowser.newContext();
        const fallbackPage = await fallbackContext.newPage();
        await fallbackPage.goto(base + '/developer/architecture/web', { waitUntil: 'load' });
        result.errors.push(...await verifyOpenFonts(fallbackContext, fallbackPage));
        result.renderedFallbackCheck = result.errors.some((error) => error.startsWith('rendered-fallback:')) ? 'FAIL' : 'PASS';
      } finally {
        await fallbackBrowser.close();
      }
    } finally {
      fs.rmSync(isolated, { recursive: true });
    }
  } else {
    result.renderedFallbackCheck = 'NOT RUN (isolated Linux fontconfig required)';
    if (process.env.KB_REQUIRE_RENDERED_FALLBACK === '1') {
      result.errors.push('rendered-fallback:needs-isolated-linux-fonts');
    }
  }
  await browser.close();

  // KaTeX 节点可能被 Quartz 包在可见的数学容器中；它们不属于普通文本，
  // 从普通字体一致性集合中排除，但仍由上面的 math sample 单独验收。
  const families = [...new Set(Object.values(result.pages)
    .flatMap((item) => item.ordinaryFamilies)
    .filter((family) => !/KaTeX|math/i.test(family)))];
  const thirdParty = Object.values(result.pages).flatMap((item) => item.thirdPartyFonts);
  if (families.length !== 1) result.errors.push(`ordinary-font-families:${families.join('|')}`);
  if (thirdParty.length) result.errors.push(`third-party-fonts:${thirdParty.join('|')}`);
  fs.writeFileSync(out, JSON.stringify(result, null, 2));
  console.log(JSON.stringify({ families, thirdParty, renderedFallbackCheck: result.renderedFallbackCheck, errors: result.errors }, null, 2));
  process.exit(result.errors.length ? 1 : 0);
}

main().catch((error) => { console.error(error); process.exit(2); });
