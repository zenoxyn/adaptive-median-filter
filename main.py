import cv2
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
import time
import os

from core import (
    adaptive_median_filter,
    add_salt_pepper_noise,
    calculate_metrics,
    standard_median_filter,
)

# =========================================
# DATASET
# =========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

images = {
    'Lenna': os.path.join(BASE_DIR, 'dataset', 'lenna.bmp'),
    'Fingerprint': os.path.join(BASE_DIR, 'dataset', 'fingerprint.bmp'),
    'MRI Brain': os.path.join(BASE_DIR, 'dataset', 'mri_brain.bmp'),
    'Cameraman': os.path.join(BASE_DIR, 'dataset', 'cameraman.bmp')
}

OUTPUT_DIR = os.path.join(BASE_DIR, 'output')

noise_levels = [0.2, 0.4]

results = []

# Pastikan direktori output ada
os.makedirs(os.path.join(OUTPUT_DIR, 'grafik'), exist_ok=True)

# =========================================
# MAIN PROCESS
# =========================================

for image_name, path in images.items():

    print(f'Processing {image_name}...')

    image = cv2.imread(path)

    if image is None:
        print(f'Image not found: {path}')
        continue

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    for noise in noise_levels:

        noisy = add_salt_pepper_noise(gray, noise)

        # =========================================
        # SMF 3x3
        # =========================================

        start = time.time()
        smf3 = standard_median_filter(noisy, 3)
        smf3_time = (time.time() - start) * 1000

        smf3_mse, smf3_psnr = calculate_metrics(gray, smf3)

        # =========================================
        # AMF
        # =========================================

        start = time.time()
        amf = adaptive_median_filter(noisy, Smax=7)
        amf_time = (time.time() - start) * 1000

        amf_mse, amf_psnr = calculate_metrics(gray, amf)

        # =========================================
        # SAVE RESULT
        # =========================================

        results.append([
            image_name,
            int(noise * 100),
            'SMF 3x3',
            smf3_mse,
            smf3_psnr,
            smf3_time
        ])

        results.append([
            image_name,
            int(noise * 100),
            'AMF',
            amf_mse,
            amf_psnr,
            amf_time
        ])

        # =========================================
        # VISUALISASI
        # =========================================

        plt.figure(figsize=(12, 8))

        plt.subplot(2, 2, 1)
        plt.imshow(gray, cmap='gray')
        plt.title('Original')
        plt.axis('off')

        plt.subplot(2, 2, 2)
        plt.imshow(noisy, cmap='gray')
        plt.title(f'Noise {int(noise*100)}%')
        plt.axis('off')

        plt.subplot(2, 2, 3)
        plt.imshow(smf3, cmap='gray')
        plt.title('SMF 3x3')
        plt.axis('off')

        plt.subplot(2, 2, 4)
        plt.imshow(amf, cmap='gray')
        plt.title('AMF')
        plt.axis('off')

        plt.tight_layout()

        plt.savefig(
            os.path.join(OUTPUT_DIR, 'grafik', f'{image_name}_{int(noise*100)}.png')
        )

        plt.close()

# =========================================
# SAVE CSV
# =========================================

columns = [
    'Image',
    'Noise Level (%)',
    'Method',
    'MSE',
    'PSNR',
    'Time (ms)'
]

results_df = pd.DataFrame(results, columns=columns)

results_df.to_csv(os.path.join(OUTPUT_DIR, 'results.csv'), index=False)

print('\nDone!')
print(results_df)
