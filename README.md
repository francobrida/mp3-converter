# MP3 Converter

A tiny Windows desktop app that turns audio files into MP3. Drop your files in, pick a bitrate, done.

![MP3 Converter window: bitrate selector, drop area with a colored waveform, and a list of converted files](screenshot.png)

## Features

- **Drag and drop** one or many files onto the window, or click to browse. You can also drop files onto the `.exe` (or a shortcut to it).
- **Selectable bitrate:** 320 (default), 256, 192, 160 or 128 kbps, constant bitrate, encoded with LAME.
- **Never overwrites anything.** If `track.mp3` already exists, the new file becomes `track (1).mp3`. Originals are left untouched.
- **High-quality resampling.** MP3 tops out at 48 kHz, so higher-rate files are resampled with SoX (VHQ).
- **Works offline.** Files never leave your computer.
- **Queue with per-file status**, so one bad file doesn't stop the rest.

## Supported input

WAV, AIFF, FLAC, OGG, W64, CAF and MP3, mono or stereo.

| Source sample rate | MP3 sample rate |
|---|---|
| 32, 44.1 or 48 kHz | unchanged |
| Other multiples of 11.025 kHz (22.05, 88.2, 176.4 kHz) | 44.1 kHz |
| Everything else (96, 192 kHz) | 48 kHz |

## Usage

1. Open the app and choose a bitrate.
2. Drop your audio files onto the window.
3. The MP3s appear next to the originals.

The bitrate applies to files added after you select it. Files dropped onto the `.exe` are converted at 320 kbps.

## Run from source

Requires Windows 10 or 11 and Python 3.12.

```powershell
git clone https://github.com/francobrida/mp3-converter.git
cd mp3-converter
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## Build the executable

```powershell
pyinstaller --noconfirm --onefile --windowed --name "MP3 Converter" --icon icon.ico --collect-all tkinterdnd2 app.py
```

The result is a standalone `dist\MP3 Converter.exe`: no Python needed to run it. It isn't code-signed, so Windows SmartScreen may show a warning the first time.

## Tests

```powershell
python test_app.py
```

Converts generated audio across formats, sample rates, channel counts and bitrates, then checks the bitrate, sample rate, length, level and pitch of each result.

## Known limitations

- M4A/AAC and files with more than two channels are not supported.
- Tags (artist, title, artwork) are not copied.
- At 192 kbps and below, LAME lowers the level by up to 0.45 dB to avoid clipping. 256 and 320 kbps keep the original level.
- Closing the window mid-conversion can leave a `.part` file behind, which is safe to delete.
- The interface is in Spanish.

## Built with

[Tkinter](https://docs.python.org/3/library/tkinter.html) + [tkinterdnd2](https://github.com/Eliav2/tkinterdnd2) for the interface, [python-soundfile](https://github.com/bastibe/python-soundfile) (libsndfile + LAME) for decoding and encoding, [python-soxr](https://github.com/dofuuz/python-soxr) for resampling, and [PyInstaller](https://pyinstaller.org) for packaging.
