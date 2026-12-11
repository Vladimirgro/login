from typing import List, Dict, Any
import pandas as pd


def compute_estatus_stats(df: pd.DataFrame, total_rows: int) -> List[List[Any]]:
    """Genera filas de datos para la tabla de Estatus de Casos."""
    rows = []
    if "ESTATUS" in df.columns:
        estatus_counts = df["ESTATUS"].fillna("NO ESPECIFICADO").value_counts()
        for e_name, e_cnt in estatus_counts.items():
            e_pct = f"{(e_cnt / total_rows * 100):.1f}%" if total_rows > 0 else "0.0%"
            rows.append([str(e_name), int(e_cnt), e_pct])

    rows.append(["Total", total_rows, "100.0%"])
    return rows


def compute_diag_egre_stats(df: pd.DataFrame, total_rows: int) -> List[List[Any]]:
    """Genera filas de datos para la tabla de Diagnóstico de Egreso de Casos."""
    rows = []
    if "DIAG_EG_SUBGPO1" in df.columns:
        diag_counts = df["DIAG_EG_SUBGPO1"].fillna("NO ESPECIFICADO").value_counts()
        for d_name, d_cnt in diag_counts.items():
            d_pct = f"{(d_cnt / total_rows * 100):.1f}%" if total_rows > 0 else "0.0%"
            rows.append([str(d_name), int(d_cnt), d_pct])

    rows.append(["Total", total_rows, "100.0%"])
    return rows


def compute_inst_not_stats(df: pd.DataFrame, total_rows: int) -> List[List[Any]]:
    """Genera filas de datos para la tabla de Casos por Institución Notificante (INST_NOT)."""
    rows = []
    col = "INST_NOT_MODIF" if "INST_NOT_MODIF" in df.columns else "INST_NOT"
    if col in df.columns:
        inst_counts = df[col].fillna("NO ESPECIFICADO").value_counts()
        for i_name, i_cnt in inst_counts.items():
            i_pct = f"{(i_cnt / total_rows * 100):.1f}%" if total_rows > 0 else "0.0%"
            rows.append([str(i_name), int(i_cnt), i_pct])

    rows.append(["Total", total_rows, "100.0%"])
    return rows


def compute_abiertos_inst_not_stats(
    df_abiertos: pd.DataFrame, total_abiertos: int
) -> List[List[Any]]:
    """Genera filas de datos para la tabla de Casos Abiertos por Institución Notificante (INST_NOT)."""
    rows = []
    col = "INST_NOT_MODIF" if "INST_NOT_MODIF" in df_abiertos.columns else "INST_NOT"
    if col in df_abiertos.columns and total_abiertos > 0:
        abiertos_inst_counts = df_abiertos[col].fillna("NO ESPECIFICADO").value_counts()
        for i_name, i_cnt in abiertos_inst_counts.items():
            i_pct = (
                f"{(i_cnt / total_abiertos * 100):.1f}%"
                if total_abiertos > 0
                else "0.0%"
            )
            rows.append([str(i_name), int(i_cnt), i_pct])

    rows.append(["Total", total_abiertos, "100.0%"])
    return rows


def compute_uni_not_stats(df: pd.DataFrame, total_rows: int) -> List[List[Any]]:
    """Genera filas de datos para la tabla de Casos por Unidad Notificante (UNI_NOT)."""
    rows = []
    if "UNI_NOT" in df.columns:
        uni_counts = df["UNI_NOT"].fillna("NO ESPECIFICADO").value_counts()
        for u_name, u_cnt in uni_counts.items():
            u_pct = f"{(u_cnt / total_rows * 100):.1f}%" if total_rows > 0 else "0.0%"
            rows.append([str(u_name), int(u_cnt), u_pct])

    rows.append(["Total", total_rows, "100.0%"])
    return rows


def compute_abiertos_uni_not_stats(
    df_abiertos: pd.DataFrame, total_abiertos: int
) -> List[List[Any]]:
    """Genera filas de datos para la tabla de Casos Abiertos por Unidad Notificante (UNI_NOT)."""
    rows = []
    if "UNI_NOT" in df_abiertos.columns and total_abiertos > 0:
        abiertos_uni_counts = (
            df_abiertos["UNI_NOT"].fillna("NO ESPECIFICADO").value_counts()
        )
        for u_name, u_cnt in abiertos_uni_counts.items():
            u_pct = (
                f"{(u_cnt / total_abiertos * 100):.1f}%"
                if total_abiertos > 0
                else "0.0%"
            )
            rows.append([str(u_name), int(u_cnt), u_pct])

    rows.append(["Total", total_abiertos, "100.0%"])
    return rows


def compute_oportunidad_24h_stats(df: pd.DataFrame, total_rows: int) -> List[List[Any]]:
    """Genera filas de datos para la tabla de Oportunidad de Notificación en Plataforma (24 Horas)."""
    if "NOTIFICA_24HRS" in df.columns:
        d_num = pd.to_numeric(df["NOTIFICA_24HRS"], errors="coerce")
        en_24h_cnt = int(d_num.isin([0, 1]).sum())
        despues_24h_cnt = int((~d_num.isin([0, 1])).sum())
    else:
        en_24h_cnt, despues_24h_cnt = 0, 0

    pct_en_24h = f"{(en_24h_cnt / total_rows * 100):.1f}%" if total_rows > 0 else "0.0%"
    pct_despues_24h = (
        f"{(despues_24h_cnt / total_rows * 100):.1f}%" if total_rows > 0 else "0.0%"
    )

    return [
        ["Casos notificados en 24 horas en plataforma", en_24h_cnt, pct_en_24h],
        [
            "Casos notificados después de 24 horas en plataforma",
            despues_24h_cnt,
            pct_despues_24h,
        ],
        ["Total", en_24h_cnt + despues_24h_cnt, "100.0%"],
    ]


def build_institution_stats(
    df_group: pd.DataFrame, df_group_abiertos: pd.DataFrame
) -> Dict[str, Any]:
    """Construye las 4 tablas estadísticas para el grupo o institución actual."""
    total_filtrados = len(df_group)
    total_abiertos = len(df_group_abiertos)

    return {
        "total_filtrados": total_filtrados,
        "estatus_rows": compute_estatus_stats(df_group, total_filtrados),
        "inst_rows": compute_inst_not_stats(df_group, total_filtrados),
        "abiertos_inst_rows": compute_abiertos_inst_not_stats(
            df_group_abiertos, total_abiertos
        ),
        "uni_rows": compute_uni_not_stats(df_group, total_filtrados),
        "abiertos_uni_rows": compute_abiertos_uni_not_stats(
            df_group_abiertos, total_abiertos
        ),
        "oportunidad_rows": compute_oportunidad_24h_stats(df_group, total_filtrados),
        "diag_rows": compute_diag_egre_stats(df_group, total_filtrados),
    }
