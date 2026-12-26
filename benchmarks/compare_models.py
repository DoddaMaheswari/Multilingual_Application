"""Compare multilingual Whisper models against a reference transcript."""
import argparse
from pathlib import Path
from time import perf_counter
import unicodedata


def words(text):
    text = unicodedata.normalize('NFC', text).lower()
    return ''.join(' ' if unicodedata.category(c).startswith('P') else c for c in text).split()


def word_error_rate(reference, hypothesis):
    ref, hyp = words(reference), words(hypothesis)
    if not ref:
        raise ValueError('The reference transcript must contain words.')
    previous = list(range(len(hyp) + 1))
    for i, expected in enumerate(ref, 1):
        current = [i]
        for j, actual in enumerate(hyp, 1):
            current.append(min(current[-1] + 1, previous[j] + 1,
                               previous[j - 1] + (expected != actual)))
        previous = current
    return previous[-1] / len(ref)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('audio', type=Path)
    parser.add_argument('reference', type=Path)
    args = parser.parse_args()
    reference = args.reference.read_text(encoding='utf-8-sig')
    if not words(reference):
        parser.error('The reference transcript is empty.')
    from faster_whisper import WhisperModel
    for name in ('base', 'small'):
        model = WhisperModel(name, device='cpu', compute_type='int8')
        start = perf_counter()
        segments, info = model.transcribe(str(args.audio), language=None, task='transcribe', vad_filter=True)
        transcript = ' '.join(segment.text.strip() for segment in segments).strip()
        elapsed = perf_counter() - start
        print(f'{name}: language={info.language}, WER={word_error_rate(reference, transcript):.1%}, '
              f'time={elapsed:.1f}s')
        print(transcript)
        del model


if __name__ == '__main__':
    main()
