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

- Upload MP3, WAV, M4A and AAC files up to 100 MB.
- Whisper automatically detects the spoken language and transcribes audio locally.
- The output language selector controls translation of the transcript. For example, a Hindi recording with English selected produces an English transcript.
- The result displays the detected spoken language and the transcript language.
- The original transcript remains available when translation is needed. If translation fails, retry it without uploading the audio again.
- Copy, edit or download the transcript as a text file.
- Enter up to 5,000 characters in the selected language to generate MP3 speech.
- Text to speech translates input into the selected output language before generating audio. For example, enter English text and select Telugu to hear Telugu speech.
- Play, pause and download generated audio.

## Processing and connectivity

The first transcription downloads the multilingual Whisper base model. CPU processing can take time depending on recording length and hardware. Set the `WHISPER_MODEL` environment variable to choose another multilingual model, such as `small`.

Translation uses Google through deep-translator. If it fails and the input language is known, the app retries through MyMemory. Speech generation uses Google through gTTS. These features require internet access and send text to the respective service. Audio transcription runs locally after the model is downloaded. The application is intended for local use.

The original microphone experiment remains in `STT.py` and is independent of the web app.
