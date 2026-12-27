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


def phone_buzz(rng):
    """A phone vibrating twice on a hard surface."""
    t = axis(0.95)
    on = np.clip(np.minimum(t % 0.5, 0.36-t % 0.5)/0.02, 0, 1)
    return np.tanh((buzz(np.full(len(t), 155.0), 12)+noise(t, 900, 3000, rng)*0.35)*(0.75+0.25*np.sin(TAU*31*t)))*on*0.6


def growl(rng, seconds=1.7):
    """A big throat behind a door. Pitched high enough to be heard on a phone."""
    t = axis(seconds)
    flutter = 0.55+0.45*np.sin(glide(23+7*np.sin(TAU*1.3*t)))
    throat = buzz(62+26*np.sin(np.pi*t/t[-1])+5*np.sin(TAU*7*t), 40)
    voice = vowel(throat, ((290, 90), (640, 130), (1250, 260)))*1.6+throat*0.25+noise(t, 150, 1500, rng)*0.7
    return np.tanh(voice*flutter*1.5)*swell(t, 0.12, 0.5)*0.75


def growl_tiny(rng):
    """The same growl out of a very small speaker."""
    x = signal.sosfilt(signal.butter(4, [900, 3800], "band", fs=SR, output="sos"), growl(rng, 1.0))
    return np.tanh(x*9)*0.2


def rattle(rng):
    t = axis(1.1)
    out, at = np.zeros(len(t)), 0.0
    while at < 0.95:
        a = int(at*SR)
        s = t[:len(t)-a]
        out[a:] += (np.sin(TAU*rng.uniform(150, 230)*s)*np.exp(-s*38)+noise(s, 900, 4200, rng)*np.exp(-s*75)*0.8)*rng.uniform(0.4, 1)
        at += rng.uniform(0.05, 0.1)
    return np.tanh(out)*swell(t, 0.01, 0.15)*0.6


def sweep(rng):
    t = axis(0.2)
    return noise(t, 1800, 7500, rng)*np.sin(np.pi*t/t[-1])**1.5*0.5


def tape(rng):
    t = axis(0.55)
    grip = 0.45+0.55*np.abs(signal.sawtooth(glide(70+130*t/t[-1])))
    return noise(t, 1300, 8500, rng)*grip*(0.5+0.5*t/t[-1])*swell(t, 0.02, 0.02)*0.6


def lamp_on(rng):
    """A big stage light being switched on."""
    t = axis(0.5)
    snap = noise(t, 1800, 9000, rng)*np.exp(-t*140)*1.6+np.sin(TAU*1450*t)*np.exp(-t*70)*0.5
    return np.tanh(snap+np.sin(glide(75+110*np.exp(-t*45)))*np.exp(-t*16)*0.9+np.sin(TAU*100*t)*np.exp(-t*7)*0.12)*0.75


def snare_roll(rng, seconds=2.7):
    """Circus drumroll that gets louder and stops on a hit."""
    t = axis(seconds)
    out, at = np.zeros(len(t)), 0.0
    while at < seconds-0.3:
        a = int(at*SR)
        s = axis(0.09)[:len(t)-a]
        out[a:a+len(s)] += (noise(s, 1500, 8500, rng)*np.exp(-s*48)+np.sin(TAU*195*s)*np.exp(-s*55)*0.6)*rng.uniform(0.7, 1)*(0.35+0.65*at/seconds)
        at += 0.045
    a = int((seconds-0.28)*SR)
    s = t[:len(t)-a]
    out[a:] += (noise(s, 900, 9000, rng)*np.exp(-s*18)+np.sin(glide(60+90*np.exp(-s*30)))*np.exp(-s*12))*1.3
    return np.tanh(out)*0.5


def crowd_muffled(rng):
    """The same applause with his head under water."""
    x = applause(rng)[:len(cheer(rng))]+cheer(rng)*0.8
    x = signal.sosfilt(signal.butter(4, 420, fs=SR, output="sos"), x)[int(0.2*SR):int(1.7*SR)]
    return np.tanh(x*9)*swell(axis(1.5)[:len(x)], 0.12, 0.06)*0.6


def crowd_echo(rng):
    """Applause remembered in an empty hall."""
    x = signal.sosfilt(signal.butter(2, [350, 1700], "band", fs=SR, output="sos"), applause(rng))
    tail = noise(axis(1.4), 300, 2500, rng)*np.exp(-axis(1.4)*4)
    x = signal.fftconvolve(x, tail)[:int(2.6*SR)]
    return x/np.max(np.abs(x))*np.linspace(1, 0, len(x))**1.5*0.5


def clock_tick(rng):
    t = axis(0.3)
    return (np.sin(TAU*2300*t)*np.exp(-t*130)+np.sin(TAU*880*t)*np.exp(-t*48)*0.8+noise(t, 2500, 9000, rng)*np.exp(-t*260))*0.65


def hum(rng):
    """Low and tense. The upper partials keep it audible on a phone."""
    t = axis(3.9)
    return sum(np.sin(TAU*f*t)*g for f, g in ((55, 0.6), (58.3, 0.45), (110, 0.4), (116.5, 0.35), (220, 0.12), (233, 0.1)))*swell(t, 0.8, 0.12)*0.3


def frantic_strings(rng):
    """Repeated minor figure, faster and higher until it runs out of air. 4.9 s."""
    out, at, i = np.zeros(int(4.9*SR)), 0.0, 0
    while at < 4.75:
        gap = 0.15-0.075*at/4.9
        s = axis(gap*0.95)
        f = 220*2**(((0, 3, 7, 8, 7, 3, 2, 3)[i % 8]+(i//8) % 7)/12)
        note = sum(buzz(np.full(len(s), f*k), 14)*g for k, g in ((1, 1), (1.006, 0.8), (0.5, 0.7), (2.003, 0.3)))
        a = int(at*SR)
        out[a:a+len(s)] += (note*swell(s, 0.012, 0.03)*(1.25-0.5*s/s[-1])*(1.3 if i % 4 == 0 else 1))[:len(out)-a]
        at, i = at+gap, i+1
    return np.tanh(signal.sosfilt(signal.butter(2, [160, 4200], "band", fs=SR, output="sos"), out)*0.32)*0.55


def fire_breath(rng):
    t = axis(1.35)
    roar = noise(t, 90, 900, rng)*1.5+noise(t, 900, 5000, rng)*0.55*(0.7+0.3*np.sin(TAU*17*t))
    return np.tanh(roar)*np.clip(t/0.07, 0, 1)*np.exp(-np.maximum(t-0.75, 0)*5)*swell(t, 0.01, 0.1)*0.85


def boing(rng):
    t = axis(0.85)
    phase = glide(210+120*t+70*np.sin(TAU*(15-6*t)*t)*np.exp(-t*2))
    return (np.sin(phase)+0.45*np.sin(2*phase)+0.25*np.sin(3*phase))*np.exp(-t*3.6)*swell(t, 0.004, 0.1)*0.5


def cymbal_swell(rng):
    t = axis(1.7)
    return (noise(t, 3500, 13000, rng)+noise(t, 700, 3000, rng)*0.35)*np.where(t < 1.1, (t/1.1)**2.4, np.exp(-(t-1.1)*4))*swell(t, 0.01, 0.1)*0.55


def halo(rng):
    """Heavenly chord that is switched off, not faded."""
    t = axis(1.95)
    voices = sum(buzz(f*(1+0.005*np.sin(TAU*(4.6+i*0.21)*t+i)), 12) for i, f in enumerate((261.6, 329.6, 392, 523.3, 659.3)))
    return np.tanh((vowel(voices)*0.45+voices*0.06)*0.6)*swell(t, 0.45, 0.015)*0.75


def heartbeat(rng):
    """Thump-thump, with the empty hall answering."""
    dry = np.zeros(int(1.0*SR))
    for at, g in ((0, 1), (0.2, 0.75)):
        s = axis(0.22)
        a = int(at*SR)
        dry[a:a+len(s)] += (np.sin(glide(62+75*np.exp(-s*38)))*np.exp(-s*17)+noise(s, 120, 600, rng)*np.exp(-s*50)*0.6)*g
    out = dry.copy()
    for delay, g in ((0.13, 0.32), (0.29, 0.18), (0.43, 0.09)):
        a = int(delay*SR)
        out[a:] += dry[:-a]*g
    return np.tanh(out*1.8)*swell(axis(1.0), 0.002, 0.15)*0.9


def cricket(rng):
    t = axis(0.6)
    chirp = sum(np.where((t > a) & (t < a+0.045), np.sin(np.pi*(t-a)/0.045)**2, 0) for a in (0.02, 0.085, 0.15, 0.215))
    return (np.sin(TAU*4350*t)+0.3*np.sin(TAU*8700*t))*chirp*(0.7+0.3*np.sin(TAU*140*t))*0.4


def thud_soft(rng):
    t = axis(0.5)
    return (np.sin(glide(58+60*np.exp(-t*32)))*np.exp(-t*11)+noise(t, 100, 700, rng)*np.exp(-t*35)*0.7)*0.8


def step_echo(rng):
    dry, out = step(rng), np.zeros(int(0.95*SR))
    for delay, g in ((0, 1), (0.11, 0.3), (0.23, 0.2), (0.37, 0.12), (0.52, 0.06)):
        a = int(delay*SR)
        out[a:a+len(dry)] += dry*g
    return out


def piano(freq):
    """One soft key, left to ring."""
    t = axis(3.0)
    tone = sum(np.sin(TAU*freq*k*np.sqrt(1+0.0004*k*k)*t)*np.exp(-t*(1.1+0.55*k))*g for k, g in ((1, 1), (2, 0.5), (3, 0.24), (4, 0.12), (5, 0.06)))
    return tone*swell(t, 0.005, 0.5)*0.55


def empty_hall(rng):
    """Hollow wind."""
    t = axis(5.2)
    gust = 0.6+0.4*np.sin(TAU*0.33*t-0.8)
    low = noise(t, 180, 620, rng)
    return (low*0.8+signal.lfilter(*signal.iirpeak(540, 9, fs=SR), low)*0.7)*gust*swell(t, 0.9, 0.9)*0.35


def battery_hum(rng):
    """A full battery: steady major chord, felt more than heard."""
    t = axis(3.4)
    return sum(np.sin(TAU*f*t)*g for f, g in ((110, 0.6), (110.5, 0.4), (164.8, 0.3), (220, 0.3), (277.2, 0.12), (440, 0.05)))*swell(t, 0.25, 0.6)*0.32


def battery_beep(rng, seconds=0.13, freq=1050):
    """Low-battery warning."""
    t = axis(seconds)
    return (np.sin(TAU*freq*t)+0.3*np.sin(3*TAU*freq*t))*swell(t, 0.006, 0.03)*0.32


def plug_in(rng):
    """Prongs scrape in, then the plug seats."""
    t = axis(0.3)
    late = np.maximum(t-0.05, 0)
    seat = (noise(t, 1600, 9000, rng)*np.exp(-late*150)*1.5+np.sin(TAU*1250*t)*np.exp(-late*60)*0.5+np.sin(TAU*170*t)*np.exp(-late*28)*0.9)*(t >= 0.05)
    return np.tanh(noise(t, 2500, 7000, rng)*(t < 0.05)*0.3+seat)*swell(t, 0.002, 0.05)*0.85


def charge(rng):
    """Energy pouring through a cable, rising for 3.6 s."""
    t = axis(3.6)
    k = t/t[-1]
    tone = buzz(130*2**(2*k), 12)*(0.6+0.4*np.sin(glide(7+13*k)))
    return np.tanh(tone*0.4+noise(t, 500, 4500, rng)*0.3*k)*(0.35+0.65*k)*swell(t, 0.25, 0.08)*0.5


def power_down(rng):
    t = axis(1.9)
    f = 42+330*np.exp(-t*1.9)
    x = signal.sosfilt(signal.butter(2, 1500, fs=SR, output="sos"), buzz(f, 14)+buzz(f*1.008, 14))
    return np.tanh(x*0.6)*swell(t, 0.02, 1.0)*0.7


def drag(rng):
    """One tired foot pulled over the floor."""
    t = axis(0.5)
    return noise(t, 250, 2200, rng)*(0.7+0.3*np.sin(TAU*23*t))*np.sin(np.pi*t/t[-1])**0.8*0.5


def pat(rng):
    t = axis(0.14)
    return (noise(t, 300, 2400, rng)*np.exp(-t*60)+np.sin(glide(150+90*np.exp(-t*60)))*np.exp(-t*34)*0.8)*swell(t, 0.002, 0.03)*0.7


def piano_warm(rng):
    """Soft rolled F major 9."""
    out = np.zeros(int(4.0*SR))
    for i, f in enumerate((174.6, 261.6, 329.6, 392.0, 440.0)):
        a, note = int(i*0.07*SR), piano(f)
        out[a:a+len(note)] += note*(0.75 if i else 1)
    return np.tanh(out*0.7)*np.clip(axis(4.0)/0.05, 0, 1)*0.75


def pluck(freq, seconds, bright=1.0):
    t = axis(seconds)
    return sum(np.sin(TAU*freq*k*t)*np.exp(-t*(3+2.2*k/bright))/k for k in range(1, 9))*swell(t, 0.002, 0.03)


def ukulele(rng):
    """Cheerful plucked tune for a 0.6 s walking pace. 12.4 s, fading over the last one."""
    out = np.zeros(int(12.4*SR))
    chords = ((262, 330, 392), (196, 247, 392), (220, 262, 330), (175, 262, 349))
    tune = (659, None, 784, 659, 523, None, 587, 659, 587, None, 494, 587, 784, None, 587, None,
            523, None, 659, 523, 880, None, 784, 659, 698, None, 659, 587, 523, None, None, None)

    def put(at, tone, gain):
        a = int(at*SR)
        if a < len(out):
            out[a:a+len(tone)] += tone[:len(out)-a]*gain

    for i in range(83):
        at, chord = i*0.15, chords[(i//8) % 4]
        if i % 4 == 0:
            put(at, pluck(chord[i//4 % 2]/2, 0.5), 0.5)
        if i % 4 == 2:
            for k, f in enumerate(chord):
                put(at+k*0.012, pluck(f, 0.22), 0.2)
        if tune[i % 32]:
            put(at, pluck(tune[i % 32], 0.5, 1.4), 0.4)
    return out*swell(axis(12.4)[:len(out)], 0.005, 1.0)*0.5


def stomp(rng):
    """A step far too heavy for the floor: thud, then the crack running through it."""
    t = axis(0.6)
    thud = np.sin(glide(46+120*np.exp(-t*30)))*np.exp(-t*8)*1.6+np.sin(glide(92+150*np.exp(-t*34)))*np.exp(-t*13)*0.8
    out = thud+noise(t, 120, 900, rng)*np.exp(-t*40)*0.9
    for at in (0.1, 0.13, 0.155, 0.2, 0.26):
        a = int((at+rng.uniform(0, 0.012))*SR)
        s = t[:len(t)-a]
        out[a:] += noise(s, 1100, 8000, rng)*np.exp(-s*95)*rng.uniform(0.7, 1.7)
    return np.tanh(out*1.3)*swell(t, 0.001, 0.15)*0.85


def harp(rng):
    out = np.zeros(int(3.6*SR))
    for i, n in enumerate((0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24, 21, 19, 16, 14, 12)):
        tone, a = pluck(392*2**(n/12), 1.5, 0.8), int(0.125*i*SR)
        out[a:a+len(tone)] += tone*(0.5+0.5*np.sin(np.pi*(i+1)/17))
    return out*0.22


def tink(rng):
    t = axis(0.9)
    return (np.sin(TAU*3136*t)*np.exp(-t*7)+np.sin(TAU*7900*t)*np.exp(-t*16)*0.35)*swell(t, 0.001, 0.2)*0.35


def kaboom(rng):
    t = axis(2.8)
    boom = np.sin(glide(32+130*np.exp(-t*9)))*np.exp(-t*2)*2+np.sin(glide(70+190*np.exp(-t*12)))*np.exp(-t*4)
    blast = noise(t, 60, 700, rng)*np.exp(-t*2.2)*2.2+noise(t, 700, 7000, rng)*np.exp(-t*6)*1.8
    return np.tanh((boom+blast)*1.6)*swell(t, 0.002, 0.9)*0.98


def sob(rng):
    """Shaky breath in, then four small ones out."""
    t = axis(1.75)
    out = noise(t, 900, 3800, rng)*np.where(t < 0.42, np.sin(np.pi*np.clip(t/0.42, 0, 1))*(0.6+0.4*np.sin(TAU*13*t)), 0)*0.35
    for i, at in enumerate((0.5, 0.74, 0.98, 1.24)):
        s = axis(0.2+0.06*i)
        voice = vowel(buzz((330-26*i)*(1-0.22*s/s[-1])+7*np.sin(TAU*11*s), 14), ((520, 100), (1150, 140), (2500, 200)))
        a = int(at*SR)
        out[a:a+len(s)] += ((voice*0.5+noise(s, 600, 3000, rng)*0.16)*np.sin(np.pi*s/s[-1])*(1-0.15*i))[:len(out)-a]
    return out*swell(t, 0.02, 0.1)*0.75


def piano_swell(rng):
    """Low minor chord struck three times, each louder."""
    out = np.zeros(int(6.4*SR))
    for at, gain, notes in ((0, 0.35, (110, 164.8, 261.6)), (1.5, 0.55, (87.3, 174.6, 261.6, 329.6)), (3.0, 0.9, (110, 164.8, 220, 261.6, 493.9))):
        for i, f in enumerate(notes):
            tone, a = piano(f), int((at+i*0.03)*SR)
            out[a:a+len(tone)] += tone*gain
    return np.tanh(out*0.7)*0.75


def tension(rng):
    """One very high string, creeping up."""
    t = axis(3.9)
    f = 1560*2**(t/t[-1]*2/12)*(1+0.004*np.sin(TAU*6.5*t))
    return (buzz(f, 6)+buzz(f*1.059, 6)*0.6)*(0.7+0.3*np.sin(TAU*13*t))*swell(t, 0.5, 0.06)*np.linspace(0.35, 1, len(t))*0.13


def boo(rng):
    """A stadium that has made up its mind."""
    t = axis(2.0)
    ooh = ((320, 70), (780, 100), (2300, 200))
    voices = sum(vowel(buzz(f*(1.08-0.16*t/t[-1]+0.012*np.sin(TAU*rng.uniform(3, 6)*t+i)), 16), ooh) for i, f in enumerate(rng.uniform(110, 260, 14)))
    return np.tanh(voices*0.16+noise(t, 250, 1400, rng)*0.3)*swell(t, 0.15, 0.5)*0.75


def rocket(rng):
    t = axis(1.9)
    roar = noise(t, 70, 1100, rng)*1.6*(0.75+0.25*np.sin(TAU*27*t))+noise(t, 1200, 6000, rng)*0.4
    return np.tanh(roar+np.sin(glide(180+900*(t/t[-1])**2))*0.35)*swell(t, 0.06, 0.8)*0.75


def beep(rng):
    t = axis(0.09)
    return np.tanh(np.sin(TAU*1180*t)*2.5)*swell(t, 0.003, 0.015)*0.3


def ding(rng):
    t = axis(1.5)
    return sum(np.sin(TAU*f*t)*np.exp(-t*d)*g for f, d, g in ((1568, 3.2, 1), (3136, 6, 0.4), (4720, 11, 0.2)))*swell(t, 0.002, 0.2)*0.5


def zip_away(rng):
    t = axis(0.32)
    k = t/t[-1]
    return (np.sin(glide(350+2600*k**1.6))*0.6+noise(t, 1500, 8000, rng)*0.6)*np.sin(np.pi*k**0.7)*0.55


def deflate(rng):
    """A whole evening of stress leaving through one mouth."""
    t = axis(2.1)
    voice = vowel(buzz(230*np.exp(-t*0.55)+7*np.sin(TAU*5*t), 20))
    return np.tanh(voice*0.75+noise(t, 400, 2800, rng)*0.4)*swell(t, 0.1, 1.3)*0.75


def campfire(rng):
    """Low rumble and dry crackles. 4.2 s, soft at both ends so scenes can overlap."""
    t = axis(4.2)
    snaps = (rng.random(len(t)) < 0.0004)*rng.uniform(0.4, 2.4, len(t))
    crackle = signal.sosfilt(signal.butter(2, [900, 9000], "band", fs=SR, output="sos"), signal.lfilter([1], [1, -0.95], snaps))
    return np.tanh(noise(t, 90, 520, rng)*0.45+noise(t, 2000, 7000, rng)*0.06+crackle*1.1)*swell(t, 0.25, 0.35)*0.6


def laugh_warm(rng):
    """Friends laughing on the far side of a fire."""
    x = np.zeros(int(3.6*SR))
    for at, g in ((0, 1), (0.9, 0.7), (1.7, 0.9)):
        one, a = laugh(rng), int(at*SR)
        x[a:a+len(one)] += one[:len(x)-a]*g
    return signal.sosfilt(signal.butter(2, 1300, fs=SR, output="sos"), x)*0.9


def guitar(notes, rng, strum=0.045):
    """Plucked nylon strings (Karplus-Strong), rung one after the other."""
    out = np.zeros(int(3.6*SR))
    for i, freq in enumerate(notes):
        n, a = int(SR/freq), int(i*strum*SR)
        burst = np.zeros(len(out)-a)
        burst[:n] = signal.lfilter([0.4], [1, -0.6], rng.uniform(-1, 1, n))
        loop = np.zeros(n+2)
        loop[0], loop[n], loop[n+1] = 1, -0.4985, -0.4985
        out[a:] += signal.lfilter([1], loop, burst)
    return out/np.max(np.abs(out))*swell(axis(3.6), 0.003, 0.8)*0.6


def twigs(rng):
    """Dry sticks grabbed and dropped on a pile."""
    t = axis(0.42)
    out = noise(t, 1800, 7000, rng)*np.sin(np.pi*t/t[-1])**2*0.25
    for _ in range(7):
        s = axis(0.05)
        a = int(rng.uniform(0.02, 0.35)*SR)
        out[a:a+len(s)] += (np.sin(TAU*rng.uniform(500, 1500)*s)+noise(s, 1200, 6000, rng))*np.exp(-s*95)*rng.uniform(0.3, 0.9)
    return np.tanh(out)*0.6


def huff(rng):
    t = axis(0.42)
    return noise(t, 500, 3200, rng)*np.sin(np.pi*(t/t[-1])**0.6)**1.4*0.85


def cough(rng):
    out = np.zeros(int(0.5*SR))
    for at, g in ((0, 1), (0.2, 0.65)):
        s = axis(0.17)
        a = int(at*SR)
        out[a:a+len(s)] += (vowel(buzz(175-300*s))*0.5+noise(s, 500, 3400, rng)*1.1)*np.exp(-s*20)*swell(s, 0.008, 0.04)*g
    return np.tanh(out)*0.75


def fizzle(rng):
    """The last flame going out."""
    t = axis(1.3)
    return (noise(t, 4200, 11000, rng)*0.8+np.sin(glide(3400-1500*t/t[-1]+60*np.sin(TAU*21*t)))*0.09)*np.exp(-t*2.6)*swell(t, 0.02, 0.4)*0.7


def warm_hum(rng):
    """Open major chord that grows out of nothing. The upper partials keep it audible on a phone."""
    t = axis(5.4)
    tones = ((110, 0.6), (165, 0.45), (220, 0.5), (277.2, 0.28), (330, 0.3), (440, 0.16), (660, 0.05))
    return sum(np.sin(TAU*f*t+0.4*np.sin(TAU*(0.6+0.1*i)*t))*g for i, (f, g) in enumerate(tones))*swell(t, 1.8, 2)*0.24


def metal_whoosh(rng):
    """A heavy metal thing falling past the ear. 0.55 s, loudest at the end."""
    t = axis(0.55)
    k = t/t[-1]
    ring = sum(np.sin(glide(f*(1.5-0.6*k)))*g for f, g in ((410, 0.5), (667, 0.4), (1130, 0.3), (1870, 0.2)))
    air = noise(t, 500, 2600, rng)*(1-k)+noise(t, 1800, 8000, rng)*k
    return np.tanh((ring*0.5+air*1.3)*k**1.6*1.6)*swell(t, 0.02, 0.03)*0.7


def metal_scrape(rng):
    """Metal dragged a short way over something hard."""
    t = axis(0.42)
    grit = noise(t, 1400, 7000, rng)*(0.55+0.45*np.sign(np.sin(glide(60+50*t/t[-1]))))
    ring = sum(np.sin(TAU*f*t+2*np.sin(TAU*31*t))*g for f, g in ((930, 0.3), (1710, 0.25), (2890, 0.2)))
    return np.tanh((grit+ring)*1.3)*swell(t, 0.04, 0.16)*0.4


def ovation(rng, seconds):
    """Full-size applause that stops dead instead of fading."""
    t = axis(seconds)
    out = np.zeros(len(t))
    s = axis(0.05)
    for _ in range(int(seconds*70)):
        a = int(rng.uniform(0, seconds-0.06)*SR)
        out[a:a+len(s)] += noise(s, rng.uniform(700, 1300), rng.uniform(2400, 4500), rng)*np.exp(-s*110)*rng.uniform(0.3, 1)
    return out*swell(t, 0.05, 0.004)*0.6


def clap_machine(rng):
    """A hundred hands clapping in step, faster and faster. 1.1 s."""
    out, at, gap = np.zeros(int(1.1*SR)), 0.0, 0.15
    s = axis(0.05)
    while at < 1.04:
        a = int(at*SR)
        out[a:a+len(s)] += ((noise(s, 800, 4200, rng)*1.6+np.sin(TAU*210*s)*0.5)*np.exp(-s*95))[:len(out)-a]
        at, gap = at+gap, max(0.032, gap*0.86)
    return np.tanh(out*1.3)*0.7


def winch(rng):
    """A platform being cranked upwards. 1.2 s."""
    t = axis(1.2)
    k = t/t[-1]
    motor = signal.sosfilt(signal.butter(2, [120, 2400], "band", fs=SR, output="sos"), buzz(75+150*k, 20))
    ratchet = noise(t, 1200, 6000, rng)*np.exp(-((np.cumsum(9+16*k)/SR) % 1)*14)
    return np.tanh(motor*0.7+ratchet*1.2)*swell(t, 0.06, 0.05)*0.5


def heart_race(rng):
    """Three fast heartbeats that stop dead. 0.9 s."""
    beat = heartbeat(rng)[:int(0.3*SR)]
    return np.tile(beat*swell(axis(0.3), 0.002, 0.02), 3)


def coaster(rng):
    """Wheels clacking over track joints, faster and faster. 1.6 s."""
    t = axis(1.6)
    k = t/t[-1]
    clack = (noise(t, 900, 5000, rng)*1.3+np.sin(TAU*340*t)*0.5)*np.exp(-((np.cumsum(9+15*k)/SR) % 1)*9)
    return np.tanh(clack+noise(t, 90, 500, rng)*0.8+noise(t, 1500, 7000, rng)*0.35*k)*swell(t, 0.05, 0.08)*0.55


def brass(notes):
    """Overconfident little trumpets. notes: [(start, seconds, freqs)]."""
    out = np.zeros(int(max(a+n for a, n, _ in notes)*SR)+1)
    for start, seconds, freqs in notes:
        t = axis(seconds)
        a = int(start*SR)
        tone = sum(buzz(f*(1+0.006*np.sin(TAU*5.5*t)*np.clip(t*4, 0, 1)), 14) for f in freqs)/len(freqs)**0.6
        out[a:a+len(t)] += signal.sosfilt(signal.butter(2, [250, 4200], "band", fs=SR, output="sos"), tone)*swell(t, 0.02, 0.05)
    return np.tanh(out*0.9)*0.5


def bonk(rng):
    """Hammer meets foot, in a cartoon."""
    t = axis(0.35)
    return (np.sin(glide(330+260*np.exp(-t*30)))*np.exp(-t*14)+np.sin(TAU*905*t)*np.exp(-t*26)*0.5+noise(t, 300, 3000, rng)*np.exp(-t*110)*0.6)*0.7


def soil(rng):
    """Dry earth trickling into a pot. 0.7 s."""
    t = axis(0.7)
    grains = signal.lfilter([1], [1, -0.8], (rng.random(len(t)) < 0.006)*rng.uniform(0.3, 1.2, len(t)))
    return (grains*0.5+noise(t, 900, 4500, rng)*0.22)*swell(t, 0.08, 0.3)*0.7


SOUNDS = {
    "coaster": coaster, "bonk": bonk, "soil": soil,
    "tada": lambda rng: brass([(0, 0.12, (392, 523.3)), (0.15, 0.66, (523.3, 659.3, 784))]),
    "trumpet_up": lambda rng: brass([(0, 0.1, (523.3,)), (0.12, 0.1, (659.3,)), (0.24, 0.1, (784,)), (0.36, 0.35, (1046.5, 784))]),
    "heart_race": heart_race,
    "metal_whoosh": metal_whoosh, "metal_whoosh_up": lambda rng: metal_whoosh(rng)[::-1], "metal_scrape": metal_scrape, "clap_machine": clap_machine, "winch": winch,
    **{f"ovation_{k}": lambda rng, n=n: ovation(rng, n) for k, n in (("short", 2.2), ("mid", 3.4))},
    "campfire": campfire, "laugh_warm": laugh_warm, "twigs": twigs, "huff": huff, "cough": cough, "fizzle": fizzle, "warm_hum": warm_hum,
    "guitar": lambda rng: guitar((110, 164.8, 220, 277.2, 329.6), rng), "guitar_two": lambda rng: guitar((164.8, 277.2), rng, 0.3),
    "guitar_one": lambda rng: guitar((277.2,), rng),
    "tension": tension, "boo": boo, "rocket": rocket, "beep": beep, "ding": ding, "zip": zip_away, "deflate": deflate,
    "snare_long": lambda rng: snare_roll(rng, 4.4),
    "ukulele": ukulele, "stomp": stomp, "harp": harp, "tink": tink, "kaboom": kaboom, "sob": sob, "piano_swell": piano_swell,
    "battery_hum": battery_hum, "battery_beep": battery_beep, "beep_dying": lambda rng: battery_beep(rng, 0.5, 780), "plug_in": plug_in, "charge": charge,
    "power_down": power_down, "drag": drag, "pat": pat, "piano_warm": piano_warm,
    "lamp_on": lamp_on, "snare_roll": snare_roll, "drumroll": lambda rng: snare_roll(rng, 1.7), "crowd_muffled": crowd_muffled,
    "crowd_echo": crowd_echo, "clock_tick": clock_tick, "hum": hum, "frantic_strings": frantic_strings, "fire_breath": fire_breath,
    "boing": boing, "cymbal_swell": cymbal_swell, "halo": halo, "heartbeat": heartbeat, "cricket": cricket, "thud_soft": thud_soft,
    "step_echo": step_echo, "piano": lambda rng: piano(329.6), "piano_low": lambda rng: piano(220.0), "empty_hall": empty_hall,
    "growl": growl, "growl_tiny": growl_tiny, "rattle": rattle, "sweep": sweep, "tape": tape,
    "phone_buzz": phone_buzz,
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
