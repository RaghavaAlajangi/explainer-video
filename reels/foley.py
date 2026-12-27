"""Extra sounds for the reels, on top of the 14 in core/audio: foley.py <events.json> <seconds> <out.wav>.

Does nothing when a reel only uses the built-in sounds. Add a sound by adding a function to SOUNDS.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import signal

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "core" / "audio"))
import mix_master  # noqa: E402
from synth_audio import SR, stereo_pan  # noqa: E402

BUILT_IN = {"whoosh", "pop", "click", "keystroke", "marker", "riser", "sub_drop", "chime", "radar_ping",
            "paper_flip", "data_tick", "glitch", "shutter", "stamp"}
TAU = 2*np.pi


def axis(seconds):
    return np.arange(int(seconds*SR))/SR


def noise(t, low, high, rng):
    return signal.sosfilt(signal.butter(2, [low, high], "band", fs=SR, output="sos"), rng.standard_normal(len(t)))


def glide(freq):
    return TAU*np.cumsum(freq)/SR


def swell(t, attack, release):
    """0 to 1 in `attack` seconds, back to 0 over the last `release` seconds."""
    return np.clip(t/attack, 0, 1)*np.clip((t[-1]-t)/release, 0, 1)


def buzz(freq, harmonics=24):
    phase = glide(freq)
    return sum(np.sin(k*phase)/k*(k*freq < SR/2.5) for k in range(1, harmonics))


def vowel(x, formants=((730, 90), (1090, 110), (2440, 170))):
    """Voice-like 'ah' colouring."""
    return sum(signal.lfilter(*signal.iirpeak(f, f/w, fs=SR), x)*g for (f, w), g in zip(formants, (1, 0.6, 0.25)))


def birds(rng):
    t, out = axis(4.6), np.zeros(int(4.6*SR))
    start = 0.15
    while start < 4.0:
        base = rng.uniform(2900, 4300)
        for i in range(rng.integers(2, 5)):
            c = axis(rng.uniform(0.06, 0.11))
            chirp = np.sin(glide(base+rng.uniform(-900, 900)*np.sin(np.pi*c/c[-1])))*np.sin(np.pi*c/c[-1])**2
            a = int((start+i*0.12)*SR)
            out[a:a+len(c)] += chirp[:len(out)-a]*rng.uniform(0.4, 1)
        start += rng.uniform(0.6, 1.0)
    return out*0.2*swell(t, 0.05, 0.3)


def sip(rng):
    t = axis(0.75)
    return noise(t, 1400, 5200, rng)*(0.55+0.45*np.sin(TAU*(24+22*t)*t))*(t/t[-1])**0.8*swell(t, 0.05, 0.06)*0.4


def ahh(rng):
    t = axis(1.0)
    return (vowel(buzz(150-48*t))*0.5+noise(t, 500, 3000, rng)*0.12)*swell(t, 0.1, 0.65)*1.1


def scratch(rng):
    t = axis(0.42)
    move = np.abs(np.sin(TAU*2.6*t+0.3))
    return (np.sin(glide(300+2300*move))*0.35+noise(t, 700, 6500, rng)*0.8)*move*swell(t, 0.01, 0.05)*0.5


def stab(root, seconds, rng):
    """Overdone orchestra hit: brass-like stack, low strings, drum."""
    t = axis(seconds)
    brass = sum(buzz(np.full(len(t), root*r*(1+d))+root*0.012*np.sin(TAU*5.5*t)*np.clip(t-0.25, 0, 1))
                for r in (1, 1.5, 2, 2.4, 4) for d in (-0.003, 0.004))
    brass = signal.sosfilt(signal.butter(2, 2600, fs=SR, output="sos"), brass)
    drum = np.sin(glide(48+70*np.exp(-t*22)))*np.exp(-t*4.5)*4+noise(t, 90, 900, rng)*np.exp(-t*30)*2
    return np.tanh((brass*np.exp(-t*2.2/seconds)+drum)*0.32)*swell(t, 0.008, seconds*0.45)*0.62


def slowmo(rng):
    t = axis(1.7)
    return (np.sin(glide(190*np.exp(-t*1.3)+34))*0.7+noise(t, 120, 700, rng)*0.8)*np.sin(np.pi*t/t[-1])**1.3*0.5


def ringing(rng):
    t = axis(1.6)
    return (np.sin(TAU*3150*t)+0.5*np.sin(TAU*3158*t))*swell(t, 0.5, 0.05)*0.07


def crash(rng):
    t = axis(1.0)
    out = noise(t, 1800, 12000, rng)*np.exp(-t*26)*1.1+np.sin(glide(90+160*np.exp(-t*40)))*np.exp(-t*22)*0.6
    for _ in range(34):
        a = int(rng.exponential(0.11)*SR)
        n = len(t)-a
        if n > 0:
            out[a:] += np.sin(TAU*rng.uniform(2200, 9000)*t[:n])*np.exp(-t[:n]*rng.uniform(18, 55))*rng.uniform(0.05, 0.22)
    return np.tanh(out)*0.62


def clang(rng):
    t = axis(0.4)
    tone = sum(np.sin(TAU*f*rng.uniform(0.98, 1.02)*t)*np.exp(-t*d)*g for f, d, g in
               ((640, 13, 0.6), (1530, 11, 0.5), (2460, 16, 0.35), (3890, 24, 0.25)))
    return (tone+noise(t, 1500, 9000, rng)*np.exp(-t*120))*0.36


def tom(rng):
    t = axis(0.3)
    return (np.sin(glide(82+95*np.exp(-t*28)))*np.exp(-t*13)+noise(t, 200, 2000, rng)*np.exp(-t*90)*0.4)*0.6


def torch(rng):
    t = axis(1.75)
    crackle = (rng.random(len(t)) < 0.0011)*rng.uniform(0.5, 2.2, len(t))
    return (noise(t, 2400, 9500, rng)*0.35+signal.lfilter([1], [1, -0.93], crackle)*0.7)*swell(t, 0.05, 0.08)*0.42


def plink(rng):
    t = axis(0.13)
    return np.sin(glide(620+1500*(t/t[-1])**2))*np.exp(-t*30)*np.clip(t*600, 0, 1)*0.4


def choir(rng):
    """Triumphant 'aah' that loses its nerve after 1.45 s."""
    t = axis(2.5)
    bend = 2.0**(-(np.maximum(t-1.45, 0)*1.25)**1.4)
    voices = sum(buzz(f*bend*(1+0.006*np.sin(TAU*(5+i*0.23)*t+i)), 16) for i, f in enumerate((196, 246.9, 293.7, 392, 493.9)))
    return np.tanh((vowel(voices)*0.5+voices*0.05)*0.6)*swell(t, 0.3, 0.6)*0.9


def creak(rng):
    t = axis(1.5)
    pulses = np.diff(np.floor(np.cumsum(34+30*np.sin(TAU*0.55*t)**2+16*np.sin(TAU*1.7*t))/SR), prepend=0)
    wood = sum(signal.lfilter(*signal.iirpeak(f, 14, fs=SR), pulses)*g for f, g in ((430, 1), (910, 0.8), (1720, 0.5)))
    return wood/np.max(np.abs(wood))*swell(t, 0.15, 0.3)*0.42


def exhale(rng):
    t = axis(1.5)
    return (noise(t, 350, 2100, rng)*0.8+vowel(buzz(105-30*t))*0.16)*swell(t, 0.18, 1.1)*0.7


def slide_down(rng):
    t = axis(1.15)
    phase = glide(1450*np.exp(-t*1.25)+18*np.sin(TAU*6.5*t))
    return (np.sin(phase)+0.12*np.sin(2*phase)+noise(t, 1000, 4000, rng)*0.04)*swell(t, 0.04, 0.09)*0.33


def squeak(rng):
    t = axis(0.2)
    phase = glide(1050+850*np.sin(np.pi*t/t[-1]))
    return (np.sin(phase)+0.35*np.sin(2*phase))*np.sin(np.pi*t/t[-1])**0.7*0.26


SOUNDS = {
    "birds": birds, "sip": sip, "ahh": ahh, "scratch": scratch, "slowmo": slowmo, "ringing": ringing, "crash": crash,
    "dun": lambda rng: stab(98.0, 0.75, rng), "dun_low": lambda rng: stab(69.3, 1.9, rng),
    "clang": clang, "tom": tom, "torch": torch, "plink": plink, "choir": choir, "creak": creak,
    "exhale": exhale, "slide_down": slide_down, "squeak": squeak,
}


def main():
    source, seconds, out = sys.argv[1:4]
    events = json.loads(pathlib.Path(source).read_text(encoding="utf-8"))
    names = {e["sfx"] for e in events}
    unknown = names-BUILT_IN-SOUNDS.keys()
    if unknown:
        sys.exit(f"Unknown sounds: {', '.join(sorted(unknown))}")
    if not names & SOUNDS.keys():
        return
    built_in = mix_master.synth_sfx

    def synth(kind, seed=42, pan=0.0):
        if kind not in SOUNDS:
            return built_in(kind, seed=seed, pan=pan)
        return stereo_pan(SOUNDS[kind](np.random.default_rng(seed)), pan)

    mix_master.synth_sfx = synth
    mix_master.build_master_mix(float(seconds), out, bgm_style="none", events=events)
    print("mixed")


if __name__ == "__main__":
    main()
