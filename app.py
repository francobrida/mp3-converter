import ctypes
import math
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

import soundfile as sf
import soxr
from tkinterdnd2 import COPY, DND_FILES, TkinterDnD

BITRATES = (320, 256, 192, 160, 128)
MP3_RATES = (32000, 44100, 48000)
BLOCK = 1 << 16
BG, PANEL, EDGE = "#0E1116", "#171C24", "#28313F"
TEXT, MUTED, ACCENT = "#E8EDF4", "#8E9AAD", "#00BFAF"


def target_rate(sr):
    if sr in MP3_RATES:
        return sr
    return 44100 if sr % 11025 == 0 else 48000


def free_path(src):
    """Nombre .mp3 junto al original que no pise nada existente."""
    dst, n = src.with_suffix(".mp3"), 1
    while dst.exists():
        dst = src.with_name(f"{src.stem} ({n}).mp3")
        n += 1
    return dst


def convert(src, kbps):
    src = Path(src)
    with sf.SoundFile(src) as i:
        if i.channels > 2:
            raise ValueError(f"tiene {i.channels} canales; MP3 admite mono o estéreo")
        sr = target_rate(i.samplerate)
        rs = None if sr == i.samplerate else soxr.ResampleStream(
            i.samplerate, sr, i.channels, dtype="float32", quality="VHQ")
        dst = free_path(src)
        tmp = dst.with_name(dst.name + ".part")
        try:
            # libsndfile CBR: kbps = 320 - compression_level * 288
            with sf.SoundFile(tmp, "w", sr, i.channels, format="MP3",
                              subtype="MPEG_LAYER_III", bitrate_mode="CONSTANT",
                              compression_level=(320 - kbps) / 288) as o:
                while len(block := i.read(BLOCK, dtype="float32", always_2d=True)):
                    o.write(rs.resample_chunk(block) if rs else block)
                if rs:
                    o.write(rs.resample_chunk(block, last=True))
            tmp.rename(dst)
        finally:
            tmp.unlink(missing_ok=True)
    return dst


def gradient(t):
    """Turquesa → azul → violeta → rosa, t en 0..1."""
    stops = ((0, 191, 175), (16, 164, 238), (136, 108, 228), (216, 108, 228))
    i = min(int(t * 3), 2)
    f = t * 3 - i
    return "#%02x%02x%02x" % tuple(round(a + (b - a) * f) for a, b in zip(stops[i], stops[i + 1]))


def main(files):
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    root = TkinterDnD.Tk()
    z = root.winfo_fpixels("1i") / 96  # escala de pantalla
    px = lambda n: round(n * z)
    root.withdraw()
    root.title("MP3 Converter")
    root.configure(bg=BG)
    root.geometry(f"{px(520)}x{px(520)}")
    root.minsize(px(420), px(400))
    if getattr(sys, "frozen", False):
        root.iconbitmap(default=sys.executable)
    root.update_idletasks()
    # barra de título oscura (DWMWA_USE_IMMERSIVE_DARK_MODE = 20)
    ctypes.windll.dwmapi.DwmSetWindowAttribute(
        ctypes.c_void_p(int(root.wm_frame(), 16)), 20, ctypes.byref(ctypes.c_int(1)), 4)

    top = tk.Frame(root, bg=BG)
    top.pack(fill="x", padx=px(20), pady=(px(18), px(14)))
    tk.Label(top, text="Calidad", bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(side="left")
    tk.Label(top, text="kbps", bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(side="right", padx=(px(8), 0))
    kbps = tk.IntVar(value=BITRATES[0])
    seg = tk.Frame(top, bg=PANEL)
    seg.pack(side="right")
    chips = {}
    for k in BITRATES:
        chips[k] = tk.Radiobutton(
            seg, text=k, value=k, variable=kbps, indicatoron=False, bd=0, relief="flat",
            offrelief="flat", overrelief="flat", bg=PANEL, fg=MUTED, selectcolor=ACCENT,
            activebackground=EDGE, activeforeground=TEXT, padx=px(12), pady=px(6),
            highlightthickness=px(2), highlightbackground=PANEL, highlightcolor=TEXT,
            font=("Segoe UI Semibold", 10), cursor="hand2")
        chips[k].pack(side="left")

    def paint_chips(*_):
        for k, c in chips.items():
            c["fg"] = BG if k == kbps.get() else MUTED
    kbps.trace_add("write", paint_chips)
    paint_chips()

    drop = tk.Canvas(root, bg=BG, highlightthickness=0, height=px(210), cursor="hand2", takefocus=1)
    drop.pack(fill="both", expand=True, padx=px(20))
    hot = {"drag": False, "over": False, "focus": False}

    def paint(*_):
        w, h = drop.winfo_width(), drop.winfo_height()
        on = hot["drag"]
        drop.delete("all")
        m, r = px(2), px(18)
        x2, y2 = w - m, h - m
        pts = (m + r, m, m + r, m, x2 - r, m, x2 - r, m, x2, m, x2, m + r, x2, m + r, x2, y2 - r,
               x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2, m + r, y2, m + r, y2, m, y2, m, y2 - r,
               m, y2 - r, m, m + r, m, m + r, m, m)
        lit = on or hot["over"] or hot["focus"]
        drop.create_polygon(pts, smooth=True, fill=EDGE if on else PANEL,
                            outline=ACCENT if lit else EDGE, width=px(2))
        n, step, cy = 33, px(8), h / 2 - px(32)
        for i in range(n):
            t = i / (n - 1)
            # onda saturada: seno con ganancia y recorte, como una guitarra distorsionada
            amp = min(1, abs(math.sin(i * 0.62) * 1.7)) * math.sin(math.pi * (t * 0.92 + 0.04))
            hh = px(5 + (46 if on else 34) * amp)
            x = w / 2 + (i - (n - 1) / 2) * step
            drop.create_line(x, cy - hh, x, cy + hh, fill=gradient(t), width=px(4), capstyle="round")
        drop.create_text(w / 2, h / 2 + px(38), fill=TEXT, font=("Segoe UI Semibold", 14),
                         text="Soltá para convertir" if on else "Arrastrá tus archivos acá")
        drop.create_text(w / 2, h / 2 + px(64), fill=MUTED, font=("Segoe UI", 10),
                         text="o hacé clic para elegirlos")

    def state(key, value):
        def handler(_):
            hot[key] = value
            paint()
            return COPY
        return handler

    drop.bind("<Configure>", paint)
    drop.bind("<Enter>", state("over", True))
    drop.bind("<Leave>", state("over", False))
    drop.bind("<FocusIn>", state("focus", True))
    drop.bind("<FocusOut>", state("focus", False))

    st = ttk.Style()
    st.theme_use("clam")
    st.layout("Dark.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    st.configure("Dark.Treeview", background=BG, fieldbackground=BG, foreground=TEXT, borderwidth=0,
                 rowheight=px(30), font=("Segoe UI", 10))
    st.map("Dark.Treeview", background=[("selected", PANEL)])
    log = ttk.Treeview(root, columns=("f", "s"), show="", height=5, style="Dark.Treeview")
    log.column("f", width=px(220))
    log.column("s", width=px(240))
    for tag, color in (("wait", MUTED), ("run", "#10A4EE"), ("ok", ACCENT), ("err", "#FF7AA8")):
        log.tag_configure(tag, foreground=color)
    log.pack(fill="both", expand=True, padx=px(20), pady=px(14))

    jobs, results = queue.Queue(), queue.Queue()

    def add(paths):
        for p in paths:
            row = log.insert("", "end", values=(Path(p).name, "En cola"), tags="wait")
            log.see(row)
            jobs.put((row, p, kbps.get()))

    def worker():
        while True:
            row, p, k = jobs.get()
            results.put((row, "run", "Convirtiendo…"))
            try:
                results.put((row, "ok", f"✓ {convert(p, k).name}"))
            except sf.LibsndfileError as e:
                results.put((row, "err", f"✗ {e.error_string}"))
            except Exception as e:  # cualquier fallo se muestra en la fila
                results.put((row, "err", f"✗ {e}"))

    def poll():
        while not results.empty():
            row, tag, status = results.get()
            log.set(row, "s", status)
            log.item(row, tags=tag)
        root.after(100, poll)

    def browse(_):
        add(filedialog.askopenfilenames(filetypes=[
            ("Audio", "*.wav *.aif *.aiff *.flac *.ogg *.w64 *.caf *.mp3"), ("Todos", "*.*")]))

    def dropped(e):
        hot["drag"] = False
        paint()
        add(root.tk.splitlist(e.data))
        return COPY  # nunca mover el original

    for ev in ("<Button-1>", "<Return>", "<space>"):
        drop.bind(ev, browse)
    root.drop_target_register(DND_FILES)
    root.dnd_bind("<<DropEnter>>", state("drag", True))
    root.dnd_bind("<<DropLeave>>", state("drag", False))
    root.dnd_bind("<<Drop>>", dropped)

    # ponytail: daemon, cerrar a mitad corta la conversión y puede dejar un .part
    threading.Thread(target=worker, daemon=True).start()
    add(files)  # archivos soltados sobre el ícono del .exe
    poll()
    root.deiconify()
    root.mainloop()


if __name__ == "__main__":
    main(sys.argv[1:])
