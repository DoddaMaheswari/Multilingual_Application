# Speech Studio

A multilingual web application for uploaded audio transcription and text to speech.

## Run locally

Use Python 3.10 or newer. In PowerShell, from this directory, run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000 in your browser.

## Features

- Upload MP3, WAV, M4A, AAC, OGG and FLAC files up to 100 MB.
- Whisper automatically detects the spoken language and transcribes audio locally.
- The output language selector controls translation of the transcript. For example, a Hindi recording with English selected produces an English transcript.
- The result displays the detected spoken language and the transcript language.
- The original transcript remains available when translation is needed. If translation fails, retry it without uploading the audio again.
- Copy, edit or download the transcript as a text file.
- Enter up to 5,000 characters in the selected language to generate MP3 speech.
- Text to speech translates input into the selected output language before generating audio. This is an application choice that lets users enter English and select Telugu speech. The PDF describes speech in the selected language and does not explicitly require translation.
- Play, pause and download generated audio.

## Processing and connectivity

The default is the multilingual Whisper small model. The first transcription downloads it if it is not cached. CPU processing can take time depending on recording length and hardware. Set `$env:WHISPER_MODEL = 'base'` in PowerShell before starting the app to use the base model.

The model loading lock covers initialization. The Flask development server can process concurrent requests, and transcription is not serialized. This setup is intended for a single user demo.

## Comparing models

Use a Telugu recording and a UTF-8 text file containing its reference transcript. Run

```powershell
.\.venv\Scripts\python.exe benchmarks/compare_models.py recording.wav reference.txt
```

The script reports word error rate and elapsed transcription time for base and small. Lower word error rate is better. Use several recordings with different speakers and noise levels before drawing conclusions. The first run downloads any missing models.

### Preliminary results

On the included synthetic Telugu sample, CPU int8 transcription produced the following results with automatic language detection and speech filtering enabled.

| Model | Detected language | Word error rate | Transcription time |
| --- | --- | --- | --- |
| base | Telugu | 144.4% | 2.7 seconds |
| small | Telugu | 111.1% | 8.6 seconds |

Timing excludes model loading. Both models produced substantial errors, including text in other scripts. Word error rate can exceed 100% when the hypothesis contains insertions. This short synthetic sample cannot establish accuracy for real Telugu speakers. The sample and reference are in `benchmarks/`. To regenerate the sample, run `benchmarks/generate_telugu_sample.py` with the virtual environment Python.

For language codes outside the dropdown, the app looks up a display name and uses automatic source detection for Google if it cannot pass the detected code. MyMemory receives the detected code on fallback and may still reject unsupported language pairs. Run the offline checks with `.\.venv\Scripts\python.exe -m unittest discover -s tests`. These checks simulate provider failure and do not verify live translation.

A live Hawaiian to English check translated “Aloha kakahiaka, pehea oe?” as “Good morning, how are you?” Google returned a rate limit error and MyMemory supplied the translation. This checks one phrase and one language pair.

Translation uses Google through deep-translator. If it fails and the input language is known, the app retries through MyMemory. Speech generation uses Google through gTTS. These features require internet access and send text to the respective service. Audio transcription runs locally after the model is downloaded. The application is intended for local use.

The original microphone experiment remains in `STT.py` and is independent of the web app.
