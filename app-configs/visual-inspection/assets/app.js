// SPDX-FileCopyrightText: Copyright (C) Arduino s.r.l. and/or its affiliated companies
//
// SPDX-License-Identifier: MPL-2.0
//
// Visual inspection, adapted from the Arduino "Concrete Crack Detector" example.

const MAX_UPLOAD_SIDE_PX = 1024; // photos are scaled down in the browser before they are sent to the board
const UPLOAD_JPEG_QUALITY = 0.9;
const ANSWER_TIMEOUT_MS = 60000;

// The words for what is inspected. The board sends those of the use case in use (python/main.py, WORDING);
// these stand in until it does.
const DEFAULT_WORDING = {
  title: 'Visual inspection',
  item: 'item',
  normal: 'normal items',
  lot: 'Lot',
  pass: 'PASS',
  fail: 'FAIL',
  failed: 'rejected',
  inspected: 'Inspected',
  rejected: 'Rejected',
  yield: 'Yield',
  notice: '',
  model_hint: '',
};

const el = id => document.getElementById(id);

let wording = { ...DEFAULT_WORDING };
let useCase = null; // id of the use case in use, as the board reports it
let useCaseList = ''; // the choices on offer, to redraw the selector only when they change
let source = 'sample'; // where the picture comes from: 'sample' | 'upload'
let samples = []; // file names of the use case's sample pictures, sent by the board
let samplesUrl = 'samples/';
let selectedSample = null;
let uploaded = null; // { name, base64, dataUrl }
let phase = 'select'; // 'select' | 'detecting' | 'result'
let lastResult = null; // { image, name, result } of the result on screen
let lotId = '';
let answerTimer = null;

const ui = new WebUI();
ui.on_connect(onConnected);
ui.on_disconnect(onDisconnected);
ui.on_message('state', applyState);
ui.on_message('detection_result', handleDetectionResult);
ui.on_message('detection_error', handleDetectionError);
ui.on_message('setting_error', handleSettingError);
ui.on_message('model_install', applyInstaller);

initializeElements();
applyWording();
render();

function onConnected() {
  el('error-container').style.display = 'none';
  ui.send_message('get_state');
}

function onDisconnected() {
  el('error-container').textContent = 'Connection to the board lost. Please check the connection.';
  el('error-container').style.display = 'block';
  if (phase === 'detecting') {
    stopWaiting();
    phase = 'select';
    clearStatus();
    render();
  }
}

function initializeElements() {
  const imageInput = el('imageInput');
  const imagePreview = el('imagePreview');

  el('sampleImageBtn').addEventListener('click', () => switchSource('sample'));
  el('uploadImageBtn').addEventListener('click', () => switchSource('upload'));

  el('sampleImagesGrid').addEventListener('click', e => {
    const item = e.target.closest('.sample-image-item');
    if (item && phase === 'select') {
      selectSample(samples[Number(item.dataset.index)]);
    }
  });

  imageInput.addEventListener('change', () => {
    const file = imageInput.files[0];
    imageInput.value = ''; // so that choosing the same file again still fires 'change'
    if (file) handleFile(file);
  });
  imagePreview.addEventListener('click', e => {
    if (e.target !== imageInput && !uploaded && source === 'upload') {
      imageInput.click();
    }
  });
  imagePreview.addEventListener('dragover', e => {
    if (source === 'upload' && phase === 'select') {
      e.preventDefault();
      imagePreview.classList.add('drag-over');
    }
  });
  imagePreview.addEventListener('dragleave', () => imagePreview.classList.remove('drag-over'));
  imagePreview.addEventListener('drop', e => {
    if (source === 'upload' && phase === 'select') {
      e.preventDefault();
      imagePreview.classList.remove('drag-over');
      if (e.dataTransfer.files.length > 0) handleFile(e.dataTransfer.files[0]);
    }
  });

  el('detectButton').addEventListener('click', runInspection);
  el('uploadNewButton').addEventListener('click', changeImage);
  el('downloadButton').addEventListener('click', downloadResult);

  el('useCaseSelect').addEventListener('change', applyUseCase);
  el('lotButton').addEventListener('click', applyLot);
  el('lotInput').addEventListener('keydown', e => {
    if (e.key === 'Enter') applyLot();
  });
  el('thresholdButton').addEventListener('click', applyThreshold);
  el('thresholdInput').addEventListener('keydown', e => {
    if (e.key === 'Enter') applyThreshold();
  });

  el('installButton').addEventListener('click', installModel);
  el('installKey').addEventListener('keydown', e => {
    if (e.key === 'Enter') installModel();
  });

  const popover = el('thresholdPopover');
  const info = el('thresholdInfo');
  info.addEventListener('mouseenter', () => popover.classList.add('active'));
  info.addEventListener('mouseleave', () => popover.classList.remove('active'));
  info.addEventListener('click', () => popover.classList.toggle('active'));
}

// ---- The words of the use case ----

function capitalize(text) {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

function applyWording() {
  const w = wording;
  document.title = w.title;
  el('pageTitle').textContent = w.title;
  el('notice').textContent = w.notice;

  el('imageTitle').textContent = `${capitalize(w.item)} image`;
  el('imageDescription').textContent = `Select a ${w.item} picture from the samples below or upload one`;
  el('resultDescription').textContent =
    `Red squares mark the regions that differ from the ${w.normal} the model was trained on. ` +
    'The darker the red, the higher the anomaly score.';
  el('dropText').textContent = `Drag & drop a ${w.item} picture here, or`;
  el('uploadedImage').alt = `Uploaded ${w.item} picture`;

  el('lotLabel').textContent = w.lot;
  el('lotButton').textContent = `New ${w.lot.toLowerCase()}`;
  el('inspectedLabel').textContent = w.inspected;
  el('rejectedLabel').textContent = w.rejected;
  el('yieldLabel').textContent = w.yield;

  el('thresholdPopover').textContent =
    'The model gives every region of the picture an anomaly score. The scores are not percentages: their range ' +
    `depends on the model. With a higher threshold a ${w.item} needs a higher score to be ${w.failed}; ` +
    `with a lower one, more of them are ${w.failed}.`;
}

function verdictLabel(result) {
  return result === 'fail' ? wording.fail : wording.pass;
}

// ---- What is on screen ----

function hasImage() {
  return source === 'sample' ? selectedSample !== null : uploaded !== null;
}

function show(element, visible, display) {
  element.style.display = visible ? display : 'none';
}

function render() {
  const result = phase === 'result';
  const ready = phase === 'select' && hasImage();

  show(el('imageSelectionHeader'), !result, 'block');
  show(el('resultHeader'), result, 'block');

  show(el('resultView'), result, 'flex');
  show(el('sampleImagesGrid'), !result && source === 'sample', 'grid');
  show(el('imagePreview'), !result && source === 'upload', 'flex');
  show(el('uploadPlaceholder'), !uploaded, 'flex');
  show(el('uploadedImage'), !!uploaded, 'block');

  // The source can be switched only while no image is chosen, as in the original example
  show(el('imageSourceSelection'), phase === 'select' && !hasImage(), 'flex');
  el('sampleImageBtn').classList.toggle('active', source === 'sample');
  el('uploadImageBtn').classList.toggle('active', source === 'upload');

  show(el('detectButton'), ready || result, 'inline-block');
  el('detectButton').textContent = result ? 'Run Again ▶' : 'Run Inspection ▶';
  show(el('uploadNewButton'), ready || result, 'flex');
  el('uploadNewLabel').textContent = result ? `Next ${wording.item}` : 'Change image';
  show(el('downloadButton'), result, 'inline-block');

  // The use case cannot change under an inspection that is running
  el('useCaseSelect').disabled = phase === 'detecting';
}

function switchSource(newSource) {
  source = newSource;
  clearStatus();
  render();
}

function captionOf(fileName) {
  return fileName.replace(/\.(jpe?g|png)$/i, '').replace(/[._-]+/g, ' ');
}

function renderSamples() {
  const grid = el('sampleImagesGrid');
  grid.replaceChildren();

  if (samples.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'vi-empty';
    const folder = document.createElement('code');
    folder.textContent = `assets/${samplesUrl.replace(/\/$/, '')}`;
    empty.append("No sample pictures for this use case yet. Add JPG or PNG files to the app's ", folder, ' folder, or upload a picture.');
    grid.append(empty);
    return;
  }

  samples.forEach((name, index) => {
    const item = document.createElement('div');
    item.className = 'sample-image-item';
    item.classList.toggle('selected', name === selectedSample);
    item.dataset.index = index;
    item.title = name;

    const img = document.createElement('img');
    img.src = `${samplesUrl}${encodeURIComponent(name)}`;
    img.alt = captionOf(name);
    img.loading = 'lazy';

    const caption = document.createElement('span');
    caption.className = 'vi-sample-caption';
    caption.textContent = captionOf(name);

    item.append(img, caption);
    grid.append(item);
  });
}

function selectSample(name) {
  selectedSample = name;
  document.querySelectorAll('.sample-image-item').forEach(item => {
    item.classList.toggle('selected', samples[Number(item.dataset.index)] === name);
  });
  hideVerdict();
  clearStatus();
  render();
}

function changeImage() {
  selectedSample = null;
  uploaded = null;
  lastResult = null;
  phase = 'select';
  el('uploadedImage').removeAttribute('src');
  el('resultImage').removeAttribute('src');
  document.querySelectorAll('.sample-image-item').forEach(item => item.classList.remove('selected'));
  hideVerdict();
  clearStatus();
  render();
}

// ---- Uploads ----

// Phone photos are several megabytes: redraw them at a size the board handles quickly. The browser applies the
// photo's EXIF rotation when it draws it, and a transparent PNG gets a white background.
function prepareUpload(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      const scale = Math.min(1, MAX_UPLOAD_SIDE_PX / Math.max(img.naturalWidth, img.naturalHeight));
      const canvas = document.createElement('canvas');
      canvas.width = Math.max(1, Math.round(img.naturalWidth * scale));
      canvas.height = Math.max(1, Math.round(img.naturalHeight * scale));
      const context = canvas.getContext('2d');
      context.fillStyle = '#ffffff';
      context.fillRect(0, 0, canvas.width, canvas.height);
      context.drawImage(img, 0, 0, canvas.width, canvas.height);
      URL.revokeObjectURL(url);
      const dataUrl = canvas.toDataURL('image/jpeg', UPLOAD_JPEG_QUALITY);
      resolve({ name: file.name || 'upload', dataUrl, base64: dataUrl.split(',')[1] });
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error('The browser cannot read this file as an image. Use a JPG or PNG picture.'));
    };
    img.src = url;
  });
}

async function handleFile(file) {
  if (!file.type.startsWith('image/')) {
    showStatus('Please choose an image file (JPG or PNG).', 'error');
    return;
  }
  try {
    uploaded = await prepareUpload(file);
  } catch (error) {
    showStatus(error.message, 'error');
    return;
  }
  el('uploadedImage').src = uploaded.dataUrl;
  phase = 'select';
  hideVerdict();
  clearStatus();
  render();
}

// ---- Inspection ----

function runInspection() {
  if (!hasImage() || phase === 'detecting') return;

  phase = 'detecting';
  hideVerdict();
  showStatus(`Inspecting the ${wording.item}...`, 'info');
  render();

  // A sample is named, not uploaded: the board reads its own copy, exactly as a cloud inspect-sample command does
  if (source === 'sample') {
    ui.send_message('detect_anomalies', { sample: selectedSample });
  } else {
    ui.send_message('detect_anomalies', { image: uploaded.base64, name: uploaded.name });
  }

  stopWaiting();
  answerTimer = setTimeout(() => {
    if (phase === 'detecting') {
      phase = 'select';
      showStatus('No answer from the board. Check that the app is running, then try again.', 'error');
      render();
    }
  }, ANSWER_TIMEOUT_MS);
}

function stopWaiting() {
  clearTimeout(answerTimer);
  answerTimer = null;
}

function handleDetectionResult(data) {
  // Results go to every open page: only the one that asked shows it, the others follow the lot totals
  if (phase !== 'detecting') return;
  stopWaiting();

  if (!data || !data.result_image) {
    phase = 'select';
    showStatus('No result image received from the board', 'error');
    render();
    return;
  }

  lastResult = { image: data.result_image, name: data.image_name || wording.item, result: data.result };
  el('resultImage').src = `data:image/jpeg;base64,${data.result_image}`;
  showVerdict(data);
  clearStatus();
  phase = 'result';
  render();
}

function handleDetectionError(data) {
  if (phase !== 'detecting') return;
  stopWaiting();
  phase = 'select';
  showStatus(`Inspection failed: ${(data && data.error) || 'unknown error'}`, 'error');
  render();
}

function formatNumber(value) {
  return Number(Number(value).toFixed(2)).toString();
}

function showVerdict(data) {
  const failed = data.result === 'fail';
  const regions = Number(data.detection_count) || 0;
  const parts = [
    `Highest anomaly score ${formatNumber(data.anomaly_max_score)}`,
    `${regions} region${regions === 1 ? '' : 's'} marked`,
    `${Number(data.processing_time_ms) || 0} ms`,
  ];
  if (Number(data.threshold) > 0) {
    parts.splice(1, 0, `threshold ${formatNumber(data.threshold)}`);
  }

  const verdict = el('verdict');
  verdict.className = `vi-verdict ${failed ? 'fail' : 'pass'}`;
  el('verdictText').textContent = verdictLabel(data.result);
  el('verdictDetail').textContent = parts.join(' · ');
  verdict.style.display = 'block';
}

function hideVerdict() {
  el('verdict').style.display = 'none';
}

function downloadResult() {
  if (!lastResult) return;
  const clean = text => String(text).replace(/\.(jpe?g|png)$/i, '').replace(/[^A-Za-z0-9_-]+/g, '-');
  const link = document.createElement('a');
  link.href = `data:image/jpeg;base64,${lastResult.image}`;
  link.download = `${clean(lotId || 'lot')}_${clean(lastResult.name)}_${lastResult.result || 'result'}.jpg`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}

// ---- Does the model in use belong to the use case? Its name is the only clue ----
// A use case's model_hint lists what the name should contain, separated by commas: "cell, Track B".

function modelHints(hint) {
  return String(hint || '').split(',').map((h) => h.trim()).filter(Boolean);
}

function words(text) {
  return String(text).toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
}

// A one-word hint fits anywhere in a word of the name: "cell" fits "blood-cells". A hint of several words must
// be there as those words in a row, or run together: "Track B" fits "track-b" and "TrackB", not "track bikes".
function nameFits(name, hint) {
  const hints = modelHints(hint).map(words).filter((h) => h.length);
  if (!hints.length) return true;
  const nameWords = words(name);
  return hints.some((h) => {
    if (h.length === 1) return nameWords.some((w) => w.includes(h[0]));
    if (nameWords.includes(h.join(''))) return true;
    return nameWords.some((_, i) => h.every((part, j) => nameWords[i + j] === part));
  });
}

// ---- Use case, lot, totals and threshold: the board owns them, the cloud can change them too ----

function applyState(state) {
  if (!state) return;

  // The board confirmed a change: a message about an earlier attempt no longer applies
  if (phase !== 'detecting') clearStatus();

  const newUseCase = state.use_case || null;
  const useCaseChanged = newUseCase !== useCase;
  useCase = newUseCase;
  wording = { ...DEFAULT_WORDING, ...(state.wording || {}) };
  applyWording();
  renderUseCases(Array.isArray(state.use_cases) ? state.use_cases : []);

  if (useCaseChanged) {
    // Another kind of picture: whatever was chosen or shown belongs to the previous use case
    stopWaiting();
    changeImage();
    source = 'sample';
  }

  const newSamples = Array.isArray(state.samples) ? state.samples : [];
  const newSamplesUrl = state.samples_url || 'samples/';
  const samplesChanged = newSamplesUrl !== samplesUrl || JSON.stringify(newSamples) !== JSON.stringify(samples);
  if (samplesChanged || el('sampleImagesGrid').childElementCount === 0) {
    samples = newSamples;
    samplesUrl = newSamplesUrl;
    if (selectedSample !== null && !samples.includes(selectedSample)) {
      selectedSample = null;
    }
    renderSamples();
  }
  render();

  const modelParts = [];
  if (state.model_name) modelParts.push(state.model_name);
  if (state.model_input) modelParts.push(`${state.model_input} input`);
  el('modelLine').textContent = modelParts.length
    ? `Model in use: ${modelParts.join(', ')}`
    : 'Model in use: not reported yet';
  // A model trained on other pictures still answers, with scores that mean nothing: the name is the only clue
  const hints = modelHints(wording.model_hint);
  const mismatch = state.model_name && !nameFits(state.model_name, wording.model_hint);
  el('modelWarning').textContent = mismatch
    ? `Check the model: its name does not mention ${hints.map((h) => `"${h}"`).join(' or ')}. A model trained on other pictures gives results that mean nothing here.`
    : '';

  applyInstaller(state.installer);

  lotId = state.lot_id || '';
  if (document.activeElement !== el('lotInput')) {
    el('lotInput').value = lotId;
  }

  const inspected = Number(state.inspected_count) || 0;
  el('inspectedCount').textContent = inspected;
  el('rejectCount').textContent = Number(state.reject_count) || 0;
  el('yieldPct').textContent = inspected > 0 ? `${formatNumber(state.yield_pct)}%` : '-';

  const last = state.last;
  el('lastInspection').textContent = last
    ? `Last: ${verdictLabel(last.result)} · ${last.image_name}${last.input_type === 'cloud' ? ' · requested from the cloud' : ''}`
    : '';

  const threshold = Number(state.threshold) || 0;
  if (document.activeElement !== el('thresholdInput')) {
    el('thresholdInput').value = formatNumber(threshold);
  }
  const modelNote =
    typeof state.model_threshold === 'number' ? ` The model's own threshold is ${formatNumber(state.model_threshold)}.` : '';
  el('thresholdHint').textContent =
    (threshold > 0
      ? `A ${wording.item} is ${wording.failed} when its highest anomaly score is ${formatNumber(threshold)} or more.`
      : `0 uses the model's own threshold: a ${wording.item} is ${wording.failed} when the model marks any region.`) + modelNote;
}

function renderUseCases(useCases) {
  const select = el('useCaseSelect');
  const list = JSON.stringify(useCases);
  if (list !== useCaseList) {
    useCaseList = list;
    select.replaceChildren(
      ...useCases.map(entry => {
        const option = document.createElement('option');
        option.value = entry.id;
        option.textContent = entry.title;
        return option;
      })
    );
  }
  select.value = useCase;
}

function applyUseCase() {
  const value = el('useCaseSelect').value;
  el('useCaseSelect').value = useCase; // the selector shows the new one once the board confirms it
  if (value && value !== useCase && phase !== 'detecting') {
    clearStatus();
    ui.send_message('set_use_case', { use_case: value });
  }
}

function applyLot() {
  const value = el('lotInput').value.trim();
  el('lotInput').blur(); // so the value the board confirms is shown
  if (!value) {
    showStatus(`Enter a ${wording.lot.toLowerCase()} id first.`, 'error');
    el('lotInput').value = lotId;
    return;
  }
  clearStatus();
  ui.send_message('set_lot', { lot_id: value });
}

function applyThreshold() {
  const value = parseFloat(el('thresholdInput').value);
  el('thresholdInput').blur();
  if (!Number.isFinite(value) || value < 0) {
    showStatus('The anomaly threshold must be 0 or more.', 'error');
    return;
  }
  clearStatus();
  ui.send_message('set_threshold', { threshold: value });
}

function handleSettingError(data) {
  showStatus((data && data.error) || 'The setting was not applied', 'error');
}

// ---- A model of your own: the board installs it from an Edge Impulse project API key ----
// Only boards with the model installer (scripts/workshop/model_agent.py) offer this.

function applyInstaller(installer) {
  const panel = el('installerPanel');
  const available = !!(installer && installer.available);
  show(panel, available, 'block');
  if (!available) return;

  const working = installer.state === 'working';
  const failed = installer.state === 'failed';
  el('installButton').disabled = working;
  el('installButton').textContent = working ? 'Installing...' : 'Install';
  const status = el('installStatus');
  status.textContent = working ? `${installer.step || 'Working'}...` : installer.message || '';
  status.classList.toggle('vi-warning', failed);
  if (working || failed) panel.open = true;
  if (installer.state === 'done') el('installKey').value = ''; // the key has done its work
}

function installModel() {
  const key = el('installKey').value.trim();
  const project = el('installProject').value.trim();
  const status = el('installStatus');
  if (!/^ei_\w+$/.test(key)) {
    status.textContent = 'Paste the API key of your Edge Impulse project: it starts with ei_.';
    status.classList.add('vi-warning');
    return;
  }
  if (project && !/^\d+$/.test(project)) {
    status.textContent = 'The project ID is a number. Leave it empty to let the board look it up.';
    status.classList.add('vi-warning');
    return;
  }
  status.classList.remove('vi-warning');
  status.textContent = 'Asking the board...';
  el('installButton').disabled = true;
  ui.send_message('install_model', { api_key: key, project_id: project });
}

// ---- Status line ----

function showStatus(message, type = 'info') {
  const status = el('statusMessage');
  status.textContent = message;
  status.className = `status-message ${type}`;
  status.style.display = 'block';
}

function clearStatus() {
  const status = el('statusMessage');
  status.style.display = 'none';
  status.textContent = '';
}
