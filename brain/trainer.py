"""
brain/trainer.py — Entrenador offline del Modelo de Veto IA (ARGOS V2)

Pipeline:
  1. Carga todos los archivos  dataset_argos_features_YYYYMMDD.csv
  2. Valida y limpia el dataset
  3. Entrena XGBClassifier con validación cruzada estratificada 5-fold
  4. Guarda el modelo en brain/model_veto.pkl

Uso (desde la raíz del proyecto, con el venv activo):
    python -m brain.trainer

Requisitos mínimos para entrenar:
    30+ operaciones (filas en el CSV con etiqueta W/L)

Optimizaciones del modelo para baja latencia de inferencia (< 10ms):
  - max_depth=4:    árbol poco profundo → menos nodos recorridos en inferencia
  - n_estimators=300: balance entre capacidad y velocidad
  - n_jobs=-1:     entrenamiento paralelo (solo en fase de fit, no en predict)
  - El modelo se compila en C++ internamente por XGBoost → predict en 2-7ms
"""

import glob
import os
import sys
from datetime import datetime

try:
    import numpy as np
    import pandas as pd
    import joblib
    from sklearn.model_selection import StratifiedKFold, cross_val_score
    from sklearn.metrics import classification_report, roc_auc_score
    from xgboost import XGBClassifier
except ImportError as e:
    print(f"❌ Dependencia faltante: {e}")
    print("   Instala con:  pip install xgboost scikit-learn pandas joblib")
    sys.exit(1)

from brain.features import NOMBRES_FEATURES

# ── Constantes ─────────────────────────────────────────────────────────────────
DATASET_GLOB  = os.path.join("data", "dataset_argos_features_*.csv")
MODEL_PATH    = os.path.join(os.path.dirname(__file__), "model_veto.pkl")
FEATURE_COLS  = NOMBRES_FEATURES + ["direccion_enc"]   # 21 entradas al modelo
SEED          = 42
N_CV_FOLDS    = 5
MIN_MUESTRAS  = 30


# ── Funciones del pipeline ─────────────────────────────────────────────────────

def cargar_datasets() -> "pd.DataFrame":
    """Carga y concatena todos los CSV diarios de features."""
    archivos = sorted(glob.glob(DATASET_GLOB))
    if not archivos:
        print(f"❌ No se encontraron archivos '{DATASET_GLOB}'")
        print(f"   Genera datos operando el bot y reportando resultados (W/L).")
        sys.exit(1)

    dfs = []
    for ruta in archivos:
        df = pd.read_csv(ruta)
        dfs.append(df)
        print(f"   📄 {os.path.basename(ruta)}: {len(df)} filas")

    df_total = pd.concat(dfs, ignore_index=True)
    print(f"\n📦 Total bruto: {len(df_total)} muestras ({len(archivos)} archivo(s))")
    return df_total


def preparar_xy(df: "pd.DataFrame"):
    """Limpia el dataset y separa features / etiquetas."""
    df = df.dropna(subset=FEATURE_COLS + ["etiqueta"])
    df = df[df["etiqueta"].isin([0, 1])].copy()

    if len(df) < MIN_MUESTRAS:
        print(
            f"❌ Solo {len(df)} muestras válidas. "
            f"Necesitas al menos {MIN_MUESTRAS} para entrenar."
        )
        sys.exit(1)

    X = df[FEATURE_COLS].values.astype(np.float64)
    y = df["etiqueta"].values.astype(int)

    n_win  = int(y.sum())
    n_loss = int((1 - y).sum())
    print(
        f"📊 Muestras limpias: {len(df)} "
        f"| W={n_win} | L={n_loss} "
        f"| Ratio W/L: {n_win / max(n_loss, 1):.2f}"
    )
    return X, y


def entrenar_modelo(X, y) -> "XGBClassifier":
    """Entrena XGBoost con CV y devuelve el modelo ajustado al dataset completo."""
    # Compensar desbalance de clases automáticamente
    n_neg = (y == 0).sum()
    n_pos = (y == 1).sum()
    scale_pw = n_neg / max(n_pos, 1)

    modelo = XGBClassifier(
        n_estimators=300,
        max_depth=4,           # profundidad controlada → inferencia rápida
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=scale_pw,
        eval_metric="logloss",
        use_label_encoder=False,
        random_state=SEED,
        n_jobs=-1,
    )

    print("\n🔄 Validación cruzada estratificada...")
    cv = StratifiedKFold(n_splits=N_CV_FOLDS, shuffle=True, random_state=SEED)
    scores = cross_val_score(modelo, X, y, cv=cv, scoring="roc_auc")
    print(f"   ROC-AUC {N_CV_FOLDS}-fold: {scores.mean():.4f} ± {scores.std():.4f}")

    print("\n🚀 Entrenando modelo final sobre dataset completo...")
    modelo.fit(X, y)

    y_pred = modelo.predict(X)
    y_prob = modelo.predict_proba(X)[:, 1]
    print(f"   ROC-AUC (train): {roc_auc_score(y, y_prob):.4f}")
    print("\n" + classification_report(y, y_pred, target_names=["Loss (0)", "Win (1)"]))

    return modelo


def mostrar_importancia(modelo, top_n: int = 10) -> None:
    """Muestra las features más influyentes según XGBoost."""
    importancias = modelo.feature_importances_
    pares = sorted(
        zip(FEATURE_COLS, importancias),
        key=lambda x: x[1],
        reverse=True
    )[:top_n]

    print(f"\n📊 Top {top_n} features más importantes:")
    for nombre, imp in pares:
        barra = "█" * int(imp * 50)
        print(f"   {nombre:<18} {imp:.4f}  {barra}")


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"🧠 ARGOS — Entrenador IA v1.0  |  {datetime.now():%Y-%m-%d %H:%M:%S}\n")
    print("─" * 60)

    df     = cargar_datasets()
    X, y   = preparar_xy(df)
    modelo = entrenar_modelo(X, y)

    mostrar_importancia(modelo)

    joblib.dump(modelo, MODEL_PATH)
    print(f"\n💾 Modelo guardado → {MODEL_PATH}")
    print(
        "\n✅ Para activarlo en el bot:"
        "\n   Reinicia ARGOS. El validador cargará el .pkl automáticamente."
        f"\n   Umbral de veto activo: configura IA_UMBRAL_VETO en config.py "
        "\n   (por defecto 0.65 = bloquea operaciones con P(Win) < 65%)"
    )
