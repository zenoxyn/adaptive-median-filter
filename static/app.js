/* ==================== UTIL ==================== */
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/* ==================== TAB NAVIGASI ==================== */
function initTabs() {
  $$('.tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = btn.dataset.tab;
      $$('.tab-btn').forEach((b) => b.classList.toggle('active', b === btn));
      $$('.tab-panel').forEach((p) => p.classList.toggle('active', p.id === `tab-${target}`));

      if (target === 'results') {
        loadResults().catch((e) => setStatus(e.message));
      }
    });
  });
}

/* ==================== DATASET ==================== */
let selectedDataset = 'lenna';
let uploadedFile = null;

async function loadDatasets() {
  const grid = $('#dataset-grid');
  try {
    const res = await fetch('/api/datasets');
    const data = await res.json();
    grid.innerHTML = '';
    data.datasets.forEach((d) => {
      const card = document.createElement('button');
      card.type = 'button';
      card.className = 'dataset-card' + (d.id === selectedDataset ? ' selected' : '');
      card.dataset.id = d.id;
      card.innerHTML = `
        <img src="${d.preview}" alt="${escapeHtml(d.name)}">
        <span>${escapeHtml(d.name)} <small class="muted">${d.width}×${d.height}</small></span>
      `;
      card.addEventListener('click', () => selectDataset(d.id));
      grid.appendChild(card);
    });
  } catch (e) {
    grid.innerHTML = '<div class="muted">Gagal memuat dataset.</div>';
  }
}

function selectDataset(id) {
  selectedDataset = id;
  uploadedFile = null;
  $$('.dataset-card').forEach((c) => c.classList.toggle('selected', c.dataset.id === id));
  $('#upload-input').value = '';
  $('#upload-info').classList.remove('hidden');
  $('#clear-upload-btn').classList.add('hidden');
  setStatus(`Dataset "${id}" dipilih.`);
}

function initUpload() {
  const input = $('#upload-input');
  input.addEventListener('change', () => {
    uploadedFile = input.files[0] || null;
    $$('.dataset-card').forEach((c) => c.classList.remove('selected'));
    const info = $('#upload-info');
    const clearBtn = $('#clear-upload-btn');
    if (uploadedFile) {
      info.textContent = `File "${uploadedFile.name}" siap digunakan. Gambar > 512px otomatis di-resize.`;
      clearBtn.classList.remove('hidden');
      setStatus(`File "${uploadedFile.name}" siap diproses.`);
    } else {
      info.textContent = 'Format PNG/JPG/BMP. Gambar > 512px otomatis disesuaikan ukurannya agar AMF tetap responsif.';
      clearBtn.classList.add('hidden');
    }
  });
  $('#clear-upload-btn').addEventListener('click', () => selectDataset(selectedDataset));
}

/* ==================== JALANKAN FILTER ==================== */
let lastResult = null;

async function runFilters() {
  const runBtn = $('#run-btn');
  const spinner = $('#run-spinner');
  const btnText = runBtn.querySelector('.btn-text');

  runBtn.disabled = true;
  spinner.classList.remove('hidden');
  btnText.textContent = 'Memproses...';
  setStatus('Menjalankan SMF & AMF. AMF membutuhkan beberapa detik untuk citra besar...');

  const form = new FormData();
  form.append('dataset', selectedDataset);
  form.append('noise', $('#noise-slider').value);
  form.append('smf_kernel', $('#smf-kernel').value);
  form.append('amf_smax', $('#amf-smax').value);
  form.append('seed', $('#seed-input').value || '42');

  if (uploadedFile) {
    form.append('image', uploadedFile);
  }

  try {
    const res = await fetch('/api/denoise', { method: 'POST', body: form });
    const data = await res.json();

    if (!res.ok || data.error) {
      throw new Error(data.error || `Error ${res.status}`);
    }

    lastResult = data;
    renderResults(data);
    setStatus(
      `Selesai. ${data.image_name} • Noise ${data.params.noise_pct}% • ` +
      `AMF butuh ${data.metrics.amf.time_ms.toLocaleString('id')} ms vs ` +
      `SMF ${data.metrics.smf.time_ms.toLocaleString('id')} ms`
    );
  } catch (e) {
    setStatus(e.message);
  } finally {
    runBtn.disabled = false;
    spinner.classList.add('hidden');
    btnText.textContent = 'Jalankan Filter';
  }
}

function clearPlaceholders() {
  $$('.img-box.empty').forEach((b) => b.classList.remove('empty'));
  const overlay = $('#empty-overlay');
  if (overlay) overlay.classList.add('hidden');
}

function renderResults(data) {
  const m = data.metrics;

  clearPlaceholders();

  // Gambar
  $('#img-original').src = data.images.original;
  $('#img-noisy').src = data.images.noisy;
  $('#img-smf').src = data.images.smf;
  $('#img-amf').src = data.images.amf;

  // Tag
  $('#tag-noisy').textContent = `Noise ${data.params.noise_pct}%`;
  $('#tag-smf').textContent = `PSNR ${m.smf.psnr.toFixed(2)} dB`;
  $('#tag-amf').textContent = `PSNR ${m.amf.psnr.toFixed(2)} dB`;

  $('#title-smf').textContent = `3. ${m.smf.label}`;
  $('#title-amf').textContent = `4. ${m.amf.label}`;

  const resizeNote = data.resized ? ' (ukuran disesuaikan)' : '';
  $('#result-meta').textContent =
    `${data.image_name} • ${data.width}×${data.height}${resizeNote} • ` +
    `Noise ${data.params.noise_pct}% • SMF kernel ${data.params.smf_kernel}x${data.params.smf_kernel}`;

  // Tabel metrik live
  const tbody = $('#live-metrics-body');
  tbody.innerHTML = `
    <tr><td>Noisy (input)</td><td>${m.noisy.mse}</td><td>${m.noisy.psnr}</td><td class="muted">-</td></tr>
    <tr><td>${escapeHtml(m.smf.label)}</td><td>${m.smf.mse}</td><td>${m.smf.psnr}</td><td>${m.smf.time_ms}</td></tr>
    <tr><td>${escapeHtml(m.amf.label)}</td><td>${m.amf.mse}</td><td>${m.amf.psnr}</td><td>${m.amf.time_ms}</td></tr>
  `;

  // Winner badge
  const badge = $('#winner-badge');
  const winner = m.amf.psnr >= m.smf.psnr ? m.amf.label : m.smf.label;
  const winnerTime = m.amf.time_ms <= m.smf.time_ms ? m.amf.label : m.smf.label;
  badge.textContent = `PSNR terbaik: ${winner} • Tercepat: ${winnerTime}`;
  badge.classList.remove('hidden');

  renderBars(m);
}

function renderBars(m) {
  const container = $('#live-bars');
  container.innerHTML = '';
  const cards = [
    { title: 'PSNR (dB) — makin tinggi makin baik', key: 'psnr', better: 'high' },
    { title: 'MSE — makin kecil makin baik', key: 'mse', better: 'low' },
    { title: 'Waktu Komputasi (ms) — makin kecil makin cepat', key: 'time_ms', better: 'low' },
  ];

  cards.forEach((cfg) => {
    const rows = [
      { label: 'Noisy', cls: 'noisy', value: m.noisy[cfg.key] },
      { label: m.smf.label, cls: 'smf', value: m.smf[cfg.key] },
      { label: m.amf.label, cls: 'amf', value: m.amf[cfg.key] },
    ].filter((r) => r.value != null);

    const max = Math.max(...rows.map((r) => r.value), 1);
    const card = document.createElement('div');
    card.className = 'bar-card';
    card.innerHTML = `<h3>${cfg.title}</h3>` + rows
      .map(
        (r) => {
          const pct = (r.value / max) * 100;
          return `<div class="bar-row">
            <span>${escapeHtml(r.label)}</span>
            <div class="bar-track"><div class="bar-fill ${r.cls}" style="width:${pct}%"></div></div>
            <span>${Number(r.value).toLocaleString('id', { maximumFractionDigits: 2 })}</span>
          </div>`;
        }
      )
      .join('');
    container.appendChild(card);
  });
}

/* ==================== HASIL / ANALISIS ==================== */
async function loadResults() {
  const res = await fetch('/api/results');
  const data = await res.json();

  if (!data.available) {
    $('#csv-table-body').innerHTML =
      '<tr><td colspan="6" class="muted">Jalankan <code>python main.py</code> dulu untuk membuat output/results.csv.</td></tr>';
    return;
  }

  renderSummaryCards(data);
  renderCsvTable(data.rows);
  renderInsights(data);
  renderGallery('#analisis-gallery', data.analisis_charts, 'analisis');
  renderGallery('#grafik-gallery', data.grafik_files, 'grafik');
}

function renderSummaryCards(data) {
  const wrap = $('#summary-cards');
  wrap.innerHTML = '';
  const cards = [
    { label: 'Rata-rata PSNR SMF', value: data.summary.find((s) => s.Method === 'SMF 3x3')?.PSNR, sub: 'dB (lebih tinggi makin baik)', best: 'psnr', key: 'PSNR' },
    { label: 'Rata-rata PSNR AMF', value: data.summary.find((s) => s.Method === 'AMF')?.PSNR, sub: 'dB (lebih tinggi makin baik)', best: 'psnr', key: 'PSNR' },
  ];
  const smf = data.summary.find((s) => s.Method === 'SMF 3x3');
  const amf = data.summary.find((s) => s.Method === 'AMF');
  const bestMethod = amf && smf ? (amf.PSNR >= smf.PSNR ? 'AMF' : 'SMF 3x3') : 'AMF';

  const items = [
    { label: `PSNR Terbaik Rata-rata`, value: bestMethod === 'AMF' ? amf?.PSNR : smf?.PSNR, sub: `${bestMethod}`, best: true },
    { label: 'MSE Terendah (SMF)', value: smf?.MSE, sub: 'SMF 3x3', best: smf && amf && smf.MSE <= amf.MSE },
    { label: 'MSE Terendah (AMF)', value: amf?.MSE, sub: 'AMF', best: amf && smf && amf.MSE <= smf.MSE },
    { label: 'Tercepat (SMF)', value: smf?.['Time (ms)'], sub: 'SMF 3x3 (ms)', best: smf && amf && smf['Time (ms)'] <= amf['Time (ms)'] },
    { label: 'Tercepat (AMF)', value: amf?.['Time (ms)'], sub: 'AMF (ms)', best: amf && smf && amf['Time (ms)'] <= smf['Time (ms)'] },
  ];

  items.forEach((c) => {
    const el = document.createElement('div');
    el.className = 'summary-card' + (c.best ? ' best' : '');
    el.innerHTML = `
      <div class="label">${escapeHtml(c.label)}</div>
      <div class="value">${c.value != null ? Number(c.value).toLocaleString('id', { maximumFractionDigits: 2 }) : '-'}</div>
      <div class="sub">${escapeHtml(c.sub)}</div>
    `;
    wrap.appendChild(el);
  });
}

function renderCsvTable(rows) {
  const tbody = $('#csv-table-body');
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="muted">Tidak ada data.</td></tr>';
    return;
  }
  tbody.innerHTML = rows
    .map(
      (r) => `<tr>
        <td>${escapeHtml(r['Image'])}</td>
        <td>${r['Noise Level (%)']}%</td>
        <td>${escapeHtml(r['Method'])}</td>
        <td>${Number(r['MSE']).toLocaleString('id', { maximumFractionDigits: 2 })}</td>
        <td>${Number(r['PSNR']).toLocaleString('id', { maximumFractionDigits: 2 })}</td>
        <td>${Number(r['Time (ms)']).toLocaleString('id', { maximumFractionDigits: 2 })}</td>
      </tr>`
    )
    .join('');
}

function renderInsights(data) {
  const box = $('#insights-box');
  if (!data.summary || data.summary.length < 2) {
    box.innerHTML = '<p class="muted">Belum cukup data untuk insight.</p>';
    return;
  }
  const smf = data.summary.find((s) => s.Method === 'SMF 3x3');
  const amf = data.summary.find((s) => s.Method === 'AMF');
  const insights = [];

  if (amf && smf) {
    insights.push(`Metode dengan PSNR rata-rata tertinggi: <strong>${amf.PSNR >= smf.PSNR ? 'AMF' : 'SMF 3x3'}</strong>`);
    insights.push(`MSE rata-rata terendah: <strong>${amf.MSE <= smf.MSE ? 'AMF' : 'SMF 3x3'}</strong>`);
    insights.push(`Waktu komputasi rata-rata tercepat: <strong>${amf['Time (ms)'] <= smf['Time (ms)'] ? 'AMF' : 'SMF 3x3'}</strong> (SMF jauh lebih ringan secara komputasi)`);

    const high = data.rows.filter((r) => r['Noise Level (%)'] >= 40);
    if (high.length) {
      const highSmf = avg(high.filter((r) => r['Method'] === 'SMF 3x3'), 'PSNR');
      const highAmf = avg(high.filter((r) => r['Method'] === 'AMF'), 'PSNR');
      if (highSmf != null && highAmf != null) {
        insights.push(`Pada noise tinggi (≥40%), AMF tetap mempertahankan kualitas lebih baik: PSNR rata-rata ${highAmf.toFixed(2)} dB vs SMF ${highSmf.toFixed(2)} dB.`);
      }
    }
  }

  box.innerHTML =
    '<h3>Insight Otomatis</h3><ul>' +
    insights.map((i) => `<li>${i}</li>`).join('') +
    '</ul>';
}

function avg(rows, key) {
  if (!rows.length) return null;
  return rows.reduce((s, r) => s + Number(r[key]), 0) / rows.length;
}

function renderGallery(selector, files, prefix) {
  const wrap = $(selector);
  wrap.innerHTML = '';
  if (!files.length) {
    wrap.innerHTML = '<p class="muted">Jalankan <code>python analysis.py</code> untuk membuat grafik analisis.</p>';
    return;
  }
  files.forEach((f) => {
    const item = document.createElement('figure');
    item.className = 'gallery-item';
    item.innerHTML = `
      <img src="/output-files/${encodeURIComponent(prefix + '/' + f)}" alt="${escapeHtml(f)}" loading="lazy">
      <figcaption>${escapeHtml(f.replace(/\.png$/i, '').replace(/_/g, ' '))}</figcaption>
    `;
    wrap.appendChild(item);
  });
}

/* ==================== MODAL ZOOM ==================== */
function initModal() {
  $$('.img-box').forEach((box) => {
    box.addEventListener('click', () => {
      const img = box.querySelector('img');
      const figure = box.closest('.img-card');
      const title = figure.querySelector('strong').textContent;
      $('#modal-img').src = img.src;
      $('#modal-caption').textContent = title;
      $('#img-modal').classList.remove('hidden');
    });
  });

  const closeModal = () => $('#img-modal').classList.add('hidden');
  $('#modal-close').addEventListener('click', closeModal);
  $('.modal-backdrop').addEventListener('click', closeModal);
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeModal();
  });
}

/* ==================== UI MISC ==================== */
function setStatus(msg) {
  const el = $('#status-msg');
  if (el) {
    el.textContent = msg;
    el.style.color = msg.startsWith('Selesai') ? 'var(--ok)' : 'var(--text-dim)';
  }
}

/* ==================== INIT ==================== */
document.addEventListener('DOMContentLoaded', () => {
  initTabs();
  loadDatasets();
  initUpload();
  initModal();

  $('#noise-slider').addEventListener('input', (e) => {
    $('#noise-value').textContent = e.target.value + '%';
  });

  $('#run-btn').addEventListener('click', runFilters);

  // Muat data hasil eksperimental sekaligus saat halaman dibuka.
  loadResults().catch((e) => setStatus(e.message));
});
