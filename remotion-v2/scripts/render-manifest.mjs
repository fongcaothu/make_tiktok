#!/usr/bin/env node
import {createHash, randomUUID} from 'node:crypto';
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from 'node:fs';
import {dirname, extname, isAbsolute, join, resolve} from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const engineRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..');

const usage = () => {
  process.stdout.write(
    'Usage: npm run render -- --manifest /absolute/manifest.json --out /absolute/output.mp4\n' +
      '       npm run check\n',
  );
};

const parseArgs = (argv) => {
  const result = {check: false, manifest: '', out: ''};
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === '--check') result.check = true;
    else if (argv[i] === '--manifest') result.manifest = argv[++i] ?? '';
    else if (argv[i] === '--out') result.out = argv[++i] ?? '';
    else if (argv[i] === '--help' || argv[i] === '-h') {
      usage();
      process.exit(0);
    } else throw new Error(`Unknown argument: ${argv[i]}`);
  }
  return result;
};

const positiveInt = (value, name) => {
  if (!Number.isInteger(value) || value <= 0) {
    throw new Error(`${name} must be a positive integer`);
  }
};

const validateManifest = (value) => {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    throw new Error('Manifest must be a JSON object');
  }
  positiveInt(value.width, 'width');
  positiveInt(value.height, 'height');
  positiveInt(value.fps, 'fps');
  positiveInt(value.durationInFrames, 'durationInFrames');
  if (!Array.isArray(value.layers)) throw new Error('layers must be an array');
  const validTypes = new Set(['image', 'video', 'text', 'element']);
  value.layers.forEach((layer, index) => {
    if (!layer || typeof layer !== 'object' || !validTypes.has(layer.type)) {
      throw new Error(`layers[${index}].type is invalid`);
    }
    if (!Number.isInteger(layer.from) || layer.from < 0) {
      throw new Error(`layers[${index}].from must be a non-negative integer`);
    }
    positiveInt(layer.durationInFrames, `layers[${index}].durationInFrames`);
    if (layer.type === 'text') {
      if (typeof layer.text !== 'string') throw new Error(`layers[${index}].text is required`);
    } else if (layer.type === 'element') {
      // Element khong co file di kem: no la mot component da nam san trong
      // src/elements, chi tra theo slug.
      if (typeof layer.el !== 'string' || !layer.el) {
        throw new Error(`layers[${index}].el is required`);
      }
    } else if (typeof layer.src !== 'string' || !layer.src) {
      throw new Error(`layers[${index}].src is required`);
    }
  });
  return value;
};

const prepareAssets = (manifest, manifestPath, assetDir, jobId) => ({
  ...manifest,
  layers: manifest.layers.map((layer, index) => {
    if (layer.type === 'text' || layer.type === 'element') return layer;
    const source = isAbsolute(layer.src)
      ? layer.src
      : resolve(dirname(manifestPath), layer.src);
    if (!existsSync(source)) throw new Error(`Asset not found: ${source}`);
    const digest = createHash('sha1').update(source).digest('hex').slice(0, 10);
    const filename = `${String(index).padStart(3, '0')}-${digest}${extname(source)}`;
    copyFileSync(source, join(assetDir, filename));
    return {...layer, src: `.engine-assets/${jobId}/${filename}`};
  }),
});

const args = parseArgs(process.argv.slice(2));
const cliPath = join(engineRoot, 'node_modules', '@remotion', 'cli', 'remotion-cli.js');
if (args.check) {
  if (!existsSync(cliPath)) throw new Error('Remotion dependencies are not installed; run npm install');
  process.stdout.write('Remotion engine ready\n');
  process.exit(0);
}
if (!args.manifest || !args.out) {
  usage();
  process.exit(2);
}

const manifestPath = resolve(args.manifest);
const outputPath = resolve(args.out);
if (!existsSync(manifestPath)) throw new Error(`Manifest not found: ${manifestPath}`);
if (!['.mp4', '.webm', '.mov'].includes(extname(outputPath).toLowerCase())) {
  throw new Error('Output must end in .mp4, .webm, or .mov');
}

const manifest = validateManifest(JSON.parse(readFileSync(manifestPath, 'utf8')));
const jobId = randomUUID();
const assetDir = join(engineRoot, 'public', '.engine-assets', jobId);
const jobDir = join(engineRoot, 'runtime', 'jobs', jobId);
const propsPath = join(jobDir, 'props.json');
mkdirSync(assetDir, {recursive: true});
mkdirSync(jobDir, {recursive: true});
mkdirSync(dirname(outputPath), {recursive: true});

try {
  const prepared = prepareAssets(manifest, manifestPath, assetDir, jobId);
  writeFileSync(propsPath, JSON.stringify(prepared, null, 2));
  const transparentWebm = extname(outputPath).toLowerCase() === '.webm';
  const result = spawnSync(
    process.execPath,
    [
      cliPath,
      'render',
      'src/index.ts',
      'ManifestVideo',
      outputPath,
      `--props=${propsPath}`,
      '--overwrite',
      ...(transparentWebm
        ? ['--codec=vp8', '--image-format=png', '--pixel-format=yuva420p']
        : []),
    ],
    {cwd: engineRoot, encoding: 'utf8', stdio: 'inherit'},
  );
  if (result.error) throw result.error;
  if (result.status !== 0) {
    throw new Error(`Remotion render failed with exit code ${result.status ?? 1}`);
  }
} finally {
  rmSync(assetDir, {recursive: true, force: true});
  rmSync(jobDir, {recursive: true, force: true});
}
