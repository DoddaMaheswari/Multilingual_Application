from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from base64 import b64encode
from html import unescape
from io import BytesIO
import os

from flask import Flask, jsonify, render_template, request
from deep_translator import GoogleTranslator
from deep_translator.constants import GOOGLE_LANGUAGES_TO_CODES
from gtts import gTTS
import requests

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024
FORMATS = {'.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac'}
LANGUAGES = {
    'en': 'English', 'hi': 'Hindi', 'es': 'Spanish', 'fr': 'French',
    'de': 'German', 'it': 'Italian', 'pt': 'Portuguese', 'ar': 'Arabic',
    'zh-CN': 'Chinese (Simplified)', 'ja': 'Japanese', 'ko': 'Korean',
    'bn': 'Bengali', 'ta': 'Tamil', 'te': 'Telugu', 'mr': 'Marathi',
    'gu': 'Gujarati', 'kn': 'Kannada', 'ml': 'Malayalam', 'ru': 'Russian',
    'ur': 'Urdu', 'tr': 'Turkish', 'nl': 'Dutch', 'id': 'Indonesian',
}
_model = None
_model_lock = Lock()


def get_model():
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                from faster_whisper import WhisperModel
                from huggingface_hub.errors import LocalEntryNotFoundError
                model_name = os.getenv('WHISPER_MODEL', 'small')
                options = dict(device='cpu', compute_type='int8')
                try:
                    _model = WhisperModel(model_name, local_files_only=True, **options)
                except LocalEntryNotFoundError:
                    _model = WhisperModel(model_name, **options)
    return _model


def source_language_name(code):
    whisper_names = {'zh': 'Chinese', 'yue': 'Cantonese', 'jw': 'Javanese', 'my': 'Burmese'}
    if code in whisper_names:
        return whisper_names[code]
    if code in LANGUAGES:
        return LANGUAGES[code]
    for name, google_code in GOOGLE_LANGUAGES_TO_CODES.items():
        if google_code == code:
            return name.title()
    return f'Unknown language ({code})'


def translate_with_mymemory(text, source, target):
    # MyMemory accepts at most 500 UTF-8 bytes per request.
    pair = f"{source.split('-')[0]}|{target.split('-')[0]}"
    parts = []
    remaining = text.strip()
    while remaining:
        size = 0
        end = 0
        for character in remaining:
            size += len(character.encode('utf-8'))
            if size > 450:
                break
            end += 1
        if end < len(remaining):
            space = remaining.rfind(' ', 0, end)
            if space > 0:
                end = space
        chunk = remaining[:end]
        response = requests.get('https://api.mymemory.translated.net/get',
                                params={'q': chunk, 'langpair': pair}, timeout=25)
        response.raise_for_status()
        result = response.json()
        if str(result.get('responseStatus')) != '200':
            raise ValueError('MyMemory could not translate the text')
        translated = result.get('responseData', {}).get('translatedText')
        if not translated:
            raise ValueError('MyMemory returned no translation')
        parts.append(unescape(translated))
        remaining = remaining[end:].lstrip()
    return ' '.join(parts)


def translate_text(text, target, source='auto'):
    if source != 'auto' and source.lower().split('-')[0] == target.lower().split('-')[0]:
        return text
    # GoogleTranslator accepts fewer than 5,000 characters per request.
    chunks = []
    remaining = text
    while remaining:
        if len(remaining) <= 4500:
            chunks.append(remaining)
            break
        split = remaining.rfind(' ', 0, 4500)
        if split <= 0:
            split = 4500
        chunks.append(remaining[:split])
        remaining = remaining[split:].lstrip()
    try:
        google_source = 'zh-CN' if source == 'zh' else source
        if google_source not in GOOGLE_LANGUAGES_TO_CODES.values() and google_source != 'auto':
            google_source = 'auto'
        translator = GoogleTranslator(source=google_source, target=target)
        translated = [translator.translate(chunk) for chunk in chunks]
        if not all(translated):
            raise ValueError('Google returned no translation')
        return ' '.join(translated)
    except Exception:
        app.logger.exception('Google translation failed')
        if source == 'auto':
            raise
        return translate_with_mymemory(text, source, target)


@app.get('/')
def index():
    return render_template('index.html', languages=LANGUAGES)


@app.post('/api/transcribe')
def transcribe():
    upload = request.files.get('audio')
    target = request.form.get('output_language', request.form.get('language', 'en'))
    if not upload or not upload.filename:
        return jsonify(error='Choose an audio file first.'), 400
    suffix = Path(upload.filename).suffix.lower()
    if suffix not in FORMATS or target not in LANGUAGES:
        return jsonify(error='Choose a supported audio format and language.'), 400
    stage = 'audio decoding'
    try:
        with TemporaryDirectory() as directory:
            path = Path(directory) / ('audio' + suffix)
            upload.save(path)
            from faster_whisper.audio import decode_audio
            waveform = decode_audio(str(path), sampling_rate=16000)
            if not len(waveform):
                return jsonify(error='The audio file contains no samples.'), 422
            stage = 'Whisper model loading'
            model = get_model()
            stage = 'speech recognition'
            try:
                segments, info = model.transcribe(waveform, language=None, task='transcribe', vad_filter=True)
                text = ' '.join(segment.text.strip() for segment in segments).strip()
            except Exception:
                app.logger.exception('Speech filter failed; retrying without it')
                text = ''
            if not text:
                segments, info = model.transcribe(waveform, language=None, task='transcribe', vad_filter=False)
                text = ' '.join(segment.text.strip() for segment in segments).strip()
        if not text:
            return jsonify(error='No speech was detected in this audio.'), 422
        source = info.language
        source_name = source_language_name(source)
        original_text = text
        if source != target.lower().split('-')[0]:
            try:
                text = translate_text(text, target, source)
            except Exception:
                app.logger.exception('Translation failed')
                return jsonify(text=text, original_text=original_text, source=source, source_name=source_name,
                               language=source_name, target=target,
                               warning='Translation failed. The original transcript is shown. You can retry translation.')
        return jsonify(text=text, original_text=original_text, source=source, source_name=source_name,
                       language=LANGUAGES[target], target=target)
    except Exception:
        app.logger.exception('Transcription failed during %s', stage)
        return jsonify(error=f'Failed during {stage}. See the application terminal for details.'), 503


@app.post('/api/translate')
def retry_translation():
    data = request.get_json(silent=True) or {}
    text = data.get('text', '')
    source = data.get('source', '')
    target = data.get('target', '')
    if (not isinstance(text, str) or not text.strip() or len(text) > 100000
            or not isinstance(source, str) or not source.isalpha() or len(source) not in (2, 3)
            or target not in LANGUAGES):
        return jsonify(error='Invalid transcript or language.'), 400
    try:
        return jsonify(text=translate_text(text, target, source), language=LANGUAGES[target])
    except Exception:
        app.logger.exception('Transcript translation retry failed')
        return jsonify(error='Translation failed. Check your internet connection and try again.'), 503


@app.post('/api/synthesize')
def synthesize():
    data = request.get_json(silent=True) or {}
    text = str(data.get('text', '')).strip()
    language = data.get('language', 'en')
    source = data.get('source_language', 'auto')
    if not text or len(text) > 5000 or language not in LANGUAGES or source not in {*LANGUAGES, 'auto'}:
        return jsonify(error='Enter up to 5,000 characters and select a supported language.'), 400
    stage = 'Translation'
    try:
        spoken_text = translate_text(text, language, source)
        if not spoken_text:
            raise ValueError('Translation returned no text')
        stage = 'Speech generation'
        audio = BytesIO()
        gTTS(text=spoken_text, lang=language).write_to_fp(audio)
        return jsonify(translated_text=spoken_text, language=LANGUAGES[language],
                       audio=b64encode(audio.getvalue()).decode('ascii'))
    except Exception:
        app.logger.exception('%s failed', stage)
        return jsonify(error=f'{stage} failed. Check your internet connection and try again.'), 503


@app.errorhandler(413)
def too_large(_error):
    return jsonify(error='Audio must be smaller than 100 MB.'), 413


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)
