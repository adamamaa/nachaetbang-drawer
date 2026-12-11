# 배경음(패드)을 수식으로 직접 합성합니다. 외부 음원을 쓰지 않아 저작권 문제가 없습니다.
import sys, wave
import numpy as np
out, total = sys.argv[1], float(sys.argv[2])
sr = 44100
n = int(sr * total)
t = np.arange(n) / sr
N = lambda name: 440.0 * 2 ** (({"C":-9,"D":-7,"E":-5,"F":-4,"G":-2,"A":0,"B":2}[name[0]] + 12 * (int(name[1]) - 4)) / 12)
chords = [["C3","G3","E4","B4","D5"], ["A2","E3","C4","G4","B4"], ["F2","C3","A3","E4","G4"], ["G2","D3","B3","E4","A4"]]
seg = 8.0
L = np.zeros(n); R = np.zeros(n)
rng = np.random.default_rng(7)
for ci in range(int(total / seg) + 2):
    ch = chords[ci % len(chords)]
    start = ci * seg - 2.0
    env = np.clip((t - start) / 3.0, 0, 1) * np.clip((start + seg + 3.0 - t) / 3.0, 0, 1)
    env = np.sin(env * np.pi / 2) ** 2
    if not env.any(): continue
    for k, nm in enumerate(ch):
        f = N(nm)
        amp = 0.30 / (1 + k * 0.35)
        ph = rng.uniform(0, 6.28, 3)
        a = np.sin(2*np.pi*f*t + ph[0]) + 0.5*np.sin(2*np.pi*f*1.003*t + ph[1]) + 0.12*np.sin(2*np.pi*2*f*t + ph[2])
        trem = 1 + 0.12 * np.sin(2*np.pi*(0.07 + 0.02*k)*t + ph[0])
        pan = 0.5 + 0.3 * np.sin(k * 1.7)
        L += a * amp * env * trem * (1 - pan); R += a * amp * env * trem * pan
fade = np.clip(t / 2.5, 0, 1) * np.clip((total - t) / 4.0, 0, 1)
peak = max(np.abs(L).max(), np.abs(R).max())
st = np.stack([L, R], 1) * fade[:, None] / peak * 0.5
w = wave.open(out, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
w.writeframes((st * 32767).astype("<i2").tobytes()); w.close()
print("ok", total)
