// Produce an isolated experimental worker, never modify node_modules.
import fs from 'node:fs';
import {createHash} from 'node:crypto';
const input = new URL('./pdf.worker.mjs', import.meta.resolve('pdfjs-dist/legacy/build/pdf.mjs'));
let code = fs.readFileSync(input, 'utf8');
if (createHash('sha256').update(code).digest('hex') !==
    '8336aabf764cb08c818555a2fd2545e4fed10837146de927564875c93b3c4f83') {
  throw Error('Expected pdfjs-dist 6.5.438 legacy worker');
}
function edit(before, after) {
  if (code.split(before).length !== 2) throw Error('Unexpected worker structure');
  code = code.replace(before, () => after);
}
// Collect pre-bidi strings for one horizontal, single-line /Span. Do not trust
// arbitrary replacement text. Require ToUnicode to agree word by word.
edit('    function runBidiTransform(textChunk) {', String.raw`
    let proofSpan = null;
    function finishProofSpan() {
      const scope = proofSpan;
      proofSpan = null;
      if (!scope || scope.items !== textContent.items) return;
      const chunks = scope.items.slice(scope.start).filter(item => item.str);
      if (!chunks.length || chunks.length !== scope.words.length) return;
      if (!scope.words.every((w,i) => w.length > 0 &&
          Math.abs(chunks[i].transform[5] - chunks[0].transform[5]) < 0.01)) return;
      const actual = stringToPDFString(scope.value);
      // Mixed compounds already carry their trailing RTL separator.
      const separator = actual === scope.words.join("") ? "" : " ";
      if (actual !== scope.words.join(separator)) return;
      for (let i=0; i<chunks.length; i++) {
        chunks[i].str = scope.words[i] + (i+1 < chunks.length ? separator : "");
        chunks[i].dir = "rtl";
      }
    }
    function runBidiTransform(textChunk) {`);
edit('      let text = textChunk.str.join("");', `      let text = textChunk.str.join("");
      if (proofSpan && text) {
        if (textChunk.vertical) proofSpan = null;
        else proofSpan.words.push(text);
      }`);
for (const op of ['beginMarkedContentProps','beginMarkedContent','endMarkedContent']) {
  const head = '          case OPS.'+op+':\n            flushTextContentItem();';
  edit(head,head+(op==='beginMarkedContentProps'?String.raw`
            proofSpan = null;
            if (args[0]?.name === "Span" && args[1] instanceof Dict) {
              const value = args[1].get("ActualText");
              if (typeof value === "string" && value.length <= 8192 &&
                  /^[\u0590-\u06ff][\u0590-\u06ff\u200c\u200dA-Za-z0-9(). -]+$/u.test(stringToPDFString(value))) {
                proofSpan = {value, items: textContent.items, start: textContent.items.length, words: []};
              }
            }`: op==='endMarkedContent'?'\n            finishProofSpan();':'\n            proofSpan = null;'));
}
// Do not deliver a partial span across a batch boundary. Cap buffering.
edit('    function enqueueChunk(batch = false) {', `    function enqueueChunk(batch = false) {
      if (batch && proofSpan && textContent.items.length < 256) return;`);
edit('        if (textContent.items.length >= sink.desiredSize) {',
     '        if ((!proofSpan || textContent.items.length >= 256) && textContent.items.length >= sink.desiredSize) {');
fs.writeFileSync(new URL('./rtl.worker.mjs',import.meta.url),code);
