"""Generate a local paste checker. No network or clipboard permissions required."""
import json
import sys
from pathlib import Path

HTML = """<!doctype html><html lang=en><meta charset=utf-8>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<meta name=viewport content="width=device-width, initial-scale=1">
<title>Acrobat Reader verification</title>
<style>
body{max-width:760px;margin:4vh auto;padding:18px;color:#143047;font:17px/1.55 system-ui}
h1{font-size:30px}label,select{display:block}textarea,select,button,input{box-sizing:border-box;
padding:10px;font:inherit;border:1px solid #678;border-radius:6px}
textarea{width:100%;font:22px/1.6 sans-serif}pre{font:22px/1.6 sans-serif;white-space:pre-wrap}
strong{color:#096358}output{display:block;background:#eff5f5;padding:16px;margin:12px 0}
</style>
<h1>Acrobat Reader verification</h1>
<p>Open the selected PDF in Adobe Acrobat Reader desktop. Record your operating system and Reader version. Run each page separately. This offline tool checks only the text you paste. Nothing leaves your computer.</p>
<label>Test PDF<select id=caseList></select></label>
<p id=fonts></p>
<ol><li>At 200% zoom check joining, missing marks and stacked shapes against the source below.</li>
<li>Use Find with a whole line and then individual words. Confirm that the intended word is highlighted. In the Arabic phrases test try يا and repeated نور. In Persian try می‌روم with its joiner.</li>
<li>Copy all lines on one page in reading order. Paste below. The check accepts CRLF or LF and one final newline. It preserves spaces, direction controls and mark order.</li></ol>
<textarea id=paste rows=5 dir=rtl placeholder="Paste one page here" spellcheck=false></textarea>
<output id=result aria-live=polite>Awaiting text. No reader result recorded.</output>
<details open><summary>Expected source</summary><pre dir=rtl id=source></pre></details>
<script>
const tests=TEST_DATA;
const get=id=>document.getElementById(id);
for(const id of Object.keys(tests))get('caseList').add(new Option(id+'/words.pdf',id));
function selectTest(){
 const [fonts,text]=tests[get('caseList').value];
 get('fonts').textContent='Page 1 uses '+fonts[0]+(fonts[1]?'. Page 2 uses '+fonts[1]:'')+'.';
 get('source').textContent=text;get('paste').value='';check()
}
const describe=c=>c===undefined?'end of text':'U+'+c.codePointAt(0).toString(16).toUpperCase().padStart(4,'0');
function check(){
 const t=get('paste').value.replace(/\\r\\n/g,'\\n').replace(/\\n$/,'');
 const a=Array.from(get('source').textContent),b=Array.from(t);
 let i=0;while(i<a.length&&a[i]===b[i])i++;
 get('result').textContent=!t?'Awaiting text.':i===a.length&&i===b.length?'Exact match for '+i+' Unicode code points. Check rendering and Find separately.':
 'First difference at code point '+(i+1)+' on line '+(1+a.slice(0,i).filter(c=>c==='\\n').length)+'. Expected '+describe(a[i])+', received '+describe(b[i])+'.'
}
get('caseList').onchange=selectTest;get('paste').oninput=check;selectTest()
</script></html>"""

if __name__=='__main__':
    root=Path(sys.argv[1])
    arabic=['Noto Sans Arabic','Noto Naskh Arabic']
    families={'phrases':arabic,'short':arabic,'Urdu':['Noto Nastaliq Urdu',arabic[1]],
              'Persian':arabic,'Hebrew':['Noto Sans Hebrew','Noto Serif Hebrew']}
    if (root/'Mixed'/'source.txt').exists():
        families['Mixed'] = ['DejaVu Sans']
    data={k:[v,(root/k/'source.txt').read_text(encoding='utf8').removesuffix('\n')]
          for k,v in families.items()}
    (root/'Acrobat-check.html').write_text(
        HTML.replace('TEST_DATA',json.dumps(data).replace('<','\\u003c')), encoding='utf8')
