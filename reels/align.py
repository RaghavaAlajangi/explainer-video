"""Find when each word of a known script is spoken: align.py <recording> <script.txt> <words.json>."""
import difflib
import json
import pathlib
import re
import sys

import numpy as np
from faster_whisper import WhisperModel, decode_audio

RATE = 16000


def plain(word: str) -> str:
    return re.sub(r"[^\w]", "", word.lower())


def onset(audio: np.ndarray, start: float, end: float) -> float:
    """Words after a pause are marked early. Move the start to where the sound begins."""
    step = RATE // 100
    part = audio[int(start * RATE):int(end * RATE)]
    level = [float(np.abs(part[i:i + step]).max()) for i in range(0, len(part) - step, step)]
    loud = [i for i, v in enumerate(level) if v > 0.06 * float(np.abs(audio).max())]
    return float(start) + (loud[0] / 100 if loud else 0.0)


def match(script: list, heard: list) -> tuple:
    """Give every script word a [start, end]. Words heard differently share the gap around them."""
    times = [None] * len(script)
    blocks = difflib.SequenceMatcher(None, [plain(w) for w in script], [plain(w) for w, _, _ in heard], autojunk=False)
    for a, b, n in blocks.get_matching_blocks():
        for k in range(n):
            times[a + k] = [heard[b + k][1], heard[b + k][2]]
    hits = sum(t is not None for t in times)
    i = 0
    while i < len(times):
        if times[i]:
            i += 1
            continue
        j = i
        while j < len(times) and not times[j]:
            j += 1
        start = times[i - 1][1] if i else heard[0][1]
        end = times[j][0] if j < len(times) else heard[-1][2]
        step = max(0.0, end - start) / (j - i)
        for k in range(i, j):
            times[k] = [start + step * (k - i), start + step * (k - i + 1)]
        i = j
    return times, hits / len(script)


def main() -> None:
    voice, script_path, out = sys.argv[1:4]
    text = pathlib.Path(script_path).read_text(encoding="utf-8")
    model = WhisperModel("base", device="cpu", compute_type="int8")
    audio = decode_audio(voice, sampling_rate=RATE)
    # No initial_prompt: given the script as a hint, the model skips most of the speech.
    segments, _ = model.transcribe(audio, word_timestamps=True)
    heard = [(w.word, onset(audio, w.start, w.end), w.end) for s in segments for w in s.words if plain(w.word)]
    if not heard:
        sys.exit("No speech found in the recording")
    times, score = match(text.split(), heard)
    if score < 0.7:
        sys.exit(f"Only {score:.0%} of the script was heard. Is this the right recording for this script?")
    words = [[round(a, 3), round(b, 3)] for a, b in times]
    pathlib.Path(out).write_text(json.dumps({"text": text, "words": words}), encoding="utf-8")
    print(f"voice matched, {score:.0%} of words heard as written, {words[-1][1]:.1f} s")


if __name__ == "__main__":
    main()
