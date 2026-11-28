#!/usr/bin/env node
/**
 * After `vite build`, copy assets into Django's static/ and index.html into templates/.
 * Django then serves the SPA from a single runserver process.
 */
import { cpSync, mkdirSync, rmSync, renameSync, existsSync, writeFileSync, readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const frontendRoot = join(__dirname, '..');
const projectRoot = join(frontendRoot, '..');
const distDir = join(frontendRoot, 'dist');
const staticDest = join(projectRoot, 'static', 'frontend');
const templateDest = join(projectRoot, 'templates', 'frontend');

if (!existsSync(join(distDir, 'index.html'))) {
  console.error('No frontend/dist/index.html — run vite build first.');
  process.exit(1);
}

rmSync(staticDest, { recursive: true, force: true });
mkdirSync(staticDest, { recursive: true });
mkdirSync(templateDest, { recursive: true });

cpSync(distDir, staticDest, { recursive: true });

const indexSrc = join(staticDest, 'index.html');
const indexDest = join(templateDest, 'index.html');
renameSync(indexSrc, indexDest);

// Marker so Django can detect a fresh deploy without parsing the HTML.
writeFileSync(
  join(staticDest, '.build-stamp'),
  `${new Date().toISOString()}\n`,
  'utf8',
);

const html = readFileSync(indexDest, 'utf8');
if (!html.includes('/static/frontend/')) {
  console.warn(
    'Warning: built index.html does not reference /static/frontend/ — check vite base.',
  );
}

console.log('Frontend build copied:');
console.log(`  assets  → ${staticDest}`);
console.log(`  template→ ${indexDest}`);
