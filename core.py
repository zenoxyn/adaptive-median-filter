"""Fungsi inti pemrosesan citra untuk project Adaptive Median Filter (AMF) vs Standard Median Filter (SMF).

Modul ini dipakai bersama oleh:
  - main.py    : eksperimen batch (menghasilkan output/results.csv)
  - app.py     : web demo interaktif (Flask)

Tujuannya supaya logika filter hanya ada di satu tempat.
"""

import cv2
import numpy as np
from skimage.metrics import mean_squared_error, peak_signal_noise_ratio
from skimage.util import random_noise


def add_salt_pepper_noise(image, amount, seed=None):
    """Menambahkan noise salt & pepper ke citra grayscale.

    amount : rasio piksel yang_dirusak (0..1)
    seed   : seed RNG agar hasil reproducible
    """
    if seed is not None:
        np.random.seed(seed)
    noisy = random_noise(image, mode='s&p', amount=amount)
    noisy = np.array(255 * noisy, dtype=np.uint8)
    return noisy


def standard_median_filter(image, kernel_size):
    """Standard Median Filter (OpenCV)."""
    if kernel_size % 2 == 0:
        kernel_size += 1
    return cv2.medianBlur(image, kernel_size)


def adaptive_median_filter(img, Smax=7):
    """Adaptive Median Filter (Gonzalez & Woods, Stage A / Stage B)."""
    img = img.copy()
    # Cast ke int32 agar operasi selisih (Zxy - Zmax) tidak overflow uint8.
    padded = np.pad(img.astype(np.int32), pad_width=Smax // 2, mode='edge')
    output = np.zeros_like(img)

    rows, cols = img.shape

    for i in range(rows):
        for j in range(cols):

            window_size = 3

            while True:

                half = window_size // 2

                local = padded[
                    i + Smax // 2 - half: i + Smax // 2 + half + 1,
                    j + Smax // 2 - half: j + Smax // 2 + half + 1
                ]

                Zmin = np.min(local)
                Zmax = np.max(local)
                Zmed = np.median(local)
                Zxy = padded[i + Smax // 2, j + Smax // 2]

                A1 = Zmed - Zmin
                A2 = Zmed - Zmax

                # Stage A
                if A1 > 0 and A2 < 0:

                    B1 = Zxy - Zmin
                    B2 = Zxy - Zmax

                    # Stage B
                    if B1 > 0 and B2 < 0:
                        output[i, j] = Zxy
                    else:
                        output[i, j] = Zmed

                    break

                else:
                    window_size += 2

                    if window_size > Smax:
                        output[i, j] = Zmed
                        break

    return output.astype(np.uint8)


def calculate_metrics(original, filtered):
    """Hitung MSE dan PSNR antara citra asli dan citra hasil filter."""
    mse = float(mean_squared_error(original, filtered))
    psnr = float(peak_signal_noise_ratio(original, filtered))
    return mse, psnr


def to_gray(image_bgr):
    """Ubah citra BGR (OpenCV) menjadi grayscale uint8."""
    if image_bgr.ndim == 2:
        return image_bgr
    return cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
