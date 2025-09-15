# Photo Blur Cleaner Pro (Offline, Safe-by-Default)

This tool scans a folder of photos, scores each image’s **sharpness** using multiple focus metrics (Laplacian, Tenengrad, FFT),
and **moves or deletes** photos below an automatic threshold. It also generates a **beautiful HTML report** with thumbnails so
you can verify results quickly (recommended before deleting anything).

- ✅ **Safe by default**: Moves blurry photos to `blurry/` (deletion is optional with `--delete`)
- ⚡ **Fast offline**: OpenCV + NumPy
- 🧠 Robust focus score: combines 3 classic metrics, auto-threshold by percentile or Otsu
- 📊 **HTML report + CSV** summary
- 🖱 Optional **GUI helper** to run without the terminal
- 🧰 Works on Windows / macOS / Linux

> This project analyzes sharpness only. It does **not** perform biometric identification.

---

## Quick Start
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```
Run on your images (moves the blurriest 10% into `blurry/` and makes a report):
```bash
python blur_cleaner.py --input /path/to/photos --percentile 10 --report
```

Open the generated `report/index.html` in your browser to inspect results.

When you're happy, you can delete blurry ones:
```bash
python blur_cleaner.py --input /path/to/photos --percentile 10 --delete --report
```

### Useful flags
- `--percentile 10` : bottom 10%% considered blurry (0 uses Otsu auto)
- `--method combined|varlap|tenengrad|fft` : choose scoring metric (combined = default)
- `--recursive` : include subfolders
- `--min-size 512` : skip small images (width or height < 512 px)
- `--ext jpg,jpeg,png` : which extensions to process
- `--plot` : show score histogram + threshold
- `--dry-run` : simulate (no move/delete)
- `--report` : create an HTML report with thumbnails + CSV

### GUI (optional)
```bash
python gui.py
```
Select a folder, tune percentile, and click **Run** to preview/move/delete blurry images.

---

## How it works
We downscale and convert to grayscale, compute:
1. **Variance of Laplacian** (edge sharpness)
2. **Tenengrad** (Sobel gradient energy)
3. **FFT high-frequency energy** (detail in frequency domain)

We normalize all three and combine for a robust score. You choose the threshold via percentile of your dataset (or Otsu).

---

## Recommended workflow
1. First run with `--report` and **without** `--delete`. Review the `report/index.html` preview.
2. If it looks good, re-run with `--delete` (or keep the moved `blurry/` folder and delete later).

---

## Credits & License
MIT License – do whatever you want. No warranty.
