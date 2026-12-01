"""Self-contained citation clipboard control; no network or parent-page access."""
import json


def copy_button_html(plain):
    payload=json.dumps(dict(plain=plain),ensure_ascii=True).replace('<','\\u003c')
    return '''<!doctype html><html lang="zh"><meta charset="utf-8">
<style>
html, body { height: 100%; }
body { display: flex; align-items: center; gap: 8px; margin: 0; padding: 0 4px;
  font: 14px/1.3 system-ui, "Microsoft YaHei", sans-serif; color: #1F2A30; }
button, textarea { font: inherit; border: 1px solid #D8DCD5; border-radius: 6px; background: #fff; }
button { padding: 5px 12px; color: #23466E; cursor: pointer; }
button:hover { background: #E8EBE6; }
:focus-visible { outline: 2px solid #23466E; outline-offset: 2px; }
textarea { flex: 1; min-width: 0; padding: 5px 12px; resize: none; color: #242638;
  background: #faf9f5; border: 1px solid #d5d0c5; border-radius: 1rem; }
textarea:focus-visible { outline-color: #30354f; }
</style>
<button id="copy" type="button">复制引用</button><span id="status" role="status"></span>
<textarea id="fallback" aria-label="手动复制引用文本" rows="1" hidden readonly></textarea>
<script>const payload='''+payload+''';
const button=document.getElementById('copy');
button.addEventListener('click',async()=>{
 const status=document.getElementById('status');
 try {
  await navigator.clipboard.writeText(payload.plain);
  status.textContent='已复制';
 } catch(e) {
  const field=document.getElementById('fallback');
  button.hidden=true;
  field.value=payload.plain;
  field.hidden=false;
  field.focus();
  field.select();
  status.textContent=matchMedia('(pointer: coarse)').matches ? '长按复制'
    : (/Mac/.test(navigator.platform) ? '按 ⌘C 复制' : '按 Ctrl+C 复制');
  try {
    if (document.execCommand('copy')) {
      field.hidden=true;
      button.hidden=false;
      button.focus();
      status.textContent='已复制';
    }
  } catch { /* Keep the citation selected for manual copying. */ }
 }
});</script></html>'''
