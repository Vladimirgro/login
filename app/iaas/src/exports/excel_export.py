import pandas as pd

from openpyxl.drawing.image import Image

from openpyxl.styles import (
    PatternFill,
    Font,
    Border,
    Side
)

from app.iaas.src.analysis.tables import (
    tabla_frecuencia
)

from app.iaas.src.analysis.charts import (
    crear_grafica
)

from app.iaas.src.analysis.pivot import (    
    tabla_pivote
)


def exportar_tablas_excel(
    df,
    tablas_config,
    archivo_salida
):

    with pd.ExcelWriter(
        archivo_salida,
        engine="openpyxl"
    ) as writer:
        
        # =====================================
        # ESTILOS
        # =====================================

        COLOR_ENCABEZADO = "691C31"

        fill_encabezado = PatternFill(
            start_color=COLOR_ENCABEZADO,
            end_color=COLOR_ENCABEZADO,
            fill_type="solid"
        )

        font_blanca = Font(
            color="FFFFFF",
            bold=True
        )

        # =====================================
        # BORDES
        # =====================================

        borde_delgado = Side(
            style="thin",
            color="000000"
        )

        border_tabla = Border(
            left=borde_delgado,
            right=borde_delgado,
            top=borde_delgado,
            bottom=borde_delgado
        )

        # =====================================
        # RECORRER CONFIGURACIONES
        # =====================================
        for i, config in enumerate(tablas_config):

            # =====================================
            # GENERAR TABLA
            # =====================================

            tipo_tabla = config.get(
                "tipo_tabla",
                "frecuencia"
            )


            # TABLA FRECUENCIA
            # ==========================
            if tipo_tabla == "frecuencia":

                tabla = tabla_frecuencia(
                    df,
                    columna=config["columna"],
                    nombre_dimension=config.get(
                        "nombre_dimension"
                    ),
                    nombre_casos=config.get(
                        "nombre_casos",
                        "IAAS NOTIFICADAS"
                    ),
                    ordenar=config.get(
                        "ordenar",
                        False
                    ),
                    ascending=config.get(
                        "ascending",
                        False
                    ),
                    reemplazos=config.get(
                        "reemplazos"
                    ),
                    orden_personalizado=config.get(
                        "orden_personalizado"
                    )
                )
                
                if tabla.empty:

                    continue

            # ==========================
            # TABLA PIVOTE
            # ==========================
            elif tipo_tabla == "pivote":

                tabla = tabla_pivote(
                    df,
                    filas=config["filas"],
                    columnas=config["columnas"],
                    valores=config.get("valores"),
                    aggfunc=config.get(
                        "aggfunc",
                        "size"
                    ),
                    fill_value=config.get(
                        "fill_value",
                        0
                    ),
                    nombre_filas=config.get(
                        "nombre_filas"
                    ),
                    nombre_columnas=config.get(
                        "nombre_columnas"
                    ),
                    nombre_total=config.get(
                        "nombre_total",
                        "TOTAL"
                    ),
                    incluir_total=config.get(
                        "incluir_total",
                        True
                    ),
                    ordenar=config.get(
                        "ordenar",
                        False
                    ),
                    ascending=config.get(
                        "ascending",
                        False
                    ),
                    orden_personalizado=config.get(
                        "orden_personalizado"
                    ),
                    reemplazos_filas=config.get(
                        "reemplazos_filas"
                    ),
                    reemplazos_columnas=config.get(
                        "reemplazos_columnas"
                    )
                )

                if tabla.empty:

                    continue

            else:

                raise ValueError(
                    f"Tipo tabla no soportado: {tipo_tabla}"
                )



            # =====================================
            # NOMBRE HOJA
            # =====================================
            nombre_hoja = config.get(
                "hoja",
                f"Tabla_{i+1}"
            )

            # Excel máximo 31 caracteres
            nombre_hoja = nombre_hoja[:31]

            # =====================================
            # EXPORTAR TABLA
            # =====================================
            tabla.to_excel(
                writer,
                sheet_name=nombre_hoja,
                startrow=1,
                index=False
            )

            ws = writer.sheets[nombre_hoja]

            # =====================================
            # ESTILO ENCABEZADO
            # =====================================

            for cell in ws[2]:

                cell.fill = fill_encabezado
                cell.font = font_blanca

            # =====================================
            # TITULO
            # =====================================
            ws.cell(
                row=1,
                column=1,
                value=config["titulo"]
            )


            # =====================================
            # CREAR GRAFICA
            # =====================================
            if tipo_tabla == "frecuencia":

                ruta_grafica = crear_grafica(
                    tabla=tabla,
                    columna_dimension=config.get(
                        "nombre_dimension",
                        config["columna"]
                    ),
                    columna_valores=config.get(
                        "nombre_casos",
                        "IAAS NOTIFICADAS"
                    ),
                    titulo=config["titulo"],
                    tipo=config.get(
                        "grafica",
                        "barras"
                    ),
                    mostrar=config.get(
                        "mostrar",
                        "porcentaje"
                    )
                )
                

            elif tipo_tabla == "pivote":

                ruta_grafica = crear_grafica(

                    tabla=tabla,

                    # Campo dimensión (eje Y)
                    columna_dimension=config.get(
                        "nombre_filas",
                        config["filas"]
                    ),

                    # TOTAL para pivotes
                    columna_valores=config.get(
                        "nombre_total",
                        "TOTAL"
                    ),

                    titulo=config.get(
                        "titulo"
                    ),

                    # Tipo gráfica dinámica
                    tipo=config.get(
                        "grafica",
                        "piramide_poblacional"
                    ),

                    mostrar=config.get(
                        "mostrar",
                        "valor"
                    )
                )


            # =====================================
            # INSERTAR IMAGEN
            # =====================================
            
            if ruta_grafica:
                img = Image(ruta_grafica)

                # Ajustar tamaño
                img.width = 300
                img.height = 300

                # Posición gráfica
                ws.add_image(
                    img,
                    "F2"
                )

            # =====================================
            # AJUSTAR ANCHO COLUMNAS
            # =====================================
            for column_cells in ws.columns:

                longitud_maxima = 0

                columna = column_cells[0].column_letter

                for cell in column_cells:

                    try:
                        if len(str(cell.value)) > longitud_maxima:
                            longitud_maxima = len(str(cell.value))

                    except:
                        pass

                ancho_ajustado = longitud_maxima + 5

                ws.column_dimensions[
                    columna
                ].width = ancho_ajustado

            
            # =====================================
            # ESTILO FILA TOTAL
            # =====================================
            fila_total_excel = len(tabla) + 2

            for cell in ws[fila_total_excel]:

                cell.fill = fill_encabezado
                cell.font = font_blanca


            # =====================================
            # BORDES TABLA
            # =====================================

            fila_inicio_tabla = 2

            fila_fin_tabla = len(tabla) + 2

            columna_fin = ws.max_column

            for fila in ws.iter_rows(
                min_row=fila_inicio_tabla,
                max_row=fila_fin_tabla,
                min_col=1,
                max_col=columna_fin
            ):

                for cell in fila:

                    cell.border = border_tabla

    print("Excel exportado correctamente")