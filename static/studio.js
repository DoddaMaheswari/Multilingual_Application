const byId = id => document.getElementById(id);
const tabs = [...document.querySelectorAll('[data-panel]')];
function selectTab(tab) {
  tabs.forEach(item => {
    const active = item === tab;
    item.setAttribute('aria-selected', String(active));
    byId(item.dataset.panel).hidden = !active;
  });
}
tabs.forEach((tab, index) => {
  tab.addEventListener('click', () => selectTab(tab));
  tab.addEventListener('keydown', event => {
    if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
      event.preventDefault();
      const next = tabs[(index + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length];
      selectTab(next);
      next.focus();
    }
  });
});

const audioInput = byId('audio');
const drop = byId('drop');
function showFile() {
  byId('file-name').textContent = audioInput.files[0]?.name || 'Choose a file or drag it here';
}
audioInput.addEventListener('change', showFile);
['dragenter', 'dragover'].forEach(type => drop.addEventListener(type, event => {
  event.preventDefault();
  drop.classList.add('drag');
}));
['dragleave', 'drop'].forEach(type => drop.addEventListener(type, event => {
  event.preventDefault();
  drop.classList.remove('drag');
}));
drop.addEventListener('drop', event => {
  if (event.dataTransfer.files.length) {
    const transfer = new DataTransfer();
    transfer.items.add(event.dataTransfer.files[0]);
    audioInput.files = transfer.files;
    showFile();
  }
});
function status(id, message, error = false) {
  const element = byId(id);
  element.textContent = message;
  element.classList.toggle('error', error);
}
async function checked(response) {
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(data.error || 'Request failed. Please try again.');
  }
  return response;
}
let transcriptLanguages;
byId('stt-form').addEventListener('submit', async event => {
  event.preventDefault();
  const button = event.currentTarget.querySelector('button[type=submit]');
  button.disabled = true;
  byId('transcript-result').hidden = true;
  status('stt-status', 'Processing audio. The first request may take longer while the model downloads.');
  try {
    const response = await checked(await fetch('/api/transcribe', {method:'POST', body:new FormData(event.currentTarget)}));
    const data = await response.json();
    byId('transcript').value = data.text;
    byId('original-text').value = data.original_text;
    byId('original-transcript').open = false;
    byId('original-transcript').hidden = !data.warning && data.source === data.target.split('-')[0];
    byId('retry-translation').hidden = !data.warning;
    transcriptLanguages = {source:data.source, sourceName:data.source_name, target:data.target};
    byId('source-info').textContent = 'Detected spoken language: ' + (data.source_name || data.source) + ' · Transcript language: ' + data.language;
    byId('transcript-result').hidden = false;
    status('stt-status', data.warning || 'Transcription complete.', Boolean(data.warning));
  } catch (error) {
    status('stt-status', error.message, true);
  } finally { button.disabled = false; }
});
byId('retry-translation').addEventListener('click', async () => {
  const button = byId('retry-translation');
  button.disabled = true;
  status('stt-status', 'Retrying translation…');
  try {
    const response = await checked(await fetch('/api/translate', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({text:byId('original-text').value, source:transcriptLanguages.source,
        target:transcriptLanguages.target})
    }));
    const data = await response.json();
    byId('transcript').value = data.text;
    byId('source-info').textContent = 'Detected spoken language: ' + transcriptLanguages.sourceName + ' · Transcript language: ' + data.language;
    button.hidden = true;
    status('stt-status', 'Translation complete.');
  } catch (error) {
    status('stt-status', error.message, true);
  } finally { button.disabled = false; }
});
byId('copy').addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(byId('transcript').value);
    status('stt-status', 'Text copied.');
  } catch {
    byId('transcript').select();
    status('stt-status', 'Text selected. Press Ctrl+C to copy.');
  }
});
byId('download-text').addEventListener('click', () => {
  const url = URL.createObjectURL(new Blob([byId('transcript').value], {type:'text/plain;charset=utf-8'}));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'transcript.txt';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
byId('speech-text').addEventListener('input', event => {
  byId('count').textContent = event.target.value.length.toLocaleString() + ' / 5,000 characters';
});
let audioUrl;
byId('tts-form').addEventListener('submit', async event => {
  event.preventDefault();
  const button = event.currentTarget.querySelector('button[type=submit]');
  button.disabled = true;
  byId('speech-result').hidden = true;
  byId('player').pause();
  status('tts-status', 'Translating text and generating speech…');
  try {
    const response = await checked(await fetch('/api/synthesize', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({text:byId('speech-text').value, language:byId('voice-language').value,
        source_language:byId('source-language').value})
    }));
    const data = await response.json();
    const bytes = Uint8Array.from(atob(data.audio), character => character.charCodeAt(0));
    const blob = new Blob([bytes], {type:'audio/mpeg'});
    byId('translated-speech').value = data.translated_text;
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    audioUrl = URL.createObjectURL(blob);
    byId('player').src = audioUrl;
    byId('download-audio').href = audioUrl;
    byId('speech-result').hidden = false;
    status('tts-status', 'Speech generated in ' + data.language + '.');
  } catch (error) {
    status('tts-status', error.message, true);
  } finally { button.disabled = false; }
});
