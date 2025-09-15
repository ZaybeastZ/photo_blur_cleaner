\
import os, csv, math, argparse, shutil
from pathlib import Path
import numpy as np
import cv2
from tqdm import tqdm
from jinja2 import Environment, FileSystemLoader

from focus_metrics import downscale_gray, var_of_laplacian, tenengrad, fft_highfreq_energy

def imread_safe(path: str):
    data = np.fromfile(path, dtype=np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)

def normalize_scores(scores: np.ndarray) -> np.ndarray:
    eps = 1e-8
    z = (scores - scores.mean(axis=0)) / (scores.std(axis=0) + eps)
    z = z - z.min(axis=0)
    z = z / (z.max(axis=0) + eps)
    return z

def auto_threshold(values: np.ndarray, percentile: float) -> float:
    values = np.asarray(values).astype(np.float64)
    if percentile and percentile > 0:
        return float(np.percentile(values, percentile))
    # Otsu on dense histogram
    hist, bins = np.histogram(values, bins=128)
    hist = hist.astype(np.float64)
    total = values.size
    sum_total = np.sum(hist * (bins[:-1] + bins[1:]) / 2.0)
    sumB, wB, max_var, thr = 0.0, 0.0, 0.0, bins[0]
    for i in range(len(hist)):
        wB += hist[i]
        if wB == 0: 
            continue
        wF = total - wB
        if wF == 0: 
            break
        sumB += hist[i] * (bins[i] + bins[i+1]) / 2.0
        mB = sumB / wB
        mF = (sum_total - sumB) / wF
        var_between = wB * wF * (mB - mF) ** 2
        if var_between > max_var:
            max_var = var_between
            thr = (bins[i] + bins[i+1]) / 2.0
    return float(thr)

def gather_images(folder: Path, exts, recursive: bool):
    exts = tuple("." + e.lower().lstrip(".") for e in exts)
    if recursive:
        yield from (p for p in folder.rglob("*") if p.suffix.lower() in exts)
    else:
        yield from (p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in exts)

def score_image(img):
    gray = downscale_gray(img, max_side=1024)
    v1 = var_of_laplacian(gray)
    v2 = tenengrad(gray)
    v3 = fft_highfreq_energy(gray)
    return v1, v2, v3

def make_thumbnail(src_path: Path, thumb_path: Path, size=(400, 400)):
    thumb_path.parent.mkdir(parents=True, exist_ok=True)
    # Use PIL for reliable subsampling
    from PIL import Image
    im = Image.open(src_path)
    im.thumbnail(size)
    im.save(thumb_path)

def build_report(output_dir: Path, records, method: str, percentile: float, thr: float, rel_root: Path):
    env = Environment(loader=FileSystemLoader(str((output_dir.parent / "templates").resolve())))
    tpl = env.get_template("report_template.html")

    # create thumbs and split
    items_blurry, items_keep = [], []
    for p, score, label in records:
        # label: "blurry" or "keep"
        rel = p.relative_to(rel_root)
        thumb = output_dir / "thumbs" / rel
        make_thumbnail(p, thumb)
        item = {
            "rel_path": str(rel).replace("\\", "/"),
            "thumb_rel": str(Path("thumbs") / rel).replace("\\", "/"),
            "score": score,
        }
        (items_blurry if label == "blurry" else items_keep).append(item)

    html = tpl.render(
        method=method,
        percentile=percentile,
        threshold=f"{thr:.4f}",
        blurry=sorted(items_blurry, key=lambda x: x["score"]),
        keep=sorted(items_keep, key=lambda x: -x["score"]),
    )
    (output_dir / "index.html").write_text(html, encoding="utf-8")

def main():
    ap = argparse.ArgumentParser(description="Auto move/delete blurry photos with report.")
    ap.add_argument("--input", required=True, help="Folder of photos")
    ap.add_argument("--method", default="combined", choices=["combined","varlap","tenengrad","fft"])
    ap.add_argument("--percentile", type=float, default=10.0, help="Bottom X%% considered blurry (0 uses Otsu)")
    ap.add_argument("--recursive", action="store_true")
    ap.add_argument("--min-size", type=int, default=0, help="Skip images smaller than N px in either dimension")
    ap.add_argument("--ext", default="jpg,jpeg,png")
    ap.add_argument("--move-to", default="blurry", help="Folder name to move blurry files into")
    ap.add_argument("--delete", action="store_true", help="Delete blurry files instead of moving")
    ap.add_argument("--plot", action="store_true", help="Show histogram (matplotlib)")
    ap.add_argument("--dry-run", action="store_true", help="Simulate only (no move/delete)")
    ap.add_argument("--report", action="store_true", help="Generate HTML report + CSV")
    args = ap.parse_args()

    folder = Path(args.input).resolve()
    if not folder.exists():
        raise SystemExit(f"Input folder not found: {folder}")

    exts = [e.strip() for e in args.ext.split(",") if e.strip()]
    paths = list(gather_images(folder, exts, args.recursive))
    if not paths:
        print("No images found.")
        return

    # Score
    scored = []
    for p in tqdm(paths, desc="Scoring"):
        img = imread_safe(str(p))
        if img is None:
            continue
        h, w = img.shape[:2]
        if args.min_size and (w < args.min_size or h < args.min_size):
            continue
        v1, v2, v3 = score_image(img)
        scored.append((p, (v1, v2, v3)))

    if not scored:
        print("No valid images to score.")
        return

    raw = np.array([s for _, s in scored], dtype=np.float64)
    norm = normalize_scores(raw)

    if args.method == "varlap":
        combined = norm[:,0]
    elif args.method == "tenengrad":
        combined = norm[:,1]
    elif args.method == "fft":
        combined = norm[:,2]
    else:
        combined = norm.mean(axis=1)

    # threshold
    thr = auto_threshold(combined, args.percentile)
    blurry = []
    keep = []
    for (p, _), s in zip(scored, combined):
        if s < thr:
            blurry.append((p, float(s)))
        else:
            keep.append((p, float(s)))

    print(f"Threshold = {thr:.4f} | blurry={len(blurry)} keep={len(keep)}")

    # Action
    if args.delete:
        action = "DELETE"
    else:
        action = f"MOVE -> {args.move_to}"
    if args.dry_run:
        print(f"[DRY RUN] Would {action} {len(blurry)} files.")
    else:
        if args.delete:
            for p, _ in blurry:
                try:
                    p.unlink()
                except Exception as e:
                    print(f"Failed delete: {p} ({e})")
        else:
            out_dir = folder / args.move_to
            out_dir.mkdir(exist_ok=True, parents=True)
            for p, _ in blurry:
                dest = out_dir / p.name
                i = 1
                while dest.exists():
                    dest = out_dir / f\"{dest.stem}_{i}{dest.suffix}\"
                    i += 1
                try:
                    p.replace(dest)
                except Exception as e:
                    print(f"Failed move: {p} ({e})")

    # CSV + report
    if args.report:
        report_dir = folder / "report"
        report_dir.mkdir(exist_ok=True)
        # CSV
        import csv
        csv_path = report_dir / "scores.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["path", "score", "label"])
            for p, s in blurry:
                w.writerow([str(p), s, "blurry"])
            for p, s in keep:
                w.writerow([str(p), s, "keep"])
        # HTML
        # Copy templates dir path is relative to script; we pass root for env loader
        # Build records list for rendering
        records = [(p, s, "blurry") for p, s in blurry] + [(p, s, "keep") for p, s in keep]
        build_report(report_dir, records, args.method, args.percentile, thr, rel_root=folder)

    if args.plot:
        try:
            import matplotlib.pyplot as plt
            import numpy as np
            plt.figure()
            plt.hist(combined, bins=50)
            plt.axvline(thr, linestyle="--")
            plt.title("Sharpness score (lower = blurrier)")
            plt.xlabel("score")
            plt.ylabel("count")
            plt.show()
        except Exception as e:
            print("Plot failed:", e)

if __name__ == "__main__":
    main()
