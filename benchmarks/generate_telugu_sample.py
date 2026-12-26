"""Generate a synthetic Telugu sample for a preliminary model comparison."""
from pathlib import Path
from gtts import gTTS

TEXT = (
    "నమస్కారం. నా పేరు అనిత. నేను హైదరాబాద్ నగరంలో నివసిస్తున్నాను. "
    "ఈ రోజు వాతావరణం చాలా బాగుంది. రేపు నేను పుస్తకాల దుకాణానికి వెళ్తాను."
)

if __name__ == '__main__':
    directory = Path(__file__).parent
    gTTS(text=TEXT, lang='te').save(str(directory / 'telugu-synthetic.mp3'))
    (directory / 'telugu-reference.txt').write_text(TEXT, encoding='utf-8')
