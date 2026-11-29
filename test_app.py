import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from mutagen.mp3 import MP3

from app import BITRATES, convert

with tempfile.TemporaryDirectory() as d:
    for sr, want in ((44100, 44100), (48000, 48000), (96000, 48000), (88200, 44100), (22050, 44100)):
        for ch in (1, 2):
            for ext in ("wav", "aiff", "flac"):
                src = Path(d) / f"canción ñ {sr} {ch} {ext}.{ext}"
                t = np.arange(sr * 2) / sr
                sf.write(src, np.stack([0.9 * np.sin(2 * np.pi * 1000 * t)] * ch, 1), sr, subtype="PCM_24")
                for k in BITRATES:
                    out = convert(src, k)
                    m = MP3(out).info
                    assert round(m.bitrate / 1000) == k and m.sample_rate == want and m.channels == ch
                    y, _ = sf.read(out, always_2d=True)
                    assert abs(len(y) / want - 2) < 0.06, len(y)
                    mid = y[want // 2:want, 0]
                    # LAME atenúa hasta 5% (0,45 dB) a 192 kbps o menos; 256/320 deben quedar intactos
                    assert abs(np.abs(mid).max() - 0.9) < (0.005 if k >= 256 else 0.05), (k, np.abs(mid).max())
                    assert abs(np.fft.rfft(mid).__abs__().argmax() * want / len(mid) - 1000) < 5
    # repetir no pisa; un mp3 de entrada tampoco se pisa
    assert len(list(Path(d).glob("canción ñ 44100 2 wav*.mp3"))) == len(BITRATES)
    before = out.read_bytes()
    assert convert(out, 128) != out and out.read_bytes() == before
    # errores: archivo inválido y más de 2 canales, sin dejar restos
    bad = Path(d) / "malo.wav"
    bad.write_text("no soy audio")
    multi = Path(d) / "multi.wav"
    sf.write(multi, np.zeros((1000, 6)), 48000)
    for p in (bad, multi):
        try:
            convert(p, 320)
            raise SystemExit("debía fallar")
        except (sf.LibsndfileError, ValueError):
            pass
        assert not p.with_suffix(".mp3").exists()
    assert not list(Path(d).glob("*.part"))
print("ok")
