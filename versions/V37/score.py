"""Original eight-second chamber cue and soft cloth, air and wing sounds."""

import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io.wavfile import write

rate = 48000
t = np.arange(8 * rate) / rate
rng = np.random.default_rng(371)
mix = np.zeros((len(t), 2))


def add(x, pan=0):
    mix[:] += x[:, None] * np.array([(1 - pan) ** 0.5, (1 + pan) ** 0.5])


def texture(low, high):
    x = sosfilt(
        butter(3, [low, high], fs=rate, btype="band", output="sos"),
        rng.standard_normal(len(t)),
    )
    return x / x.std()


def key(at, hz, gain, pan, decay=1.1):
    u = np.maximum(0, t - at)
    for ratio, vol, d in [
        (1, 1, 1),
        (2.008, 0.26, 0.57),
        (3.01, 0.11, 0.32),
        (4.07, 0.07, 0.25),
    ]:
        add(
            gain
            * vol
            * np.sin(2 * np.pi * hz * u * ratio)
            * np.exp(-u / (decay * d))
            * (1 - np.exp(-u * 130)),
            pan,
        )


for start, hz, gain, pan in [
    (0.03, 146.83, 0.13, -0.12),
    (0.12, 220, 0.084, 0.21),
    (0.65, 659.25, 0.077, -0.47),
    (1.23, 587.33, 0.08, -0.32),
    (2.24, 196, 0.14, 0.11),
    (2.37, 293.66, 0.076, 0.36),
    (3.63, 880, 0.073, -0.44),
    (3.7, 1174.66, 0.024, -0.39),
    (4.28, 246.94, 0.097, 0.03),
    (4.41, 369.99, 0.08, 0.41),
    (4.95, 493.88, 0.066, -0.3),
    (5.53, 587.33, 0.065, 0.35),
    (6.19, 146.83, 0.16, 0.12),
    (6.26, 220, 0.07, -0.32),
    (6.76, 739.99, 0.059, -0.25),
    (7.21, 880, 0.065, 0.24),
]:
    key(start, hz, gain, pan)


def swell(at, width):
    return np.exp(-(((t - at) / width) ** 2))


for pan in [-0.6, 0.6]:
    add(0.005 * texture(140, 410) + 0.0015 * texture(1100, 5600), pan)
add(
    texture(690, 2100)
    * (
        0.007 * swell(0.35, 0.33)
        + 0.012 * swell(1.63, 0.41)
        + 0.011 * swell(6.16, 0.41)
    ),
    0.19,
)
add(texture(180, 920) * (0.011 * swell(2.73, 0.45) + 0.008 * swell(5.12, 0.51)), -0.43)
add(
    texture(1600, 6700) * (0.017 * swell(3.68, 0.045) + 0.008 * swell(4.57, 0.1)), -0.42
)
add(
    texture(800, 3900)
    * (0.003 + 0.017 * swell(7.3, 0.39))
    * (0.5 + 0.5 * np.sin(24 * t)) ** 5,
    -0.29,
)
dry = mix.copy()
for lag in rng.uniform(0.035, 0.94, 64):
    i = int(lag * rate)
    mix[i:] += dry[:-i, ::-1] * np.exp(-lag * 4) * 0.065
mix *= np.minimum(1, np.minimum(t / 0.035, (8 - t) / 0.43))[:, None]
write("work/mix.wav", rate, (mix * (23100 / abs(mix).max())).astype("int16"))
