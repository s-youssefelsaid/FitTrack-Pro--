(function () {
  const body = document.getElementById('exRows');
  const tpl = document.getElementById('exTemplate');
  const empty = document.getElementById('exEmpty');
  if (!body || !tpl) return;

  function renumber() {
    const rows = body.querySelectorAll('.ex-row');
    rows.forEach((r, i) => { r.querySelector('.ex-n').textContent = i + 1; });
    if (empty) empty.hidden = rows.length > 0;
  }
  function volume(row) {
    const v = (n) => parseFloat(row.querySelector(`[name="${n}"]`).value);
    const s = v('ex_sets'), r = v('ex_reps'), w = v('ex_resistance');
    row.querySelector('.ex-vol').textContent =
      (s > 0 && r > 0 && w >= 0) ? (Math.round(s * r * w * 100) / 100) + ' kg' : '—';
  }
  document.getElementById('addEx').addEventListener('click', () => {
    if (body.querySelectorAll('.ex-row').length >= 30) return;
    body.appendChild(tpl.content.cloneNode(true));
    renumber();
    body.lastElementChild.querySelector('[name="ex_name"]').focus();
  });
  body.addEventListener('click', (e) => {
    if (e.target.classList.contains('ex-remove')) { e.target.closest('tr').remove(); renumber(); }
  });
  body.addEventListener('input', (e) => { const row = e.target.closest('.ex-row'); if (row) volume(row); });
  body.querySelectorAll('.ex-row').forEach(volume);
  renumber();
})();
