/* StockMaster DMS — interacción cliente (fetch PUT/DELETE, IA en tiempo real) */
(() => {
  const CSRF = document.querySelector('meta[name="csrf-token"]')?.content;
  const fmt = (n) => 'US$ ' + Math.round(n).toLocaleString('es-AR');

  async function api(url, method = 'GET', body) {
    const res = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': CSRF, 'Accept': 'application/json' },
      body: body ? JSON.stringify(body) : undefined,
      credentials: 'same-origin',
    });
    let data = {};
    try { data = await res.json(); } catch (_) {}
    return { ok: res.ok, status: res.status, data };
  }

  function toast(msg, type = 'info') {
    const box = document.getElementById('toasts');
    const el = document.createElement('div');
    el.className = `toast glass ${type}`;
    el.innerHTML = '<span class="dot"></span>';
    el.append(document.createTextNode(msg));
    box.append(el);
    dismiss(el);
  }
  function dismiss(el) {
    setTimeout(() => { el.classList.add('out'); setTimeout(() => el.remove(), 400); }, 3800);
  }
  document.querySelectorAll('#toasts .toast').forEach(dismiss);

  const debounce = (fn, ms = 220) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };
  const formJSON = (form) => Object.fromEntries(new FormData(form).entries());

  /* ---------- CRUD: editar (PUT) y eliminar (DELETE) ---------- */
  function crud(baseUrl) {
    const base = baseUrl.replace(/\/$/, '');
    const dlgEdit = document.getElementById('dlg-edit');
    const formEdit = document.getElementById('form-edit');
    const errBox = formEdit.querySelector('[data-errors]');
    const dlgDel = document.getElementById('dlg-delete');
    let currentId = null;

    document.querySelectorAll('[data-edit]').forEach((btn) => btn.addEventListener('click', async () => {
      currentId = btn.dataset.edit;
      const { ok, data } = await api(`${base}/${currentId}`);
      if (!ok) return toast('No se pudo cargar el vehículo.', 'error');
      for (const [k, v] of Object.entries(data)) {
        const input = formEdit.elements.namedItem(k);
        if (input) input.value = v ?? '';
      }
      errBox.classList.remove('show');
      dlgEdit.showModal();
    }));

    formEdit.addEventListener('submit', async (e) => {
      if (e.submitter && e.submitter.value === 'cancel') return; // cierra el dialog
      e.preventDefault();
      if (!formEdit.reportValidity()) return;
      const save = formEdit.querySelector('[data-save]');
      save.disabled = true;
      const { ok, data } = await api(`${base}/${currentId}`, 'PUT', formJSON(formEdit));
      save.disabled = false;
      if (ok) {
        dlgEdit.close();
        sessionStorage.setItem('sm-toast', data.mensaje);
        location.reload();
      } else {
        errBox.innerHTML = '<ul>' + (data.errores || ['Error al guardar.']).map((m) => `<li>${m.replace(/</g, '&lt;')}</li>`).join('') + '</ul>';
        errBox.classList.add('show');
      }
    });

    document.querySelectorAll('[data-delete]').forEach((btn) => btn.addEventListener('click', () => {
      currentId = btn.dataset.delete;
      dlgDel.querySelector('[data-del-label]').textContent = btn.dataset.label;
      dlgDel.showModal();
    }));

    dlgDel.addEventListener('close', async () => {
      if (dlgDel.returnValue !== 'ok') return;
      const { ok, data } = await api(`${base}/${currentId}`, 'DELETE');
      if (!ok) return toast('No se pudo eliminar.', 'error');
      const row = document.querySelector(`tr[data-id="${currentId}"]`);
      if (!row) return toast(data.mensaje, 'success');
      row.animate([{ opacity: 1 }, { opacity: 0, transform: 'translateX(20px)' }], { duration: 350, easing: 'ease-out' })
        .finished.then(() => {
          row.remove();
          const quedan = document.querySelectorAll('tr[data-id]').length;
          // Sin filas, el estado vacío lo arma el servidor: recargamos con el aviso pendiente.
          if (!quedan) { sessionStorage.setItem('sm-toast', data.mensaje); return location.reload(); }
          const contador = document.querySelector('[data-count]');
          if (contador) {
            const unidad = quedan === 1 ? 'unidad' : 'unidades';
            const sufijo = contador.dataset.count === 'filtrado'
              ? (quedan === 1 ? ' encontrada' : ' encontradas') : '';
            contador.textContent = `${quedan} ${unidad}${sufijo}`;
          }
          toast(data.mensaje, 'success');
        });
    });

    const pending = sessionStorage.getItem('sm-toast');
    if (pending) { sessionStorage.removeItem('sm-toast'); toast(pending, 'success'); }
  }

  /* ---------- IA: sugerencia en el formulario de alta ---------- */
  function aiInline(form, box, url) {
    const out = box.querySelector('[data-ai-out]');
    const marginEl = box.querySelector('[data-ai-margin]');
    const run = debounce(async () => {
      const d = formJSON(form);
      if (!d.marca || !d.anio || d.kilometraje === '') { box.hidden = true; return; }
      const { ok, data } = await api(url, 'POST', d);
      if (!ok) { box.hidden = true; return; }
      box.hidden = false;
      out.textContent = `${fmt(data.precio_estimado_usd)}  (rango ${fmt(data.rango_usd[0])} – ${fmt(data.rango_usd[1])})`;
      if (data.margen_pct !== undefined) {
        marginEl.textContent = `${data.margen_pct >= 0 ? '+' : ''}${data.margen_pct}% margen`;
        marginEl.className = data.margen_pct >= 0 ? 'delta-up' : 'delta-down';
      } else marginEl.textContent = '';
    });
    form.querySelectorAll('[data-ai]').forEach((i) => i.addEventListener('input', run));
    run();
  }

  /* ---------- IA: tasador en tiempo real ---------- */
  function tasador(url) {
    const form = document.getElementById('form-tasador');
    const card = document.getElementById('resultado');
    const $ = (s) => card.querySelector(s);
    const show = (name, txt) => form.querySelector(`[data-show="${name}"]`).textContent = txt;

    const run = debounce(async () => {
      const d = formJSON(form);
      show('anio', d.anio);
      show('kilometraje', Number(d.kilometraje).toLocaleString('es-AR') + ' km');
      card.classList.add('loading');
      const { ok, data } = await api(url, 'POST', d);
      card.classList.remove('loading');
      if (!ok) { $('[data-price]').textContent = '—'; $('[data-range]').textContent = data.error || 'Error'; return; }
      $('[data-price]').textContent = fmt(data.precio_estimado_usd);
      $('[data-range]').textContent = `Rango probable ${fmt(data.rango_usd[0])} – ${fmt(data.rango_usd[1])}`;
      const mb = $('[data-margin-box]');
      if (data.margen_usd !== undefined) {
        mb.hidden = false;
        const m = $('[data-margin]');
        m.textContent = `${data.margen_usd >= 0 ? '+' : ''}${fmt(data.margen_usd).replace('US$ -', '-US$ ')} (${data.margen_pct}%)`;
        m.className = data.margen_usd >= 0 ? 'delta-up' : 'delta-down';
      } else mb.hidden = true;
    }, 120);

    form.addEventListener('input', run);
    run();
  }

  window.SM = { crud, aiInline, tasador, toast };
})();
