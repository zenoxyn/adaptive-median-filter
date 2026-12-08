# Standard vs Adaptive Median Filter

**Comparing SMF and AMF for removing salt & pepper noise from digital images, with batch experiments, automated analysis, and an interactive Flask demo.**

<div align="center">

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?logo=flask&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?logo=opencv&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?logo=numpy&logoColor=white)
![scikit-image](https://img.shields.io/badge/scikit--image-F7931E?logo=scikitlearn&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?logo=pandas&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-11557C?logo=plotly&logoColor=white)

</div>

## Overview

A Digital Image Processing (PCD) course project that compares the **Standard Median Filter (SMF 3×3)** with the **Adaptive Median Filter (AMF)** on images corrupted by **salt & pepper noise**. Performance is measured with **MSE**, **PSNR (dB)**, and **computation time (ms)** across multiple images and noise levels.

## Features

### 1. Batch experiments (`main.py`)

- Tests 4 standard grayscale images: `Lenna`, `Fingerprint`, `MRI Brain`, and `Cameraman`
- Adds salt & pepper noise at **20%** and **40%**
- Compares **SMF 3×3** and **AMF (`Smax=7`)** on MSE, PSNR, and time
- Saves comparison visuals to `output/grafik/` and numeric data to `output/results.csv`

### 2. Analysis and charts (`analysis.py`)

- Builds summary tables of average results per method and noise level
- Generates per-image and aggregate charts (PSNR, MSE, and time vs. noise level) in `output/analisis/`
- Prints automatic insights to the terminal

### 3. Interactive web demo (`app.py`)

- **Interactive playground**: pick an image from the dataset or upload your own, then adjust noise level (5–80%), SMF kernel size (3×3 / 5×5 / 7×7), AMF `Smax` (5 / 7 / 9), and random seed
- **4-panel view with zoom**: Original, Noisy, SMF, and AMF side by side (click to enlarge)
- **Real-time metric comparison**: tables and bar charts for MSE, PSNR, and execution time
- **Experiment results and theory tabs**: loads `output/results.csv`, shows the analysis chart gallery, and summarizes SMF vs. AMF

## How the Methods Work

### Standard Median Filter (SMF)

Replaces **every pixel** with the median of a fixed window (e.g. 3×3). It is very fast, but clean pixels are altered too, so fine detail and edges get slightly blurred. At high noise (≥ 40%) a 3×3 window still leaves visible noise specks.

### Adaptive Median Filter (AMF)

Uses a window that grows from 3×3 up to `Smax` (default 7×7) in two stages:

- **Stage A**: checks whether the local median (`Zmed`) is not noise (`Zmin < Zmed < Zmax`). If it is still noise, the window grows by 2 until `Smax`.
- **Stage B**: checks whether the center pixel (`Zxy`) is not noise (`Zmin < Zxy < Zmax`). If clean, the original pixel is kept; if corrupted, it is replaced with `Zmed`.

This preserves edges and handles dense noise far better than SMF, at the cost of higher computation time.

## Sample Results

Average performance across the 4 test images (from `output/results.csv`):

| Noise Level | Method | Avg. MSE | Avg. PSNR (dB) |
| ----------- | ------ | -------- | -------------- |
| 20% | SMF 3×3 | 1593.79 | 22.75 |
| 20% | AMF | 1577.63 | **24.18** |
| 40% | SMF 3×3 | 2941.40 | 15.62 |
| 40% | AMF | **2083.27** | **22.09** |

At high noise (**40%**), AMF gives much better image quality, with an average PSNR gain of **+6.47 dB** over SMF 3×3. SMF 3×3 remains far faster (under 0.1 ms per image).

## Tech Stack

| Purpose | Technology |
| ------- | ---------- |
| Language | Python |
| Web server | Flask |
| Image processing | OpenCV, NumPy |
| Noise and metrics | scikit-image (noise generation, MSE, PSNR) |
| Data and charts | Pandas, Matplotlib |
| Frontend | HTML, CSS, vanilla JavaScript (no external framework) |

## Getting Started

**Prerequisite:** Python 3.10 or later (a virtual environment is recommended)

```bash
git clone https://github.com/<username>/adaptive-median-filter.git
cd adaptive-median-filter
pip install -r requirements.txt
```

### Run the web demo

```bash
python app.py
```

Then open `http://127.0.0.1:5000`.

### Re-run batch experiments and analysis (optional)

To regenerate `output/results.csv`, `output/grafik/`, and `output/analisis/`:

```bash
python main.py
python analysis.py
```

## Project Structure

```text
.
├── app.py                  # Flask server for the interactive demo
├── core.py                 # Core module (noise, SMF, AMF, MSE/PSNR metrics)
├── main.py                 # Batch experiment script (writes output/results.csv)
├── analysis.py             # Analysis and summary chart script
├── requirements.txt        # Python dependencies
├── dataset/                # Test images (lenna, fingerprint, mri_brain, cameraman)
├── output/
│   ├── results.csv         # Batch experiment data
│   ├── grafik/             # 4-panel comparisons per image and noise level
│   └── analisis/           # Summary charts and CSV tables
├── templates/
│   └── index.html          # Demo main page
└── static/
    ├── style.css           # Web UI styling
    └── app.js              # Frontend interactivity
```

## Author

**Novanda Ega Arenta**
Informatics Engineering student, Universitas Negeri Surabaya (UNESA)