import os

import matplotlib.pyplot as plt
import pandas as pd


# =========================================================
# KONFIGURASI DASAR
# =========================================================

# Root project (agar script bisa dijalankan dari folder mana pun).
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Daftar file CSV yang dicoba saat program dijalankan.
# Program akan memakai file pertama yang tersedia.
CSV_CANDIDATES = [
    os.path.join(BASE_DIR, 'results.csv'),
    os.path.join(BASE_DIR, 'output', 'results.csv'),
]

# Folder keluaran untuk grafik dan tabel ringkasan.
OUTPUT_DIR = os.path.join(BASE_DIR, 'output', 'analisis')

# Metode yang akan dibandingkan di grafik dan tabel.
METHOD_ORDER = ['SMF 3x3', 'AMF']


def ensure_dirs():
    # Membuat folder output jika belum ada.
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def find_csv_path():
    # Mencari lokasi CSV yang benar agar program fleksibel.
    for path in CSV_CANDIDATES:
        if os.path.exists(path):
            return path
    return None


def load_data(csv_path):
    # Membaca CSV dan memastikan tipe data numerik sudah benar.
    df = pd.read_csv(csv_path)
    df['Noise Level (%)'] = pd.to_numeric(df['Noise Level (%)'], errors='coerce').astype(int)
    df['MSE'] = pd.to_numeric(df['MSE'], errors='coerce')
    df['PSNR'] = pd.to_numeric(df['PSNR'], errors='coerce')
    df['Time (ms)'] = pd.to_numeric(df['Time (ms)'], errors='coerce')
    return df


def print_summary_tables(df):
    # Menampilkan ringkasan rata-rata per metode ke terminal.
    summary = df.groupby('Method')[['MSE', 'PSNR', 'Time (ms)']].mean().reindex(METHOD_ORDER)
    print('\nRata-rata per metode:')
    print(summary.to_string(float_format=lambda value: f'{value:.4f}'))
    summary.to_csv(os.path.join(OUTPUT_DIR, 'summary_by_method.csv'))
    return summary


def save_noise_summary_tables(df):
    # Menyimpan tabel ringkasan tambahan per noise level untuk analisis lanjutan.
    pivot_mse = df.pivot_table(index='Noise Level (%)', columns='Method', values='MSE', aggfunc='mean').reindex(columns=METHOD_ORDER)
    pivot_psnr = df.pivot_table(index='Noise Level (%)', columns='Method', values='PSNR', aggfunc='mean').reindex(columns=METHOD_ORDER)
    pivot_time = df.pivot_table(index='Noise Level (%)', columns='Method', values='Time (ms)', aggfunc='mean').reindex(columns=METHOD_ORDER)

    pivot_mse.to_csv(os.path.join(OUTPUT_DIR, 'summary_MSE_by_noise.csv'))
    pivot_psnr.to_csv(os.path.join(OUTPUT_DIR, 'summary_PSNR_by_noise.csv'))
    pivot_time.to_csv(os.path.join(OUTPUT_DIR, 'summary_Time_ms_by_noise.csv'))


def plot_metrics_per_image(df):
    # Membuat grafik per citra untuk tiga metrik utama.
    metrics = ['PSNR', 'MSE', 'Time (ms)']

    for image_name in df['Image'].unique():
        image_df = df[df['Image'] == image_name].copy()
        noise_levels = sorted(image_df['Noise Level (%)'].unique())

        for metric in metrics:
            plt.figure(figsize=(9, 6))

            # Plot semua metode pada grafik yang sama agar mudah dibandingkan.
            for method in METHOD_ORDER:
                method_df = image_df[image_df['Method'] == method].set_index('Noise Level (%)').reindex(noise_levels)
                plt.plot(noise_levels, method_df[metric], marker='o', linewidth=2, label=method)

            plt.title(f'{image_name} - Noise Level vs {metric}')
            plt.xlabel('Noise Level (%)')
            plt.ylabel(metric)
            plt.grid(True, linestyle='--', alpha=0.5)
            plt.legend()
            plt.tight_layout()

            file_name = f"{image_name}_{metric.replace(' ', '_').replace('(', '').replace(')', '')}.png"
            plt.savefig(os.path.join(OUTPUT_DIR, file_name), dpi=150)
            plt.close()


def plot_metrics_aggregated(df):
    # Membuat grafik rata-rata seluruh citra sebagai gambaran umum performa metode.
    metrics = ['PSNR', 'MSE', 'Time (ms)']
    averaged = df.groupby(['Method', 'Noise Level (%)'])[metrics].mean().reset_index()
    noise_levels = sorted(averaged['Noise Level (%)'].unique())

    for metric in metrics:
        plt.figure(figsize=(9, 6))

        for method in METHOD_ORDER:
            method_df = averaged[averaged['Method'] == method].set_index('Noise Level (%)').reindex(noise_levels)
            plt.plot(noise_levels, method_df[metric], marker='o', linewidth=2, label=method)

        plt.title(f'Rata-rata seluruh citra - Noise Level vs {metric}')
        plt.xlabel('Noise Level (%)')
        plt.ylabel(metric)
        plt.grid(True, linestyle='--', alpha=0.5)
        plt.legend()
        plt.tight_layout()

        file_name = f"aggregate_{metric.replace(' ', '_').replace('(', '').replace(')', '')}.png"
        plt.savefig(os.path.join(OUTPUT_DIR, file_name), dpi=150)
        plt.close()


def print_insights(df):
    # Analisis sederhana untuk memberikan insight otomatis di terminal.
    mean_by_method = df.groupby('Method')[['MSE', 'PSNR', 'Time (ms)']].mean()

    best_psnr_method = mean_by_method['PSNR'].idxmax()
    lowest_mse_method = mean_by_method['MSE'].idxmin()
    fastest_method = mean_by_method['Time (ms)'].idxmin()

    print('\nInsight otomatis:')
    print(f'- Metode dengan PSNR terbaik rata-rata: {best_psnr_method}')
    print(f'- Metode dengan MSE terendah rata-rata: {lowest_mse_method}')
    print(f'- Metode tercepat rata-rata: {fastest_method}')

    # Analisis pada noise tinggi untuk melihat metode yang lebih tahan gangguan.
    high_noise = df[df['Noise Level (%)'] >= 40]
    high_noise_psnr = high_noise.groupby('Method')['PSNR'].mean()
    if not high_noise_psnr.empty:
        best_high_noise_method = high_noise_psnr.idxmax()
        if best_high_noise_method == 'AMF':
            print('- AMF memiliki kualitas citra terbaik pada noise tinggi.')
        else:
            print(f'- Pada noise tinggi, metode terbaik untuk PSNR adalah {best_high_noise_method}.')

    # Analisis tren PSNR terhadap noise.
    psnr_trend = df.groupby('Noise Level (%)')['PSNR'].mean().sort_index()
    if psnr_trend.is_monotonic_decreasing:
        print('- PSNR cenderung menurun saat noise meningkat.')
    else:
        print('- PSNR tidak selalu menurun secara konsisten, tetapi tren umumnya dapat dianalisis dari grafik.')

    # Analisis waktu komputasi metode SMF dan AMF.
    smf_methods = df[df['Method'].str.contains('SMF', case=False, na=False)]
    smf_time = smf_methods['Time (ms)'].mean()
    amf_time = df[df['Method'] == 'AMF']['Time (ms)'].mean()
    if smf_time < amf_time:
        print('- SMF memiliki waktu komputasi tercepat dibanding AMF.')
    else:
        print('- AMF lebih cepat atau setara dengan SMF berdasarkan rata-rata waktu komputasi.')


def main():
    # Menyiapkan folder keluaran.
    ensure_dirs()

    # Mencari file CSV yang tersedia.
    csv_path = find_csv_path()
    if csv_path is None:
        print('File CSV tidak ditemukan. Pastikan results.csv tersedia di folder proyek atau output/results.csv.')
        return

    # Membaca data hasil penelitian.
    df = load_data(csv_path)

    # Menampilkan dan menyimpan ringkasan rata-rata per metode.
    print_summary_tables(df)
    save_noise_summary_tables(df)

    # Membuat semua grafik yang diminta.
    plot_metrics_per_image(df)
    plot_metrics_aggregated(df)

    # Menampilkan insight otomatis di terminal.
    print_insights(df)

    print(f'\nSemua grafik dan tabel ringkasan telah disimpan di folder: {OUTPUT_DIR}')


if __name__ == '__main__':
    main()
