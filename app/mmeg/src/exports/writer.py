import os
import pandas as pd


def display_sample(df: pd.DataFrame, num_rows: int = 15):
    """Muestra una muestra del resultado en la consola."""
    cols = [
        "ID",
        "FEC_IDE_CASO",
        "FEC_CAP",
        "NOTIFICA_24HRS",
        "ESTATUS",
        "INST_NOT",
    ]
    available_cols = [c for c in cols if c in df.columns]

    print(f"\n--- MUESTRA DE RESULTADOS ({num_rows} registros) ---")
    header_str = " | ".join([f"{c:<14}" for c in available_cols])
    print(header_str)
    print("-" * len(header_str))

    preview = df[available_cols].head(num_rows)
    for _, row in preview.iterrows():
        row_str = " | ".join([f"{str(row.get(c, '')):<14}" for c in available_cols])
        print(row_str)


def save_csv(df: pd.DataFrame, output_path: str) -> str:
    """Guarda el DataFrame procesado en la ruta destino en formato CSV."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    try:
        df.to_csv(output_path, index=False, encoding="utf-8-sig")
        return output_path
    except PermissionError:
        alt_path = output_path.replace(".csv", "_nuevo.csv")
        df.to_csv(alt_path, index=False, encoding="utf-8-sig")
        return alt_path
