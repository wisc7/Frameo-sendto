from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from pathlib import Path

import rawpy
from PIL import Image, ImageOps

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

UNFRAMEO_BIN = BASE_DIR / "unframeo.exe"
CONFIG_FILE = BASE_DIR / "frameo_config.json"

STANDARD_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
RAW_EXTS = {".nef", ".nrw", ".cr2", ".cr3", ".arw", ".dng", ".orf", ".rw2", ".raf", ".pef", ".srw"}
SUPPORTED_EXTS = STANDARD_EXTS | RAW_EXTS

BATCH_LIMIT = 50
IDLE_AFTER_SEND_SEC = 3.5
INACTIVITY_TIMEOUT_SEC = 10.0

MAX_LONG_EDGE = 1920
JPEG_QUALITY = 88
EXIF_ORIENTATION_TAG = 274
RESAMPLE_FILTER = getattr(Image, "Resampling", Image).LANCZOS


def notify_windows(title: str, message: str, is_error: bool = False) -> None:
    root = tk.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    try:
        root.attributes("-alpha", 0.95)
    except tk.TclError:
        pass

    bg_color = "#1e1e1e"
    accent_color = "#e05252" if is_error else "#3fb950"

    outer = tk.Frame(root, bg=accent_color, padx=2, pady=2)
    outer.pack(fill="both", expand=True)

    inner = tk.Frame(outer, bg=bg_color, padx=14, pady=10)
    inner.pack(fill="both", expand=True)

    tk.Label(
        inner,
        text=title,
        fg="#ffffff",
        bg=bg_color,
        font=("Segoe UI", 10, "bold"),
        anchor="w",
        justify="left",
    ).pack(fill="x")

    tk.Label(
        inner,
        text=message,
        fg="#cccccc",
        bg=bg_color,
        font=("Segoe UI", 9),
        wraplength=310,
        anchor="w",
        justify="left",
    ).pack(fill="x", pady=(3, 0))

    root.update_idletasks()
    w = root.winfo_reqwidth()
    h = root.winfo_reqheight()
    x = root.winfo_screenwidth() - w - 18
    y = root.winfo_screenheight() - h - 62
    root.geometry(f"{w}x{h}+{x}+{y}")

    root.bind("<Button-1>", lambda _e: root.destroy())
    duration_ms = 6000 if is_error else 3500
    root.after(duration_ms, root.destroy)
    root.mainloop()


def prompt_and_pair() -> bool:
    paired_ok = False

    root = tk.Tk()
    root.title("Pair with Frameo")
    root.resizable(False, False)
    root.attributes("-topmost", True)
    root.configure(bg="#1e1e1e")

    frame = tk.Frame(root, bg="#1e1e1e", padx=20, pady=18)
    frame.pack(fill="both", expand=True)

    tk.Label(
        frame,
        text="Pair Your Frameo Frame",
        fg="#ffffff",
        bg="#1e1e1e",
        font=("Segoe UI", 12, "bold"),
    ).pack(anchor="w")

    tk.Label(
        frame,
        text="On your frame, tap 'Add friend' and enter the 10-digit code below:",
        fg="#cccccc",
        bg="#1e1e1e",
        font=("Segoe UI", 9),
        wraplength=320,
        justify="left",
    ).pack(anchor="w", pady=(6, 12))

    code_var = tk.StringVar()
    entry = tk.Entry(
        frame,
        textvariable=code_var,
        font=("Segoe UI", 13, "bold"),
        justify="center",
        width=18,
        bg="#2d2d2d",
        fg="#ffffff",
        insertbackground="#ffffff",
        relief="flat",
    )
    entry.pack(ipady=6)
    entry.focus_set()

    status_var = tk.StringVar(value="")
    status_label = tk.Label(
        frame,
        textvariable=status_var,
        fg="#e05252",
        bg="#1e1e1e",
        font=("Segoe UI", 9),
        wraplength=320,
    )
    status_label.pack(pady=(8, 0))

    btn_row = tk.Frame(frame, bg="#1e1e1e")
    btn_row.pack(pady=(12, 0))

    def on_pair(_event=None) -> None:
        nonlocal paired_ok
        digits = re.sub(r"\D", "", code_var.get())
        if len(digits) != 10:
            status_var.set("Please enter a valid 10-digit friend code.")
            return

        pair_btn.config(state="disabled")
        status_label.config(fg="#cccccc")
        status_var.set("Pairing with frame...")
        root.update_idletasks()

        res = subprocess.run(
            [str(UNFRAMEO_BIN), "-config", str(CONFIG_FILE), "pair", digits],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if res.returncode == 0 and CONFIG_FILE.exists():
            paired_ok = True
            root.destroy()
        else:
            err = (res.stderr or res.stdout or "Pairing failed.").strip()
            status_label.config(fg="#e05252")
            status_var.set(err[:140])
            pair_btn.config(state="normal")

    pair_btn = tk.Button(
        btn_row,
        text="Pair Frame",
        command=on_pair,
        bg="#3fb950",
        fg="#ffffff",
        font=("Segoe UI", 9, "bold"),
        padx=16,
        pady=5,
        relief="flat",
        cursor="hand2",
    )
    pair_btn.pack(side="left", padx=(0, 8))

    tk.Button(
        btn_row,
        text="Cancel",
        command=root.destroy,
        bg="#3a3a3a",
        fg="#ffffff",
        font=("Segoe UI", 9),
        padx=14,
        pady=5,
        relief="flat",
        cursor="hand2",
    ).pack(side="left")

    root.bind("<Return>", on_pair)

    root.update_idletasks()
    x = (root.winfo_screenwidth() - root.winfo_reqwidth()) // 2
    y = (root.winfo_screenheight() - root.winfo_reqheight()) // 2
    root.geometry(f"+{x}+{y}")

    root.mainloop()
    return paired_ok


def collect_images(paths: list[str]) -> list[Path]:
    images: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS:
            images.append(p)
        elif p.is_dir():
            images.extend(
                f for f in sorted(p.rglob("*"))
                if f.is_file() and f.suffix.lower() in SUPPORTED_EXTS
            )
    return images


def convert_raw_to_temp_jpg(src: Path, dest: Path) -> None:
    # Reads the original RAW/NEF in read-only mode and writes a resized JPG to temp_dir
    with rawpy.imread(str(src)) as raw:
        rgb = raw.postprocess(use_camera_wb=True, no_auto_bright=False, output_bps=8)
    with Image.fromarray(rgb) as img:
        img.thumbnail((MAX_LONG_EDGE, MAX_LONG_EDGE), RESAMPLE_FILTER)
        img.save(dest, format="JPEG", quality=JPEG_QUALITY, optimize=True)


def prepare_resized_images(files: list[Path], temp_dir: Path) -> tuple[list[Path], list[str]]:
    prepared: list[Path] = []
    warnings: list[str] = []
    for idx, src in enumerate(files):
        dest = temp_dir / f"{idx:04d}_{src.stem}.jpg"
        ext = src.suffix.lower()
        try:
            if ext in RAW_EXTS:
                convert_raw_to_temp_jpg(src, dest)
                prepared.append(dest)
            else:
                with Image.open(src) as img:
                    exif = img.getexif()
                    img = ImageOps.exif_transpose(img)
                    if exif and EXIF_ORIENTATION_TAG in exif:
                        exif[EXIF_ORIENTATION_TAG] = 1

                    if img.mode not in ("RGB", "L"):
                        img = img.convert("RGB")
                    img.thumbnail((MAX_LONG_EDGE, MAX_LONG_EDGE), RESAMPLE_FILTER)

                    save_kwargs = {"format": "JPEG", "quality": JPEG_QUALITY, "optimize": True}
                    if exif:
                        save_kwargs["exif"] = exif.tobytes()
                    img.save(dest, **save_kwargs)
                    prepared.append(dest)
        except Exception as exc:
            warnings.append(f"{src.name}: {exc}")
            if ext in STANDARD_EXTS:
                fallback = temp_dir / f"{idx:04d}_{src.name}"
                shutil.copy2(src, fallback)
                prepared.append(fallback)
    return prepared, warnings


def send_single(file_path: Path, fit: bool = True) -> tuple[bool, str]:
    cmd = [
        str(UNFRAMEO_BIN),
        "-config",
        str(CONFIG_FILE),
        "-v",
    ]
    if fit:
        cmd.append("-fit")
    cmd.extend(["send", str(file_path)])

    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )

    lines: list[str] = []
    last_activity = time.monotonic()
    sent_confirmed = False

    def reader() -> None:
        nonlocal last_activity, sent_confirmed
        assert proc.stdout is not None
        for raw_line in proc.stdout:
            line = raw_line.strip()
            if not line:
                continue
            lines.append(line)
            last_activity = time.monotonic()
            lower = line.lower()

            if (
                "sent " in lower
                or "acknowledged" in lower
                or "complete" in lower
                or "recv frame" in lower
            ):
                sent_confirmed = True

    t = threading.Thread(target=reader, daemon=True)
    t.start()

    timed_out = False
    try:
        while proc.poll() is None:
            time.sleep(0.2)
            idle_for = time.monotonic() - last_activity

            if sent_confirmed and idle_for >= IDLE_AFTER_SEND_SEC:
                break
            if idle_for >= INACTIVITY_TIMEOUT_SEC:
                timed_out = True
                break
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
        t.join(timeout=1)

    full_output = "\n".join(lines).lower()
    fatal_error = any(
        err in full_output
        for err in ("level=error", "dial tcp", "no such host", "connection refused", "not paired")
    )

    if fatal_error:
        tail = " | ".join(lines[-2:]) if lines else "Unknown connection error"
        return False, tail

    if sent_confirmed or proc.returncode == 0 or (timed_out and len(lines) > 0):
        return True, ""

    return False, "No response received from Frameo."


def run() -> None:
    if not UNFRAMEO_BIN.exists():
        notify_windows("Frameo — Setup Error", f"Missing {UNFRAMEO_BIN.name} in {BASE_DIR}", is_error=True)
        return

    if not CONFIG_FILE.exists():
        if not prompt_and_pair():
            return
        if len(sys.argv) < 2:
            notify_windows("Frameo — Paired!", "Your frame is now paired. Shift + Right-Click photos -> Send to -> Frameo.")
            return

    if len(sys.argv) < 2:
        notify_windows("Frameo", "Select photos or a folder and use Shift + Right-Click -> Send to -> Frameo.")
        return

    images = collect_images(sys.argv[1:])
    if not images:
        notify_windows("Frameo — Nothing to Send", "No supported photos or RAW files were selected.", is_error=True)
        return

    all_warnings: list[str] = []
    sent_total = 0
    with tempfile.TemporaryDirectory(prefix="frameo_upload_") as tmp:
        temp_dir = Path(tmp)
        for i in range(0, len(images), BATCH_LIMIT):
            chunk = images[i : i + BATCH_LIMIT]
            resized_chunk, warnings = prepare_resized_images(chunk, temp_dir)
            all_warnings.extend(warnings)
            for single_photo in resized_chunk:
                ok, err_msg = send_single(single_photo, fit=True)
                if not ok:
                    notify_windows("Frameo — Upload Failed", err_msg[:180], is_error=True)
                    return
                sent_total += 1

    if sent_total == 0 and all_warnings:
        notify_windows("Frameo — Conversion Failed", all_warnings[0][:180], is_error=True)
    elif all_warnings:
        notify_windows(
            f"Frameo — Sent {sent_total} photo(s) (with warnings)",
            f"Skipped/unresized {len(all_warnings)} file(s): {all_warnings[0][:90]}",
        )
    else:
        notify_windows("Frameo — Sent!", f"Successfully sent {sent_total} photo(s) to your frame.")


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:
        notify_windows("Frameo — Unexpected Error", str(exc)[:180], is_error=True)
