"""
words.py: do the words come through? Claude can't hear, so a speech recogniser listens instead.

    pip install sherpa-onnx
    python3 tools/words.py /path/to/sherpa-onnx-whisper-base.en      after mix.py

The model is a free download from the sherpa-onnx releases on GitHub (tag asr-models).
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np, scipy.signal as ss, sherpa_onnx
from score import here

M = sys.argv[1] + '/base.en-'
rec = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=M + 'encoder.int8.onnx', decoder=M + 'decoder.int8.onnx', tokens=M + 'tokens.txt', num_threads=2)
x = np.load(here('out/master.npy')).mean(0)

PARTS = [("it's a voice", 17.6, 21.2), ("the same, cut later", 18.2, 22.0), ('one at a time (choir)', 47.6, 52), ('out of the dark (choir)', 51.6, 56), ('into a line (choir)', 55.6, 60), ('into a song (choir)', 59.6, 64.5),
         ('the first hook', 82.5, 92.2), ('the second hook', 98.5, 108.2), ('one voice', 119.6, 130), ('the climax', 181, 190.5)]
for name, a, b in PARTS:
    y = ss.resample_poly(x[int(a * 48000):int(b * 48000)], 1, 3); s = rec.create_stream()
    s.accept_waveform(16000, (y / np.abs(y).max() * .7).astype(np.float32)); rec.decode_stream(s)
    print(f'{name:26s}{s.result.text.strip()}')
