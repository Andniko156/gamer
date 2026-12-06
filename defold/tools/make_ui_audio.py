"""Rebuild the interface effects from the trimmed CC0 source clips."""

import argparse
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

RATE = 44100
ROOT = Path(__file__).resolve().parent

# High-pass removes handling rumble; each low-pass sets the apparent material.
BANDS = {"felt": (130, 1850), "brass": (175, 3720), "paper": (340, 3350), "body": (95, 2350)}


def fade_edges(samples, attack=.002, release=.020):
    head = min(round(attack * RATE), len(samples) // 2)
    tail = min(round(release * RATE), len(samples) // 2)
    samples[:head] *= np.sin(np.linspace(0, np.pi / 2, head))**2
    samples[-tail:] *= np.sin(np.linspace(np.pi / 2, 0, tail))**2


def render_interface(out):
    sources = {}
    for path in (ROOT / "ui_samples").glob("*.wav"):
        rate, samples = wavfile.read(path)
        if rate != RATE or samples.ndim != 1 or samples.dtype != np.int16:
            raise ValueError(f"{path.name} must be mono 16-bit PCM at {RATE} Hz")
        sources[path.stem] = samples.astype(np.float64) / 32768

    written = []

    def cue(name, seconds, peak, layers):
        mix = np.zeros(round(seconds * RATE))
        for source, offset, weight, speed, tone in layers:
            samples = sources[source]
            stretched = np.interp(np.arange(0, len(samples), abs(speed)), np.arange(len(samples)), samples)
            if speed < 0:
                stretched = stretched[::-1]
            band = butter(2, BANDS[tone], btype="bandpass", fs=RATE, output="sos")
            filtered = sosfilt(band, stretched)
            fade_edges(filtered, release=.029)
            start = round(offset * RATE)
            fragment = filtered[:len(mix) - start]
            mix[start:start + len(fragment)] += weight * fragment / np.max(np.abs(filtered))

        mix -= mix.mean()
        fade_edges(mix, release=.028)
        mix *= min(peak / np.max(np.abs(mix)), .135 / np.sqrt(np.mean(mix**2)))
        wavfile.write(out / f"{name}.wav", RATE, np.round(mix * 32767).astype("<i2"))
        written.append(name)

    cue("ui", .068, .43, (("contact", 0, 1, .95, "felt"),))
    cue("confirm", .158, .61, (
        ("catch", 0, .88, .85, "body"), ("contact", .037, .34, .82, "brass"),
    ))
    cue("panel_open", .184, .49, (
        ("rail", 0, 1, 1.10, "felt"), ("seat", .082, .53, 1.06, "body"),
    ))
    cue("panel_close", .119, .48, (
        ("paper", 0, .49, -1.32, "felt"), ("catch", .035, .87, .87, "body"),
    ))
    cue("hero_select", .138, .48, (
        ("paper", 0, .68, 1.23, "paper"), ("contact", .041, 1, .93, "felt"),
    ))
    cue("arena_select", .158, .53, (
        ("release", 0, .59, 1.04, "felt"), ("contact", .042, 1, .80, "brass"),
        ("rail", .052, .33, 1.26, "body"),
    ))
    cue("select_locked", .090, .37, (
        ("catch", 0, 1, 1.23, "felt"),
    ))
    cue("cards_shuffle", .207, .53, (
        ("paper", 0, .70, 1.25, "paper"), ("card", .054, .87, 1.16, "felt"),
        ("release", .112, .34, .90, "felt"),
    ))
    cue("level", .310, .59, (
        ("rail", 0, .85, .91, "felt"), ("card", .043, .71, 1.02, "paper"),
        ("bronze", .106, .53, .88, "body"), ("seat", .145, .30, .88, "body"),
    ))
    cue("artifact", .248, .61, (
        ("catch", 0, .78, .92, "body"), ("bronze", .033, .63, 1.03, "brass"),
        ("contact", .083, .29, .75, "felt"),
    ))
    cue("chest_found", .216, .53, (
        ("seat", 0, 1, .77, "body"), ("rail", .047, .65, .95, "felt"),
    ))
    cue("chest_open", .242, .63, (
        ("release", 0, 1, .82, "brass"), ("rail", .044, .81, .83, "felt"),
        ("catch", .121, .38, .92, "body"),
    ))
    cue("reel", .054, .38, (("contact", 0, 1, 1.22, "felt"),))
    cue("reel_stop", .151, .55, (
        ("contact", 0, .5, .82, "felt"), ("seat", .032, 1, 1.04, "body"),
    ))
    cue("reward", .243, .54, (
        ("paper", 0, .61, 1.14, "felt"), ("bronze", .030, .81, .97, "brass"),
        ("catch", .083, .47, .83, "body"),
    ))
    cue("evolution", .357, .61, (
        ("rail", 0, .59, .93, "felt"), ("bronze", .048, .91, .86, "body"),
        ("bronze", .146, .58, 1.04, "brass"), ("seat", .178, .44, .93, "body"),
    ))
    cue("victory", .391, .59, (
        ("rail", 0, .59, .82, "felt"), ("seat", .066, .80, .79, "body"),
        ("bronze", .135, .76, .86, "body"), ("bronze", .195, .54, 1.02, "brass"),
    ))
    cue("defeat", .294, .54, (
        ("card", 0, .52, .94, "felt"), ("rail", .039, .68, -.94, "felt"),
        ("seat", .115, .95, .69, "body"),
    ))
    return written


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT.parent / "audio")
    destination = parser.parse_args().out
    destination.mkdir(parents=True, exist_ok=True)
    render_interface(destination)
