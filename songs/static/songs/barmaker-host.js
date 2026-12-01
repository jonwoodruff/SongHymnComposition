// Send BarMaker edits through the same revision checks and autosave as other sections.
document.querySelectorAll('.bar-maker-panel').forEach(panel => {
  const maker = panel.querySelector('bar-maker');
  const form = panel.closest('.part-editor');
  const field = form.elements.content;
  const status = panel.querySelector('.snippet-status');
  const apply = panel.querySelector('.apply-melody');
  const edit = panel.querySelector('.edit-melody');
  let originalTune = null;
  let passage = '';

  function setMode(tune) {
    originalTune = tune;
    const editingWholeTune = tune !== null;
    apply.textContent = editingWholeTune ? 'Apply tune edits' : 'Add bars to tune';
    edit.textContent = editingWholeTune ? 'Back to adding bars' : 'Edit whole tune';
  }

  function ready() {
    if (!maker.getABC) status.textContent = 'BarMaker is unavailable. Reload the page to try again.';
    else if (maker.state !== 'idle') status.textContent = 'Stop recording or playback first.';
    else return true;
    return false;
  }

  if (maker.setABC) maker.setABC('');
  edit.onclick = () => {
    if (!ready()) return;
    if (originalTune !== null) {
      maker.setABC(passage);
      setMode(null);
      status.textContent = '';
      return;
    }
    if (!field.value.trim()) {
      status.textContent = 'Add your first bars before editing the whole tune.';
      return;
    }
    passage = maker.getABC();
    setMode(field.value);
    maker.setABC(originalTune);
    status.textContent = 'Edit the existing notation in the ABC box, then apply your changes.';
  };

  apply.onclick = () => {
    if (!ready()) return;
    if (field.readOnly || !form.querySelector('.conflict-panel').hidden) {
      status.textContent = 'The tune cannot be edited right now. Your notation is still in BarMaker.';
      return;
    }
    const abc = maker.getABC().trim();
    if (!maker.getNotes().trim()) {
      status.textContent = 'Add some notation in BarMaker first.';
      return;
    }
    if (originalTune !== null && field.value !== originalTune) {
      status.textContent = 'The tune changed while you were editing. Copy your edits before loading it again.';
      return;
    }
    const current = field.value.trim();
    const editingWholeTune = originalTune !== null;
    const append = !editingWholeTune && window.BarMaker.abcBody(current);
    field.value = append ? `${current}\n${maker.getInsertableABC()}\n` : abc;
    field.dispatchEvent(new Event('input', {bubbles: true}));
    if (editingWholeTune) {
      maker.setABC(passage);
      setMode(null);
    } else {
      maker.setABC('');
    }
    status.textContent = editingWholeTune ? 'Tune edits applied.' : 'Bars added to the tune.';
  };

  form.closest('.section-editor').addEventListener('toggle', event => {
    if (event.target === event.currentTarget && !event.target.open) maker.cancel?.();
  });
  window.addEventListener('playback:recording', () => {
    if (maker.state === 'playing') maker.stop();
  });
});
window.addEventListener('beforeunload', event => {
  if ([...document.querySelectorAll('bar-maker')].some(maker => maker.state && maker.state !== 'idle')) {
    event.preventDefault();
    event.returnValue = '';
  }
});
