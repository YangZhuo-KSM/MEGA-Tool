export default function ({parentElement, setTriggerValue}) {
  const form = parentElement.querySelector('form');
  const excerpt = form.querySelector('q');
  const question = form.querySelector('input');
  const submit = form.querySelector('[type=submit]');
  const listeners = new AbortController();
  const options = {signal: listeners.signal};
  let selected = null;
  let dragging = false;
  let timer;

  function hide() {
    clearTimeout(timer);
    if (form.matches(':popover-open')) form.hidePopover();
    selected = null;
  }
  function sourceFor(node) {
    const element = node?.nodeType === Node.TEXT_NODE ? node.parentElement : node;
    return element?.closest?.('[data-qa-units]');
  }
  function showSelection() {
    if (dragging || form.contains(document.activeElement)) return;
    const selection = window.getSelection();
    const source = sourceFor(selection?.anchorNode);
    if (!source || source !== sourceFor(selection.focusNode) || !selection.rangeCount) {
      hide();
      return;
    }
    const text = selection.toString().trim();
    if (!text) { hide(); return; }
    const rect = selection.getRangeAt(0).getBoundingClientRect();
    const units = source.dataset.qaUnits;
    if (selected?.text !== text || selected.units !== units) question.value = '';
    selected = {units, text};
    const tooLong = Array.from(text).length > 500;
    excerpt.textContent = tooLong ? '选文超过 500 字，请缩小选区。' : text;
    submit.disabled = tooLong;
    form.showPopover();
    const gap = 8;
    const width = document.documentElement.clientWidth;
    const height = window.innerHeight;
    const left = Math.max(gap, Math.min(rect.left, width - form.offsetWidth - gap));
    const top = rect.bottom + form.offsetHeight + gap < height ? rect.bottom + gap
      : Math.max(gap, rect.top - form.offsetHeight - gap);
    form.style.left = left + 'px';
    form.style.top = top + 'px';
  }
  function schedule() {
    clearTimeout(timer);
    timer = setTimeout(showSelection, 160);
  }
  document.addEventListener('pointerdown', event => {
    if (!form.contains(event.target)) { dragging = true; hide(); }
  }, options);
  document.addEventListener('pointerup', event => {
    dragging = false;
    if (!form.contains(event.target)) schedule();
  }, options);
  document.addEventListener('pointercancel', () => { dragging = false; schedule(); }, options);
  document.addEventListener('selectionchange', () => {
    if (!dragging && !form.matches(':popover-open')) schedule();
  }, options);
  document.addEventListener('keyup', event => {
    if (event.key === 'Shift') schedule();
  }, options);
  window.addEventListener('resize', () => {
    if (!form.contains(document.activeElement)) hide();
  }, options);
  form.querySelector('[type=button]').addEventListener('click', hide, options);
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (!selected || submit.disabled) return;
    setTriggerValue('request', {selection: selected, question: question.value.trim() || '这段原文是什么意思？'});
    hide();
  }, options);
  return () => {listeners.abort(); hide();};
}
