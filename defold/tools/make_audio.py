"""Render the original interface, world effects and ambience (NumPy, SciPy, FFmpeg)."""

import os
from pathlib import Path
import subprocess
import tempfile
import wave

import numpy as np
from scipy.signal import butter, sosfilt

OUT = Path(__file__).resolve().parents[1] / "audio"
RATE = 44100
TAU = 2 * np.pi
FFMPEG = os.environ.get("LATUNNAYA_FFMPEG", "ffmpeg")
# These committed battle sounds come from the 0.26.0 bank.
WEAPONS = ("acid", "coil", "disk", "flame", "pendulum", "rail", "rivet", "steam")
CUES = dict.fromkeys(WEAPONS, False)


def timeline(seconds, rate=RATE):
    return np.arange(round(seconds * rate)) / rate


def noise(t, rng, low, high):
    rate = 1 / (t[1] - t[0])
    band = butter(2, [low, high], btype="bandpass", fs=rate, output="sos")
    return sosfilt(band, rng.standard_normal(t.size))


def envelope(t, attack, decay):
    return (1 - np.exp(-t / attack)) * np.exp(-t / decay)


def ring(t, hz, decay, modes):
    return sum(
        strength * np.sin(TAU * hz * ratio * t) * envelope(t, .0018, decay / ratio**.85)
        for ratio, strength in modes
    )


BRASS = ((1, 1), (1.49, .44), (2.07, .30), (2.98, .18), (4.24, .08))
GLASS = ((1, 1), (2.01, .27), (2.73, .21), (4.13, .09))
WOOD = ((1, 1), (1.71, .39), (2.64, .12))


def strike(t, rng, hz, decay, modes=BRASS):
    grit = noise(t, rng, 680, 3900) * envelope(t, .0006, .013)
    return ring(t, hz, decay, modes) + .42 * grit


def air(t, rng, low, high, attack, decay):
    return noise(t, rng, low, high) * envelope(t, attack, decay)


def sweep(t, start, end, seconds):
    return np.sin(TAU * (start * t + (end - start) * t**2 / (2 * seconds)))


def place(result, rate, offset, samples, gain=1):
    start = round(offset * rate)
    length = min(result.shape[0] - start, samples.shape[0])
    if length > 0:
        result[start:start + length] += gain * samples[:length]


def write_pcm(path, samples, rate, peak, rms_limit):
    samples = samples - np.mean(samples, axis=0)
    scale = min(peak / np.max(np.abs(samples)), rms_limit / np.sqrt(np.mean(samples**2)))
    raw = np.round(samples * scale * 32767).astype("<i2")
    with wave.open(str(path), "wb") as writer:
        writer.setparams((1 if samples.ndim == 1 else 2, 2, rate, 0, "NONE", ""))
        writer.writeframes(raw.tobytes())


def render_cue(name, seconds, taps=(), notes=(), texture=None):
    rng = np.random.default_rng(sum((i + 1) * ord(c) for i, c in enumerate(name)))
    t = timeline(seconds)
    result = np.zeros(t.size)
    for offset, hz, gain, decay in taps:
        place(result, RATE, offset, strike(t, rng, hz, decay, WOOD if hz < 270 else BRASS), gain)
    for offset, hz, gain, decay in notes:
        place(result, RATE, offset, ring(t, hz, decay, GLASS), gain)
    if texture:
        result += texture(t, rng)
    # A few quiet early reflections give mechanical sounds depth without a long tail.
    dry = result.copy()
    for offset, gain in ((.013, .087), (.028, .054), (.043, .032)):
        place(result, RATE, offset, dry, gain)
    fade = min(round(.042 * RATE), t.size // 4)
    result[-fade:] *= .5 + .5 * np.cos(np.linspace(0, np.pi, fade))
    write_pcm(OUT / f"{name}.wav", result, RATE, .76, .18)
    CUES[name] = False


def render_effects():
    render_cue("ui", .085, taps=((0, 515, 1, .012), (.023, 330, .30, .008)))
    render_cue("confirm", .20, taps=((0, 310, .92, .023), (.042, 414, .55, .034)),
               notes=((.050, 622, .30, .048),))
    render_cue("panel_open", .22, taps=((.062, 340, .49, .035),),
               texture=lambda t, r: 2.4 * air(t, r, 420, 2050, .019, .048))
    render_cue("panel_close", .18, taps=((.044, 230, .67, .025), (.060, 390, .17, .020)),
               texture=lambda t, r: 1.4 * air(t, r, 310, 1500, .011, .029))
    render_cue("xp", .126, notes=((0, 930, 1, .026), (.017, 1244.5, .42, .031)),
               taps=((0, 569, .24, .009),))
    render_cue("artifact", .51, taps=((0, 233, .71, .046),),
               notes=((.041, 466, .64, .093), (.096, 698.5, .49, .115), (.159, 932, .18, .105)))
    render_cue("repair", .37, taps=((0, 361, .42, .019), (.033, 276, .59, .029)),
               notes=((.081, 392, .35, .085), (.143, 587.3, .38, .084)),
               texture=lambda t, r: .75 * air(t, r, 550, 2300, .024, .080))
    render_cue("magnet", .48, notes=((.146, 622, .44, .075), (.21, 830.6, .34, .081)),
               texture=lambda t, r: .54 * sweep(t, 240, 1240, .26) * envelope(t, .042, .097)
               + .55 * air(t, r, 490, 2700, .029, .12))
    render_cue("chill", .59, notes=((.072, 558, .29, .07), (.17, 372, .36, .10)),
               texture=lambda t, r: 1.4 * air(t, r, 490, 2550, .052, .16))
    render_cue("chest_found", .48, taps=((0, 189, .79, .071), (.048, 302, .44, .048)),
               notes=((.085, 415.3, .48, .094), (.177, 554.4, .35, .10)))
    render_cue("latch", .29, taps=((0, 345, .68, .021), (.037, 501, .59, .026), (.098, 228, .91, .062)),
               texture=lambda t, r: .9 * air(t, r, 640, 4200, .009, .073))
    render_cue("reel", .071, taps=((0, 627, 1, .010), (.017, 425, .24, .009)))
    render_cue("reel_stop", .20, taps=((0, 241, 1, .048), (.031, 385, .63, .031)))
    render_cue("gate", 1.42, taps=((.070, 182, .35, .081), (.351, 215, .29, .060), (.88, 162, .30, .073)),
               texture=lambda t, r: (.44 * sweep(t, 105, 71, 1.42) + 1.9 * noise(t, r, 145, 1620))
               * np.sin(np.pi * t / 1.42)**1.4 * (.65 + .35 * np.sin(TAU * 17 * t)**2))
    render_cue("shut", .41, taps=((0, 147, 1, .095), (.049, 208, .44, .064), (.119, 345, .18, .033)))
    render_cue("coupling", .29, taps=((0, 172, .96, .042), (.038, 285, .59, .031), (.084, 394, .29, .046)))
    render_cue("hurt", .29, taps=((0, 175, .73, .063),),
               texture=lambda t, r: .70 * sweep(t, 237, 70, .19) * envelope(t, .006, .045)
               + .85 * air(t, r, 175, 1200, .003, .060))
    render_cue("impact", .17, taps=((0, 240, 1, .038),),
               texture=lambda t, r: .72 * air(t, r, 250, 1350, .002, .025))
    render_cue("dash_warn", .62, taps=((0, 430, .77, .065), (.168, 615, .47, .103)),
               texture=lambda t, r: .52 * sweep(t, 310, 730, .58) * envelope(t, .14, .22))
    render_cue("area_warn", .75, taps=((0, 315, .86, .078), (.189, 388, .68, .084), (.343, 473, .55, .090)))
    render_cue("vent_warn", .92, texture=lambda t, r: 1.2 * air(t, r, 920, 2720, .19, .41)
               + .30 * sweep(t, 563, 1036, .92) * envelope(t, .12, .31))
    render_cue("vent_burst", .66, taps=((0, 174, .75, .049),),
               texture=lambda t, r: 2.4 * air(t, r, 430, 3900, .022, .18))

    # The same rising fourth recurs in workshop confirmations and rewards.
    motifs = {
        "level": (.68, 207.7, ((.06, 1, 1), (.15, 4/3, .68), (.27, 2, .66))),
        "reward": (.73, 233.1, ((.04, 1, .9), (.13, 3/2, .76), (.24, 2, .64))),
        "evolution": (1.24, 207.7, ((.03, 1, .82), (.12, 4/3, .66), (.25, 3/2, .73),
                                   (.40, 2, .66), (.54, 8/3, .43))),
        "victory": (1.48, 207.7, ((.07, 1, .84), (.24, 4/3, .63), (.39, 3/2, .73),
                                 (.59, 2, .76), (.60, 3, .30))),
        "defeat": (1.04, 207.7, ((.06, 3/2, .82), (.24, 4/3, .67), (.43, 1, .69))),
    }
    for name, (seconds, root, phrase) in motifs.items():
        render_cue(name, seconds, taps=((0, root, .58, .085),),
                   notes=tuple((offset, root * ratio * 2, gain, .11 + offset * .19)
                               for offset, ratio, gain in phrase))

    for name, root, rhythm in (
        ("boss_dock", 137, ((0, 1), (.33, .68), (.53, 1.12))),
        ("boss_alley", 226, ((0, 1.48), (.15, 1.19), (.53, 1))),
        ("boss_train", 155, ((0, 1), (.22, 1), (.51, 1.49))),
        ("boss_bastion", 163, ((0, 1), (.36, 1.25), (.58, 2.02))),
    ):
        render_cue(name, 1.24, taps=tuple((offset, root * ratio, .88 - offset * .5, .16)
                                         for offset, ratio in rhythm),
                   texture=lambda t, r: .44 * air(t, r, 250, 1260, .062, .31))


AMBIENCE_RATE = 32000


def render_ambience(name, seconds, seed, wind_band, motor, rate, machine, details):
    rng = np.random.default_rng(seed)
    overlap = 1.2
    t = timeline(seconds + overlap, AMBIENCE_RATE)
    low, high = wind_band
    gust = .75 + .16 * np.sin(TAU * .137 * t) + .09 * np.sin(TAU * .31 * t + 1.2)
    mid = .37 * gust * noise(t, rng, low, high)
    side = .12 * gust * noise(t, rng, low * 1.5, high * 1.3)
    if motor:
        phase = TAU * motor * t + .53 * np.sin(TAU * .091 * t)
        cycle = np.cos(TAU * rate * t + .11 * np.sin(TAU * .21 * t))
        shaft = .11 * np.sin(phase) + .048 * np.sin(2 * phase) + .022 * np.sin(3 * phase)
        pulse = ((1 + cycle) / 2)**5
        mid += machine * (shaft * (.82 + .18 * cycle) + .33 * pulse * noise(t, rng, 160, 1250))
        side += machine * .075 * pulse * noise(t, rng, 390, 1570)
    result = np.column_stack((mid + side, mid - side))

    for offset, kind, hz, gain, pan in details:
        tt = timeline(1.55, AMBIENCE_RATE)
        if kind == "steam":
            signal = air(tt, rng, hz, hz * 3.6, .11, .34)
        elif kind == "bell":
            signal = ring(tt, hz, .37, BRASS)
        else:
            signal = strike(tt, rng, hz, .12)
        stereo = signal[:, None] * np.array([1 - pan, 1 + pan])
        place(result, AMBIENCE_RATE, offset, stereo, gain)

    size, blend = round(seconds * AMBIENCE_RATE), round(overlap * AMBIENCE_RATE)
    fade = (.5 - .5 * np.cos(np.linspace(0, np.pi, blend)))[:, None]
    result[:blend] = result[size:size + blend] * (1 - fade) + result[:blend] * fade
    with tempfile.TemporaryDirectory() as temporary:
        wav = Path(temporary) / "loop.wav"
        write_pcm(wav, result[:size], AMBIENCE_RATE, .72, .13)
        subprocess.run([FFMPEG, "-loglevel", "error", "-y", "-i", str(wav),
                        "-map_metadata", "-1", "-c:a", "libvorbis", "-q:a", "3",
                        str(OUT / f"{name}.ogg")], check=True)
    CUES[name] = True


def render_worlds():
    render_ambience("night", 26, 311, (100, 690), 0, 0, 0,
                    ((5.4, "bell", 274, .052, -.42), (19.6, "steam", 255, .22, .28)))
    render_ambience("factory", 27, 312, (115, 920), 62, 1.22, .93,
                    ((2.6, "tap", 215, .12, -.38), (9.3, "steam", 395, .32, .39),
                     (18.3, "tap", 365, .15, -.42), (23.6, "steam", 430, .23, .33)))
    render_ambience("interior", 25, 313, (90, 480), 51, 2.10, 1.23,
                    ((2.9, "tap", 310, .18, -.32), (3.16, "tap", 177, .11, -.28),
                     (12.1, "steam", 315, .24, .33), (18.6, "tap", 237, .14, .2)))
    render_ambience("hangar", 34, 314, (118, 590), 69, .73, .72,
                    ((4.5, "tap", 290, .20, -.38), (8.9, "steam", 420, .22, .40),
                     (16.2, "bell", 310, .07, .29), (22.8, "tap", 560, .12, -.42),
                     (29.7, "steam", 360, .30, .38)))
    render_ambience("dock", 31, 410, (95, 700), 57, 1.47, 1.20,
                    ((3.9, "tap", 238, .25, -.46), (4.2, "tap", 178, .13, -.39),
                     (9.2, "steam", 430, .29, .47), (17.6, "tap", 392, .20, .32),
                     (25.4, "steam", 365, .35, -.35)))
    render_ambience("alley", 33, 411, (174, 990), 49, .73, .24,
                    ((5.0, "steam", 530, .35, -.45), (12.2, "bell", 328, .092, .41),
                     (12.8, "bell", 328, .049, .32), (21.5, "steam", 438, .28, .46),
                     (28.1, "tap", 420, .11, -.35)))
    rail = [(beat + shift, "tap", hz, gain, pan)
            for beat in np.arange(1.7, 25.5, 1.31)
            for shift, hz, gain, pan in ((0, 157, .13, -.33), (.113, 203, .094, .34))]
    render_ambience("express", 28, 412, (129, 900), 84, 3.77, 1.01,
                    rail + [(7.6, "steam", 402, .31, -.41), (19.7, "steam", 350, .36, .43)])
    render_ambience("bastion", 35, 413, (163, 1100), 48, 6.73, .88,
                    ((5.3, "steam", 320, .36, -.39), (13.9, "tap", 278, .12, .36),
                     (23.2, "bell", 214, .081, -.41), (30.5, "steam", 550, .23, .40)))


def write_components():
    components = []
    for name, loop in sorted(CUES.items()):
        if name not in WEAPONS:
            extension, group = ("ogg", "ambience") if loop else ("wav", "effects")
            (OUT / f"{name}.sound").write_text(
                f'sound: "/audio/{name}.{extension}"\nlooping: {int(loop)}\n'
                f'group: "{group}"\ngain: 1.0\n', encoding="utf-8")
        components.append(
            f'components {{\n  id: "{name}"\n  component: "/audio/{name}.sound"\n'
            '  position { x: 0.0 y: 0.0 z: 0.0 }\n  rotation { x: 0.0 y: 0.0 z: 0.0 w: 1.0 }\n}\n')
    (OUT / "audio.go").write_text("".join(components), encoding="utf-8")


if __name__ == "__main__":
    render_effects()
    render_worlds()
    write_components()
