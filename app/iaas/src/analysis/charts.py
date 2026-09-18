# src/analysis/charts.py

import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def crear_grafica(
    tabla,
    columna_dimension,
    columna_valores,
    titulo,
    tipo="barras",
    mostrar=None,
    carpeta_salida="data/charts"
):
    """
    Genera gráficas automáticamente a partir
    de una tabla de frecuencia.

    Parámetros:
    ----------
    tabla : DataFrame
    columna_dimension : str
    columna_valores : str
    titulo : str
    tipo : str
        - barras
        - barras_horizontal
        - pastel
        - linea
    carpeta_salida : str

    Retorna:
    -------
    ruta_imagen : str
    """

    # Crear carpeta si no existe
    os.makedirs(carpeta_salida, exist_ok=True)

    # Eliminar fila TOTAL si existe
    tabla = tabla[
        tabla[columna_dimension] != "TOTAL"
    ].copy()


    # =========================
    # COLORES
    # =========================

    COLOR_PRINCIPAL = (
        105 / 255,
        25 / 255,
        49 / 255
    )

    COLOR_SECUNDARIO = (
        221 / 255,
        201 / 255,
        163 / 255
    )

    COLOR_TERCIARIO = (
        152 / 255,
        152 / 255,
        154 / 255
    )

    COLORES_PASTEL = [
        COLOR_PRINCIPAL,
        COLOR_SECUNDARIO,
        COLOR_TERCIARIO
    ]

    # Datos
    etiquetas = tabla[columna_dimension]
    valores = tabla[columna_valores]

    if tabla.empty or len(valores) == 0:

        return None


    # Crear figura
    plt.figure(figsize=(10, 6))

    # =========================
    # BARRAS
    # =========================
    if tipo == "barras":

        barras = plt.bar(
            etiquetas,
            valores,
            color=COLOR_PRINCIPAL)
        
        # Total
        total = valores.sum()

        # Mostrar porcentajes
        for barra in barras:

            altura = barra.get_height()

            # ==========================
            # TEXTO A MOSTRAR
            # ==========================
            if mostrar == "porcentaje":

                valor_texto = (
                    f"{(altura / total * 100):.1f}%"
                )

            else:

                valor_texto = f"{int(altura)}"

            # ==========================
            # INSERTAR TEXTO
            # ==========================
            plt.text(
                barra.get_x() + barra.get_width() / 2,
                altura,
                valor_texto,
                ha="center",
                va="bottom",
                fontsize=9
            )

        # Espacio superior
        plt.ylim(0, max(valores) * 1.15)

        plt.xticks(rotation=0, ha="center")

        plt.ylabel(columna_valores)        
        
        # Sin grid
        plt.grid(False)

        # Obtener eje
        ax = plt.gca()
        # Quitar bordes
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_visible(False)
       
        # Fondo transparente
        fig = plt.gcf()

        fig.patch.set_alpha(0)

        ax.set_facecolor("none")

    # =========================
    # BARRAS HORIZONTALES
    # =========================
    elif tipo == "barras_horizontal":

        barras_horizontal = plt.barh(
            etiquetas,
            valores,
            color=COLOR_PRINCIPAL)        
        
        total = valores.sum()

        # Mostrar valores
        for barra in barras_horizontal:

            ancho = barra.get_width()

            # ==========================
            # TEXTO A MOSTRAR
            # ==========================
            if mostrar == "porcentaje":

                valor_texto = (
                    f"{(ancho / total * 100):.1f}%"
                )

            else:

                valor_texto = f"{int(ancho)}"

            plt.text(
                ancho,
                barra.get_y() + barra.get_height() / 2,
                valor_texto,
                va="center",
                fontsize=9
            )

        # Espacio lateral
        plt.xlim(0, max(valores) * 1.15)

        plt.xlabel(columna_valores)

        plt.grid(axis="x", alpha=0.3)
        
        # Sin grid
        plt.grid(False)

        # Quitar bordes
        ax = plt.gca()

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_visible(False)


        # Fondo transparente
        fig = plt.gcf()

        fig.patch.set_alpha(0)

        ax.set_facecolor("none")

    # =========================
    # PASTEL
    # =========================
    elif tipo == "pastel":

        plt.pie(
            valores,
            labels=etiquetas,
            autopct="%1.1f%%",
            colors=COLORES_PASTEL
        )

    # =========================
    # LÍNEA
    # =========================
    elif tipo == "linea":

        plt.plot(
            etiquetas,
            valores,
            marker="o",
            color=COLOR_PRINCIPAL
        )

        plt.xticks(rotation=45, ha="right")

        plt.ylabel(columna_valores)

    # =========================
    # PIRÁMIDE POBLACIONAL
    # =========================
    elif tipo == "piramide_poblacional":

        # Eliminar fila TOTAL
        tabla = tabla[
            tabla[columna_dimension] != "TOTAL"
        ].copy()

        # Detectar columnas sexo
        columnas_numericas = [
            col for col in tabla.columns
            if col not in [
                columna_dimension,
                "TOTAL"
            ]
        ]

        # Validar al menos 2 columnas
        if len(columnas_numericas) < 2:

            return None

            # raise ValueError(
            #     "La pirámide requiere mínimo 2 columnas numéricas"
            # )

        # Tomar primeras 2 columnas
        col_izquierda = columnas_numericas[0]
        col_derecha = columnas_numericas[1]

        # Valores
        izquierda = (
            tabla[col_izquierda] * -1
        )

        derecha = tabla[col_derecha]

        y = range(len(tabla))

        # =========================
        # BARRAS
        # =========================
        plt.barh(
            y,
            izquierda,
            color=COLOR_PRINCIPAL,
            label=col_izquierda
        )

        plt.barh(
            y,
            derecha,
            color=COLOR_SECUNDARIO,
            label=col_derecha
        )

        # =========================
        # ETIQUETAS EJE Y
        # =========================
        plt.yticks(
            y,
            tabla[columna_dimension]
        )

        # =========================
        # VALORES ABSOLUTOS
        # =========================
        ax = plt.gca()

        ticks = ax.get_xticks()
        #LIENA AGREGADA
        ax.set_xticks(ticks)

        ax.set_xticklabels(
            [abs(int(tick)) for tick in ticks]
        )

        # =========================
        # LÍNEA CENTRAL
        # =========================
        plt.axvline(
            x=0,
            color="black",
            linewidth=1
        )

        # =========================
        # PORCENTAJES
        # =========================
        total = (
            tabla[col_izquierda].sum() +
            tabla[col_derecha].sum()
        )

        # Etiquetas izquierda
        for i, valor in enumerate(izquierda):

            porcentaje = (
                abs(valor) / total * 100
            )

            plt.text(
                valor - 0.3,
                i,
                f"{porcentaje:.1f}%",
                va="center",
                ha="right",
                fontsize=8
            )

        # Etiquetas derecha
        for i, valor in enumerate(derecha):

            porcentaje = (
                valor / total * 100
            )

            plt.text(
                valor + 0.3,
                i,
                f"{porcentaje:.1f}%",
                va="center",
                fontsize=8
            )

        # =========================
        # ESTILO
        # =========================
        plt.legend()

        plt.grid(False)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_visible(False)
        ax.spines["bottom"].set_visible(False)

    else:
        raise ValueError(
            f"Tipo de gráfica no soportado: {tipo}"
        )

    # Título
    #plt.title(titulo)

    # Ajustar layout
    plt.tight_layout()
    
    # Quitar bordes
    ax = plt.gca()

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)

    # Fondo transparente
    fig = plt.gcf()

    fig.patch.set_alpha(0)

    ax.set_facecolor("none")        

    # Nombre archivo seguro
    nombre_archivo = (
        titulo
        .replace(" ", "_")
        .replace("/", "_")
        .upper()
    )

    ruta_imagen = (
        f"{carpeta_salida}/{nombre_archivo}.png"
    )

    # Guardar
    plt.savefig(
        ruta_imagen,
        dpi=300,
        bbox_inches="tight",
        transparent=True
    )

    # Cerrar figura
    plt.close()

    return ruta_imagen