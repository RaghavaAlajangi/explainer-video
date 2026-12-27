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


def oompah(bar):
    """One 1.2 s bar of a circus tune. Nothing rings past the bar, so the music can stop dead."""
    root, fifth, third, tune = (
        (0, 7, 4, (4, 3, 4, 7, 0, None, 4, None)), (5, 12, 9, (9, 8, 9, 12, 5, None, 9, None)),
        (7, 14, 11, (11, 9, 7, 5, 2, None, 5, None)), (0, 7, 4, (4, 7, 4, 2, 0, None, 0, None)))[bar]
    out = np.zeros(int(1.2*SR))

    def note(at, semitone, octave, seconds, gain, harmonics):
        t, freq = axis(seconds), 261.63*2**(octave+semitone/12)
        tone = sum(np.sin(TAU*freq*k*t)*g for k, g in harmonics)*np.exp(-t*2.5/seconds)*swell(t, 0.006, 0.02)*gain
        a = int(at*SR)
        out[a:a+len(t)] += tone[:len(out)-a]

    for at, semitone in ((0, root), (0.6, fifth-12)):
        note(at, semitone, -1, 0.26, 0.5, ((1, 1), (2, 0.6), (3, 0.35), (4, 0.15)))
    for at in (0.3, 0.9):
        for semitone in (root, third, fifth):
            note(at, semitone, 0, 0.13, 0.13, ((1, 1), (2, 0.4), (3, 0.2)))
    for i, semitone in enumerate(tune):
        if semitone is not None:
            note(i*0.15, semitone, 1, 0.14 if i < 4 else 0.27, 0.3, ((1, 1), (2, 0.5), (3, 0.12)))
    return out*0.6


def applause(rng):
    t = axis(2.6)
    out = np.zeros(len(t))
    for _ in range(95):
        a, n = int(rng.uniform(0, 2.4)*SR), int(0.05*SR)
        s = t[:n]
        out[a:a+n] += noise(s, rng.uniform(700, 1300), rng.uniform(2400, 4500), rng)*np.exp(-s*110)*rng.uniform(0.3, 1)
    return out*swell(t, 0.15, 0.6)*0.6


def laugh(rng):
    t = axis(1.7)
    out = np.zeros(len(t))
    for start, pitch in ((0, 185), (0.13, 270), (0.3, 150)):
        for i in range(7):
            s = axis(0.12)
            ha = vowel(buzz(np.full(len(s), pitch*(1.12-0.04*i))))*0.5+noise(s, 700, 3500, rng)*0.2
            a = int((start+i*0.18)*SR)
            out[a:a+len(s)] += (ha*np.sin(np.pi*s/s[-1])*(1-i*0.09))[:len(out)-a]
    return out*0.45


def cheer(rng):
    t = axis(2.4)
    voices = sum(vowel(buzz(f*(1+0.18*np.sin(np.pi*t/t[-1])+0.01*np.sin(TAU*rng.uniform(4, 7)*t)), 14)) for f in rng.uniform(170, 420, 9))
    whistle = np.sin(glide(1900+900*np.sin(np.pi*np.clip((t-0.4)/0.6, 0, 1))))*swell(np.clip(t-0.4, 0, 0.6), 0.05, 0.1)
    return np.tanh(voices*0.13+noise(t, 600, 3200, rng)*0.4+whistle*0.1)*swell(t, 0.2, 1.1)*0.7


def yawn(rng):
    t = axis(1.35)
    return (vowel(buzz(150+90*np.sin(np.pi*(t/t[-1])**0.6)))*0.5+noise(t, 400, 2200, rng)*0.2)*swell(t, 0.3, 0.6)


def iron_thud(rng):
    """A cannonball hitting a stone floor."""
    t = axis(1.9)
    boom = np.sin(glide(36+90*np.exp(-t*26)))*np.exp(-t*4)*1.5
    iron = sum(np.sin(TAU*f*rng.uniform(0.98, 1.02)*t)*np.exp(-t*d)*g for f, d, g in
               ((118, 3, 0.7), (187, 3.4, 0.55), (311, 4.2, 0.45), (523, 5.5, 0.35), (874, 8, 0.25), (1490, 13, 0.18)))
    rubble = noise(t, 150, 2600, rng)*(np.exp(-t*45)*2+np.exp(-t*7)*0.22)
    return np.tanh((boom+iron+rubble)*1.5)*swell(t, 0.001, 0.4)*0.95


def step(rng):
    t = axis(0.22)
    return (np.sin(glide(70+60*np.exp(-t*50)))*np.exp(-t*26)+noise(t, 250, 1800, rng)*np.exp(-t*55)*0.7)*0.6


SOUNDS = {
    **{f"oompah_{k}": lambda rng, bar=i: oompah(bar) for i, k in enumerate("abcd")},
    "applause": applause, "laugh": laugh, "cheer": cheer, "yawn": yawn, "iron_thud": iron_thud, "step": step,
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
