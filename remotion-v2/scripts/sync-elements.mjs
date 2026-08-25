#!/usr/bin/env node
// Keo bo Remotion Elements (https://www.remotion.dev/elements) ve du an.
//
// Elements KHONG phai mot goi npm: moi element la MOT file .tsx nam trong repo
// remotion-dev/remotion, duoc thiet ke de chep vao du an roi sua. Trang web co
// nut "Install in Studio" nhung no chi ban file vao mot Remotion Studio dang
// chay; khong co lenh CLI nao de lay ca bo. Script nay lam viec do va lam lai
// duoc: chay lai la dong bo voi ban moi nhat tren nhanh main.
//
//   node scripts/sync-elements.mjs           # tai ve + sinh registry
//   node scripts/sync-elements.mjs --check    # chi bao co gi lech, khong ghi
//
// Dung API cay git MOT lan (API khong dang nhap chi cho 60 request/gio), roi
// tai tung file qua raw.githubusercontent — duong do khong an vao han muc do.

import {mkdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';

const REPO = 'remotion-dev/remotion';
const BRANCH = 'main';
const DOCS = 'packages/docs';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const OUT = join(ROOT, 'src', 'elements');
const CHECK = process.argv.includes('--check');

const raw = (path) =>
  fetch(`https://raw.githubusercontent.com/${REPO}/${BRANCH}/${path}`).then((r) => {
    if (!r.ok) throw new Error(`${r.status} ${r.statusText} — ${path}`);
    return r.text();
  });

const tree = async () => {
  const url = `https://api.github.com/repos/${REPO}/git/trees/${BRANCH}?recursive=1`;
  const res = await fetch(url, {headers: {accept: 'application/vnd.github+json'}});
  if (!res.ok) {
    const hint = res.status === 403
      ? ' — het han muc API cua GitHub cho IP nay, doi mot lat roi chay lai'
      : '';
    throw new Error(`Khong doc duoc cay repo: ${res.status}${hint}`);
  }
  const body = await res.json();
  if (body.truncated) throw new Error('Cay repo bi cat bot, khong liet ke du element');
  return body.tree.map((n) => n.path);
};

// element-definitions.ts la noi DUY NHAT khai kich thuoc / fps / do dai that cua
// tung element. Doc thang tu do chu dung doan: mot element 640x200 ma dung
// khung 1920x1080 thi no nam lot thom giua khung den.
const parseDefinitions = (src) => {
  const imports = new Map();      // 'category/slug' -> {component, file}
  // Dong import co the tra dai nhieu dong va mang theo ca thu khac ngoai
  // component (upstream vua doi dung kieu do voi product-collection). Lay
  // binding dau tien viet hoa chu cai dau — do la component.
  for (const m of src.matchAll(
    /import\s*\{([^}]*)\}\s*from\s*'[^']*\/elements\/([^']+)\/([^'/]+)';/g)) {
    const component = m[1].split(',')
      .map((x) => x.trim())
      .find((x) => /^[A-Z]\w*$/.test(x));
    if (!component) continue;
    imports.set(m[2], {component, file: m[3]});
  }

  const defs = [];
  for (const m of src.matchAll(/^\t'([^']+)': \{$/gm)) {
    const slug = m[1];
    // Cat dung khoi cua entry nay: tu dau '{' toi dong '\t},' dau tien.
    const from = m.index + m[0].length;
    const end = src.indexOf('\n\t},', from);
    const body = src.slice(from, end);
    const num = (key) => {
      const hit = body.match(new RegExp(`\\b${key}: (-?\\d+)`));
      return hit ? Number(hit[1]) : null;
    };
    const str = (key) => {
      const hit = body.match(new RegExp(`\\b${key}: '([^']*)'`));
      return hit ? hit[1] : null;
    };
    // Chi lay trong khoi `dependencies: [...]`. Khoi `contributors` cung co
    // khoa `name`, quet ca body thi ten nguoi dong gop lot vao danh sach goi.
    const depBlock = body.match(/dependencies: \[([\s\S]*?)\]/);
    const deps = depBlock
      ? [...depBlock[1].matchAll(/name: '([^']+)'/g)].map((d) => d[1]) : [];
    // Anh/clip xem truoc do remotion.media phuc vu. Ban dung khong chay duoc
    // React nen no lay tam anh nay lam mat cua element trong thu vien va trong
    // khung xem thu — vi tri, co, nhip thi van tinh that.
    const poster = (body.match(/posterUrl:\s*\n?\s*'([^']+)'/) || [])[1] || null;
    const imp = imports.get(slug);
    if (!imp) throw new Error(`${slug}: khong thay dong import tuong ung`);
    defs.push({
      slug,
      component: imp.component,
      file: imp.file,
      width: num('width'),
      height: num('height'),
      fps: num('fps') ?? 30,
      durationInFrames: num('durationInFrames') ?? 150,
      installationMode: str('installationMode'),
      dependencies: deps,
      poster,
    });
  }
  return defs;
};

const titleCase = (slug) =>
  slug.split('/').pop().split('-')
    .map((w) => w[0].toUpperCase() + w.slice(1)).join(' ');

const main = async () => {
  const paths = await tree();
  const tsx = paths.filter((p) =>
    p.startsWith(`${DOCS}/elements/`) && p.endsWith('.tsx'));
  if (!tsx.length) throw new Error('Khong thay file element nao trong repo');

  const defs = parseDefinitions(
    await raw(`${DOCS}/src/components/Elements/element-definitions.ts`));

  const files = [];
  for (const def of defs) {
    const want = `${DOCS}/elements/${def.slug}/${def.file}.tsx`;
    if (!tsx.includes(want)) throw new Error(`${def.slug}: khong thay ${want}`);
    files.push({def, path: want, code: await raw(want)});
  }

  const registry = `// SINH TU DONG boi scripts/sync-elements.mjs — dung sua tay.
// Nguon: https://github.com/${REPO}/tree/${BRANCH}/${DOCS}/elements
${files.map(({def}) =>
  `import {${def.component}} from './${def.slug}/${def.file}';`).join('\n')}

export type ElementEntry = {
  readonly slug: string;
  readonly title: string;
  readonly component: React.FC;
  readonly width: number;
  readonly height: number;
  readonly fps: number;
  readonly durationInFrames: number;
};

export const ELEMENTS: ElementEntry[] = [
${files.map(({def}) => `  {slug: '${def.slug}', title: ${
  JSON.stringify(titleCase(def.slug))}, component: ${def.component} as React.FC,
   width: ${def.width}, height: ${def.height}, fps: ${def.fps}, durationInFrames: ${
  def.durationInFrames}},`).join('\n')}
];
`;

  const deps = [...new Set(files.flatMap(({def}) => def.dependencies))].sort();

  if (CHECK) {
    let drift = 0;
    for (const {def, code} of files) {
      const local = join(OUT, def.slug, `${def.file}.tsx`);
      let have = null;
      try { have = readFileSync(local, 'utf8'); } catch { /* chua co */ }
      if (have !== code) { drift += 1; console.log(`  khac: ${def.slug}`); }
    }
    console.log(drift
      ? `${drift}/${files.length} element khac ban tren main`
      : `${files.length} element trung khop ban tren main`);
    return;
  }

  rmSync(OUT, {recursive: true, force: true});
  for (const {def, code} of files) {
    const dest = join(OUT, def.slug, `${def.file}.tsx`);
    mkdirSync(dirname(dest), {recursive: true});
    writeFileSync(dest, code);
  }
  writeFileSync(join(OUT, 'registry.gen.ts'), registry);
  // Ban muc luc cho PHIA KIA: webui.py doc file nay de kiem slug gui len va de
  // do thu vien element ra ban dung. Dung JSON chu dung bat Python doc TS.
  writeFileSync(join(OUT, 'elements.json'), JSON.stringify(
    files.map(({def}) => ({
      slug: def.slug,
      title: titleCase(def.slug),
      category: def.slug.split('/')[0],
      width: def.width,
      height: def.height,
      fps: def.fps,
      durationInFrames: def.durationInFrames,
      poster: def.poster,
    })), null, 1) + '\n');

  console.log(`Da lay ${files.length} element vao src/elements/`);
  console.log(`Phu thuoc can co: ${deps.join(' ')}`);
  const assets = files.filter(({code}) => code.includes('staticFile('));
  if (assets.length) {
    console.log(`Can file trong public/: ${
      assets.map(({def}) => def.slug).join(', ')}`);
  }
};

main().catch((err) => {
  console.error(String(err.message || err));
  process.exit(1);
});
