# Foote novelty on log-mel + chroma features: where does the music change, and where does it sit still too long?
import sys, numpy as np, soundfile as sf, librosa
SR = 22050
def feats(path, t0=0, t1=None):
    y, sr = librosa.load(path, sr=SR, mono=True, offset=t0, duration=None if t1 is None else t1 - t0)
    hop = SR // 2
    M = librosa.power_to_db(librosa.feature.melspectrogram(y=y, sr=SR, n_fft=4096, hop_length=hop, n_mels=48), ref=np.max)
    C = librosa.feature.chroma_stft(y=y, sr=SR, n_fft=4096, hop_length=hop)
    F = np.vstack([(M - M.mean(1, keepdims=True)) / 10, C * 2])
    return F, hop / SR
def novelty(F, w=16):
    n = F.shape[1]; nov = np.zeros(n)
    for i in range(w, n - w):
        a = F[:, i - w:i].mean(1); b = F[:, i:i + w].mean(1)
        nov[i] = np.linalg.norm(a - b)
    return nov
if __name__ == '__main__':
    path = sys.argv[1]; thr = float(sys.argv[2]) if len(sys.argv) > 2 else 1.2
    F, dt = feats(path); nov = novelty(F)
    pk = [i for i in range(1, len(nov) - 1) if nov[i] >= nov[i - 1] and nov[i] >= nov[i + 1] and nov[i] > thr]
    ts = [round(i * dt, 1) for i in pk]
    gaps = np.diff([0] + ts + [len(nov) * dt])
    print('changes at (s):', ts)
    print('longest gaps (s):', sorted([(round(g, 1), round(s, 1)) for g, s in zip(gaps, [0] + ts)], reverse=True)[:6])
