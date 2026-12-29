// Node adapter for Mozilla PDF.js 6.5.438. No viewer UI is simulated.
import fs from 'node:fs';
import path from 'node:path';
import * as pdfjs from 'pdfjs-dist/legacy/build/pdf.mjs';
import {createCanvas} from '@napi-rs/canvas';

globalThis.pdfjsLib = pdfjs;
globalThis.document = {createElement: () => ({style: {}}), documentElement: {style: {}}};
globalThis.window = globalThis;
window.requestAnimationFrame = cb => setTimeout(cb, 0);
const {EventBus, PDFFindController} = await import('pdfjs-dist/legacy/web/pdf_viewer.mjs');

async function find(doc, query) {
  const eventBus = new EventBus();
  const linkService = {page: 1, pagesCount: doc.numPages};
  const controller = new PDFFindController({eventBus, linkService, delay: 0,
      updateMatchesCountOnProgress: false});
  controller.setDocument(doc);
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => reject(Error('Find timeout: '+query)), 10000);
    eventBus.on('updatefindmatchescount', () => {
      clearTimeout(timeout);
      resolve(Array.from(controller.pageMatches, hits => hits?.length ?? 0));
    });
    eventBus.dispatch('find', {query, type: '', caseSensitive: true, entireWord: false,
      matchDiacritics: true, findPrevious: false, highlightAll: true});
  });
}

for (const folder of process.argv.slice(2)) {
  const expected = fs.readFileSync(path.join(folder,'source.txt'),'utf8').trimEnd().split('\n');
  const data = new Uint8Array(fs.readFileSync(path.join(folder,'words.pdf')));
  const task = pdfjs.getDocument({data, standardFontDataUrl:
    new URL('../../standard_fonts/', import.meta.resolve('pdfjs-dist/legacy/build/pdf.mjs')).pathname});
  const doc = await task.promise;
  const result = {version: pdfjs.version, pages: [], find: []};
  for (let i=1; i<=doc.numPages; i++) {
    const page = await doc.getPage(i);
    const viewport = page.getViewport({scale: 2});
    const canvas = createCanvas(viewport.width, viewport.height);
    await page.render({canvasContext: canvas.getContext('2d'), viewport}).promise;
    fs.writeFileSync(path.join(folder,'pdfjs-'+i+'.png'),canvas.toBuffer('image/png'));
    const {items} = await page.getTextContent();
    const lines = items.map(x=>x.str+(x.hasEOL?'\n':'')).join('').trimEnd().split('\n');
    result.pages.push({lines, exact: expected.filter((s,j)=>lines[j]===s).length});
  }
  for (const query of expected) result.find.push({query, hits: await find(doc,query)});
  result.control = await find(doc, result.pages[0].lines[0]);
  fs.writeFileSync(path.join(folder,'pdfjs.json'),JSON.stringify(result,null,2));
  console.log(folder, result.pages.map(p=>p.exact),result.find.map(q=>q.hits));
  await task.destroy();
}
