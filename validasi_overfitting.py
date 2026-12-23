"""Pemeriksaan outlier, overfitting, dan validasi berurutan waktu (Tabel 5.2 dan Tabel 5.19 skripsi).
Letakkan di folder kramat_motor_bi (sejajar dengan folder model/), lalu jalankan: python validasi_overfitting.py
"""
import warnings
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from model.random_forest import prepare_features, FEATURES

warnings.filterwarnings('ignore')
raw = pd.read_csv('dataset_penjualan_kramat_motor.csv')

print('== Kualitas data ==')
print('NULL per kolom:\n', raw.isna().sum().to_string())
print('Baris ganda (periode+produk):', raw.duplicated(['periode', 'produk']).sum())
print('Nilai negatif:', int((raw[['harga', 'stok', 'terjual']] < 0).sum().sum()), '| terjual > stok:', int((raw.terjual > raw.stok).sum()))
for c in ['harga', 'stok', 'terjual']:
    q1, q3 = raw[c].quantile([.25, .75]); iqr = q3 - q1
    n = int(((raw[c] < q1 - 1.5 * iqr) | (raw[c] > q3 + 1.5 * iqr)).sum())
    print(f'Outlier IQR {c}: {n} baris ({n / len(raw) * 100:.1f}%)')

d = raw.rename(columns={'produk': 'Produk', 'kategori': 'Kategori', 'harga': 'Harga', 'stok': 'Stok', 'terjual': 'Terjual'})
d['periode_date'] = pd.to_datetime(d['periode'])
d = prepare_features(d).dropna(subset=FEATURES + ['Terjual'])
tr, te = d[d.periode_date < '2026-01-01'], d[d.periode_date >= '2026-01-01']
print('\n== Latih vs uji (Tabel 5.19) ==', len(tr), len(te))
configs = {'max_depth=None, min_samples_leaf=1 (dipakai)': dict(),
           'max_depth=8': dict(max_depth=8), 'max_depth=5': dict(max_depth=5),
           'min_samples_leaf=3': dict(min_samples_leaf=3), 'min_samples_leaf=5': dict(min_samples_leaf=5)}
for name, kw in configs.items():
    m = RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1, oob_score=not kw, **kw).fit(tr[FEATURES], tr.Terjual)
    ptr, pte = m.predict(tr[FEATURES]), np.maximum(0, m.predict(te[FEATURES]))
    print(f'{name:48s} latih MAE {mean_absolute_error(tr.Terjual, ptr):.2f} R2 {r2_score(tr.Terjual, ptr):.4f} | '
          f'uji MAE {mean_absolute_error(te.Terjual, pte):.2f} RMSE {mean_squared_error(te.Terjual, pte) ** .5:.2f} R2 {r2_score(te.Terjual, pte):.4f}'
          + (f' | OOB R2 {m.oob_score_:.4f}' if not kw else ''))

print('\n== Validasi berurutan waktu (rolling-origin) ==')
d = d.sort_values('periode_date')  # urutan baris memengaruhi bootstrap; disamakan dengan hitungan di skripsi
months = sorted(d.periode_date.unique()); rows = []
for k in range(6, len(months)):
    a, b = d[d.periode_date < months[k]], d[d.periode_date == months[k]]
    p = np.maximum(0, RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1).fit(a[FEATURES], a.Terjual).predict(b[FEATURES]))
    rows.append((str(months[k])[:7], mean_absolute_error(b.Terjual, p), mean_squared_error(b.Terjual, p) ** .5, r2_score(b.Terjual, p)))
r = pd.DataFrame(rows, columns=['bulan', 'MAE', 'RMSE', 'R2']); print(r.round(3).to_string(index=False)); print(r[['MAE', 'RMSE', 'R2']].mean().round(3).to_string())