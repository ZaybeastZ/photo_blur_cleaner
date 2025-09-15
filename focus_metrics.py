\
import cv2
import numpy as np

def downscale_gray(img, max_side=1024):
    h, w = img.shape[:2]
    scale = max(1.0, max(w, h) / max_side)
    new_w, new_h = int(w / scale), int(h / scale)
    small = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    return gray

def var_of_laplacian(gray):
    return cv2.Laplacian(gray, cv2.CV_64F).var()

def tenengrad(gray):
    gx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    g2 = gx*gx + gy*gy
    return float(np.mean(g2))

def fft_highfreq_energy(gray, cutoff_ratio=0.1):
    f = np.fft.fft2(gray)
    fshift = np.fft.fftshift(f)
    mag = np.abs(fshift)

    h, w = gray.shape
    cx, cy = w//2, h//2
    rx, ry = int(w*cutoff_ratio/2), int(h*cutoff_ratio/2)

    mask = np.ones_like(mag, dtype=bool)
    mask[cy-ry:cy+ry, cx-rx:cx+rx] = False
    energy = float(np.mean(mag[mask]))
    return energy
