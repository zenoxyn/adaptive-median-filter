import base64
import os
import time

import cv2
import numpy as np
import pandas as pd
from flask import Flask, jsonify, render_template, request, send_from_directory

from core import (
    adaptive_median_filter,
    add_salt_pepper_noise,
    calculate_metrics,
    standard_median_filter,
    to_gray,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(BASE_DIR, 'dataset')
OUTPUT_DIR = os.path.join(BASE_DIR, 'output')

DATASETS = [
    {'id': 'lenna', 'name': 'Lenna', 'file': 'lenna.bmp'},
    {'id': 'fingerprint', 'name': 'Fingerprint', 'file': 'fingerprint.bmp'},
    {'id': 'mri_brain', 'name': 'MRI Brain', 'file': 'mri_brain.bmp'},
    {'id': 'cameraman', 'name': 'Cameraman', 'file': 'cameraman.bmp'},
]

# Batas ukuran sisi maksimal untuk gambar upload agar AMF tidak terlalu lama.
MAX_IMAGE_SIDE = 512

app = Flask(__name__)


def encode_png_data_url(gray_img):
    ok, buf = cv2.imencode('.png', gray_img)
    if not ok:
        raise RuntimeError('Gagal encode gambar ke PNG.')
    b64 = base64.b64encode(buf.tobytes()).decode('ascii')
    return f'data:image/png;base64,{b64}'


def load_dataset_gray(dataset_id):
    entry = next((d for d in DATASETS if d['id'] == dataset_id), None)
    if entry is None:
        return None, None
    path = os.path.join(DATASET_DIR, entry['file'])
    img = cv2.imread(path)
    if img is None:
        return None, None
    return to_gray(img), entry['name']


def resize_if_needed(gray_img, max_side=MAX_IMAGE_SIDE):
    h, w = gray_img.shape[:2]
    longest = max(h, w)
    if longest <= max_side:
        return gray_img, False
    scale = max_side / longest
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))
    resized = cv2.resize(gray_img, (new_w, new_h), interpolation=cv2.INTER_AREA)
    return resized, True


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/datasets')
def api_datasets():
    items = []
    for d in DATASETS:
        path = os.path.join(DATASET_DIR, d['file'])
        img = cv2.imread(path)
        if img is None:
            continue
        gray = to_gray(img)
        h, w = gray.shape[:2]
        items.append({
            'id': d['id'],
            'name': d['name'],
            'file': d['file'],
            'width': int(w),
            'height': int(h),
            'preview': encode_png_data_url(gray),
        })
    return jsonify({'datasets': items})


@app.route('/api/denoise', methods=['POST'])
def api_denoise():
    try:
        noise_pct = float(request.form.get('noise', 20))
    except ValueError:
        return jsonify({'error': 'Nilai noise tidak valid.'}), 400
    noise_pct = max(1.0, min(90.0, noise_pct))
    noise_amount = noise_pct / 100.0

    try:
        smf_kernel = int(request.form.get('smf_kernel', 3))
    except ValueError:
        smf_kernel = 3
    if smf_kernel not in (3, 5, 7, 9):
        smf_kernel = 3

    try:
        amf_smax = int(request.form.get('amf_smax', 7))
    except ValueError:
        amf_smax = 7
    if amf_smax not in (5, 7, 9, 11):
        amf_smax = 7

    seed_raw = request.form.get('seed', '')
    seed = int(seed_raw) if seed_raw.strip().isdigit() else 42

    uploaded = request.files.get('image')
    dataset_id = request.form.get('dataset', 'lenna')

    was_resized = False
    if uploaded and uploaded.filename:
        file_bytes = np.frombuffer(uploaded.read(), dtype=np.uint8)
        decoded = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
        if decoded is None:
            return jsonify({'error': 'File gambar tidak dapat dibaca.'}), 400
        gray = to_gray(decoded)
        gray, was_resized = resize_if_needed(gray)
        image_label = uploaded.filename
    else:
        gray, image_label = load_dataset_gray(dataset_id)
        if gray is None:
            return jsonify({'error': f'Dataset "{dataset_id}" tidak ditemukan.'}), 404

    noisy = add_salt_pepper_noise(gray, noise_amount, seed=seed)
    noisy_mse, noisy_psnr = calculate_metrics(gray, noisy)

    t0 = time.perf_counter()
    smf = standard_median_filter(noisy, smf_kernel)
    smf_time = (time.perf_counter() - t0) * 1000.0
    smf_mse, smf_psnr = calculate_metrics(gray, smf)

    t0 = time.perf_counter()
    amf = adaptive_median_filter(noisy, Smax=amf_smax)
    amf_time = (time.perf_counter() - t0) * 1000.0
    amf_mse, amf_psnr = calculate_metrics(gray, amf)

    h, w = gray.shape[:2]

    return jsonify({
        'image_name': image_label,
        'width': int(w),
        'height': int(h),
        'resized': was_resized,
        'params': {
            'noise_pct': noise_pct,
            'smf_kernel': smf_kernel,
            'amf_smax': amf_smax,
            'seed': seed,
        },
        'images': {
            'original': encode_png_data_url(gray),
            'noisy': encode_png_data_url(noisy),
            'smf': encode_png_data_url(smf),
            'amf': encode_png_data_url(amf),
        },
        'metrics': {
            'noisy': {
                'mse': round(noisy_mse, 4),
                'psnr': round(noisy_psnr, 4),
            },
            'smf': {
                'label': f'SMF {smf_kernel}x{smf_kernel}',
                'mse': round(smf_mse, 4),
                'psnr': round(smf_psnr, 4),
                'time_ms': round(smf_time, 3),
            },
            'amf': {
                'label': f'AMF (Smax={amf_smax})',
                'mse': round(amf_mse, 4),
                'psnr': round(amf_psnr, 4),
                'time_ms': round(amf_time, 3),
            },
        },
    })


@app.route('/api/results')
def api_results():
    csv_path = os.path.join(OUTPUT_DIR, 'results.csv')
    if not os.path.exists(csv_path):
        return jsonify({'available': False, 'rows': [], 'summary': []})

    df = pd.read_csv(csv_path)
    rows = df.to_dict(orient='records')

    summary_df = (
        df.groupby('Method')[['MSE', 'PSNR', 'Time (ms)']]
        .mean()
        .reset_index()
    )
    summary = summary_df.to_dict(orient='records')

    by_noise_df = (
        df.groupby(['Noise Level (%)', 'Method'])[['MSE', 'PSNR', 'Time (ms)']]
        .mean()
        .reset_index()
    )
    by_noise = by_noise_df.to_dict(orient='records')

    grafik_dir = os.path.join(OUTPUT_DIR, 'grafik')
    grafik_files = sorted(os.listdir(grafik_dir)) if os.path.exists(grafik_dir) else []

    analisis_dir = os.path.join(OUTPUT_DIR, 'analisis')
    analisis_charts = sorted(
        f for f in os.listdir(analisis_dir) if f.lower().endswith('.png')
    ) if os.path.exists(analisis_dir) else []

    return jsonify({
        'available': True,
        'rows': rows,
        'summary': summary,
        'by_noise': by_noise,
        'grafik_files': grafik_files,
        'analisis_charts': analisis_charts,
    })


@app.route('/output-files/<path:filename>')
def serve_output_file(filename):
    return send_from_directory(OUTPUT_DIR, filename)


if __name__ == '__main__':
    print('Menjalankan Demo PCD Adaptive Median Filter di http://127.0.0.1:5000')
    app.run(host='127.0.0.1', port=5000, debug=False)
