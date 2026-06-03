from flask import Blueprint, render_template, g, redirect, url_for, request, jsonify, current_app, session
from flask_login import login_required, current_user
from ..utils.decorators import role_required, permission_required
from ..models.role import Permission
import pandas as pd
import datetime
import calendar
import math
import numpy as np

gastos_bp = Blueprint('gastos', __name__)




def gt_prepara_Df(df, inst):

        #Quita columnas
    # columnas_a_quitar = ['centro_costos_codigo', 'item_relevante', 'mes', 'anio', 'origen']
    # df_gastos_filtrado = df.drop(columns=columnas_a_quitar, errors='ignore')

    if inst == "ppto":
        # cambia nombres
        df_gastos_filtrado = df.rename(columns={
            'centro_costos': 'Gerencia',
            'moneda_informe': 'Moneda',
            'compania': 'Compañía',
            'origen': 'Origen',
            'item_relevante': 'Item Relevante',
            'valor_real_mensual': 'Real Mensual',
            'valor_ppto_mensual': 'Ppto. Mensual',
            'valor_diferencia_mensual': 'Diferencia Mensual',
            'diferencia_porcentual_mensual': 'Diferencia Porcentual Mensual',
            'valor_real_ytd': 'Real YTD',
            'valor_ppto_ytd': 'Ppto. YTD',
            'valor_diferencia_ytd': 'Diferencia YTD',
            'diferencia_porcentual_ytd': 'Diferencia Porcentual YTD',
            'mes': 'Mes',
            'anio': 'Año',
        })
        # print("después de cambiar nombres")
        # print(df_gastos_filtrado)
    elif inst == "O66":
        # cambia nombres
        df_gastos_filtrado = df.rename(columns={
            'centro_costos': 'Gerencia',
            'moneda_informe': 'Moneda',
            'compania': 'Compañía',
            'origen': 'Origen',
            'item_relevante': 'Item Relevante',
            'valor_real_mensual': 'Real Mensual',
            'valor_O66_mensual': 'O6+6 Mensual',
            'valor_diferencia_mensual': 'Diferencia Mensual',
            'diferencia_porcentual_mensual': 'Diferencia Porcentual Mensual',
            'valor_real_ytd': 'Real YTD',
            'valor_O66_ytd': 'O6+6 YTD',
            'valor_diferencia_ytd': 'Diferencia YTD',
            'diferencia_porcentual_ytd': 'Diferencia Porcentual YTD',
            'mes': 'Mes',
            'anio': 'Año',

        })


    return df_gastos_filtrado

def trae_datos(inst, filtro):
    anio_actual = datetime.datetime.today().year
    mes_actual = datetime.datetime.today().month

    if inst == "Ppto":
        if filtro == "":

            #Comentar si es test
            from app.databricks.services.gastos_service import GastosService
            service = GastosService()
            df_gastos_realvppto = service.get_gastos_realvppto_noit()
            #Comentar si es test

            #Filtros
            df_gastos_realvppto = df_gastos_realvppto[df_gastos_realvppto['anio'] == anio_actual]
            df_gastos_realvppto = df_gastos_realvppto[df_gastos_realvppto['mes'] == mes_actual]
            # df_gastos_realvppto = df_gastos_realvppto[df_gastos_realvppto['origen'] == 'Interno']
            return df_gastos_realvppto
        
        if filtro == "Gerencia":

            #Comentar si es test
            from app.databricks.services.gastos_service import GastosService
            service = GastosService()
            df_gastos_realvppto = service.get_gastos_realvppto()
            #Comentar si es test

            #Filtros
            # df_gastos_realvppto = df_gastos_realvppto[df_gastos_realvppto['anio'] == 2025]
            # df_gastos_realvppto = df_gastos_realvppto[df_gastos_realvppto['mes'] == 9]
            # df_gastos_realvppto = df_gastos_realvppto[df_gastos_realvppto['origen'] == 'Interno']

            return df_gastos_realvppto
    elif inst == "O66":
        if filtro == "":

            #Comentar si es test
            from app.databricks.services.gastos_service import GastosService
            service = GastosService()
            df_gastos_realvO66 = service.get_gastos_realvo66_noit()
            #Comentar si es test


            #Filtros
            df_gastos_realvO66 = df_gastos_realvO66[df_gastos_realvO66['anio'] == anio_actual]
            df_gastos_realvO66 = df_gastos_realvO66[df_gastos_realvO66['mes'] == mes_actual]
            # df_gastos_realvO66 = df_gastos_realvO66[df_gastos_realvO66['origen'] == 'Interno']

            return df_gastos_realvO66
        
        if filtro == "Gerencia":

            #Comentar si es test
            from app.databricks.services.gastos_service import GastosService
            service = GastosService()
            df_gastos_realvO66 = service.get_gastos_realvo66()
            #Comentar si es test


            #Filtros
            # df_gastos_realvO66 = df_gastos_realvO66[df_gastos_realvO66['anio'] == 2025]
            # df_gastos_realvO66 = df_gastos_realvO66[df_gastos_realvO66['mes'] == 9]
            # df_gastos_realvO66 = df_gastos_realvO66[df_gastos_realvO66['origen'] == 'Interno']

            return df_gastos_realvO66

def filtra_por_gerencia(df, gerencia):
    df = df[df["centro_costos"] == gerencia]
    return df

def filtra_por_periodo(df, periodo):
    anio, mes = periodo.split("-")
    df = df[df['anio'] == int(anio)]
    df = df[df['mes'] == int(mes)]

    return df


def valores_tarjeta(df_gastos, inst):
    # print(df_gastos)
    if 'nivel' in df_gastos.columns:
        df_gastos = df_gastos[df_gastos['nivel'] == 1]
        df_gastos = df_gastos[df_gastos['Origen'] == "Interno"]

    #Suma de real y presupuesto MTD
    suma_valor_real_mensual = df_gastos['Real Mensual'].sum()
    suma_valor_real_ytd = df_gastos['Real YTD'].sum()

    if inst == 'ppto':
        suma_valor_ppto66_mensual = df_gastos['Ppto. Mensual'].sum()
        suma_valor_ppto66_ytd = df_gastos['Ppto. YTD'].sum()
    elif inst == 'o66':
        suma_valor_ppto66_mensual = df_gastos['O6+6 Mensual'].sum()
        suma_valor_ppto66_ytd = df_gastos['O6+6 YTD'].sum()


    #Funciones de tiempo
    hoy = datetime.date.today()
    dia_actual = hoy.day
    dias_mes = calendar.monthrange(hoy.year, hoy.month)[1]

    dia_del_anio_actual = hoy.timetuple().tm_yday
    fecha_ultimo_dia_mes = datetime.date(hoy.year, hoy.month, dias_mes)
    dia_ultimo_dia_mes_en_anio = fecha_ultimo_dia_mes.timetuple().tm_yday


    # Valores mes y ytd

    # valor_ppto66_acumulado = suma_valor_ppto66_mensual / dias_mes * dia_actual
    valor_ppto66_acumulado = suma_valor_ppto66_mensual / 30 * 30 #test: si fuera 2025-09-31

    # valor_ppto66_acumulado = suma_valor_ppto66_ytd / dia_ultimo_dia_mes_en_anio * dia_del_anio_actual
    valor_ppto66_acumulado_ytd = suma_valor_ppto66_ytd / 273 * 273 #test: si fuera 2025-09-31


    #trunca los valores
    suma_valor_real_mensual = int(suma_valor_real_mensual/1000)
    valor_ppto66_acumulado = int(valor_ppto66_acumulado/1000)
    suma_valor_real_ytd = int(suma_valor_real_ytd/1000)
    valor_ppto66_acumulado_ytd = int(valor_ppto66_acumulado_ytd/1000)

    # print(suma_valor_real_mensual)
    # print(suma_valor_ppto66_mensual)
    # print(hoy)
    # print(dia_actual)
    # print(dias_mes)
    # print(valor_ppto_acumulado)
    return suma_valor_real_mensual, valor_ppto66_acumulado, suma_valor_real_ytd, valor_ppto66_acumulado_ytd


def waterfall_chart(df, inst, valor_real_mensual, valor_acumulado):

    df = df[df['nivel'] == 1]

    df_int = df[df['Origen'] == 'Interno']

    result_int = df_int.groupby("Gerencia", as_index=False)["Diferencia Mensual"].sum()

    df_dist = df[df['Origen'] == 'Distribuible']

    result_dist = df_dist.groupby("Origen", as_index=False)["Diferencia Mensual"].sum()
    result_dist = result_dist.rename(columns={"Origen": "Gerencia"})

    result = pd.concat([result_int, result_dist], ignore_index=True)
    result = result.sort_values(by="Diferencia Mensual", ascending=False)
    # print("el union")
    # print(result)

    et_final = 'Real Mensual'
    if inst == 'Ppto':
        et_inicio = 'Ppto MTD'
        valor_inicio = valor_acumulado
    elif inst == 'O66':
        et_inicio = 'O6+6 MTD'
        valor_inicio = valor_acumulado


    valor_inicio = int(round(float(valor_inicio))) 
    valor_real_mensual = int(round(float(valor_real_mensual))) 

    ceco = [et_inicio] + result["Gerencia"].tolist() + [et_final]
    valores = [valor_inicio] + result["Diferencia Mensual"].tolist() + [valor_real_mensual]
    output = {"ceco": ceco, "valores": valores}

    # output = {
    #     "etapas": ["Inicio", "Ventas", "Costos", "Gastos", "Impuestos", "Resultado Final"],
    #     "valores": [5000, 3000, -2000, -1000, -500, 0]  # 0 se recalcula en JS
    # }

    # print(output)


    return output

def obtener_periodos(df):
    serie_periodo = pd.to_datetime(
        dict(year=df["anio"], month=df["mes"], day=1)
    )
    
    lista_periodos = (
        serie_periodo
        .dt.strftime("%Y-%m")      # Convierte a string 'YYYY-MM'
        .drop_duplicates()         # Obtiene los valores únicos
        .sort_values(ascending=False) # ⬅️ Usa el método de ordenamiento de la Serie
        .to_list()                 # Convierte la Serie final a lista de Python
    )    
    return lista_periodos

def barras_mensual_chart(df, periodo, inst, origen):
    anio, mes = periodo.split("-")
    anio = int(anio)
    
    df = df[(df["anio"] == anio) & (df["origen"] == origen) & (df["nivel"] == 1)]
    

    df = df[["anio", "mes", "valor_real_mensual", f"valor_{inst}_mensual"]]
    df = df.groupby(["anio", "mes"], as_index=False)[["valor_real_mensual", f"valor_{inst}_mensual"]].sum()

    return df


def barras_acumulada_chart(df, periodo, inst):
    anio, mes = periodo.split("-")
    anio = int(anio)
    
    df = df[(df["anio"] == anio) & (df["nivel"] == 1)]
    df = df[["anio", "mes", "valor_real_ytd", f"valor_{inst}_ytd"]]
    df = df.groupby(["anio", "mes"], as_index=False)[["valor_real_ytd", f"valor_{inst}_ytd"]].sum()
    return df

def calcula_totales (df, periodo, inst):
    # try:
    #     anio, mes = periodo.split("-")
    #     anio = int(anio)
    # except:
    #     hoy = datetime.date.today()
    #     anio = hoy.year

    sum_cols = ["valor_real_mensual", f"valor_{inst}_mensual", "valor_diferencia_mensual", "valor_real_ytd", f"valor_{inst}_ytd", "valor_diferencia_ytd"]
    group_cols = ["moneda_informe", "mes", "anio", "origen"]
    # group_cols = [col for col in df.columns if col not in sum_cols]

    df = df[(df["nivel"] == 1)]
    df = df.groupby(group_cols, as_index=False)[sum_cols].sum()
    # df["diferencia_porcentual_mensual"] = (df["valor_real_mensual"] - df[f"valor_{inst}_mensual"]) / df[f"valor_{inst}_mensual"]
    df["diferencia_porcentual_mensual"] = df.apply(
    lambda row: 0 if row[f"valor_{inst}_mensual"] == 0 else (row["valor_real_mensual"] - row[f"valor_{inst}_mensual"]) / row[f"valor_{inst}_mensual"],
    axis=1)
    # df["diferencia_porcentual_ytd"] = (df["valor_real_ytd"] - df[f"valor_{inst}_ytd"]) / df[f"valor_{inst}_ytd"]
    df["diferencia_porcentual_ytd"] = df.apply(
    lambda row: 0 if row[f"valor_{inst}_ytd"] == 0 else (row["valor_real_ytd"] - row[f"valor_{inst}_ytd"]) / row[f"valor_{inst}_ytd"],
    axis=1)
    df["centro_costos"] = "Total"
    df["item_relevante"] = "Total"

    # print(df)
    return df

def transformar_a_porcentaje(df, campos, decimales):
    for campo in campos:
        def convertir(val):
            # Detectar NaN, None o cadenas vacías
            if pd.isna(val) or str(val).strip().lower() in ["nan", "none", "", "null", "-"]:
                return "-"
            try:
                return f"{round(float(val) * 100, decimales)}%"
            except Exception:
                return "-"
        df[campo] = df[campo].apply(convertir)
    return df



def truncar_decimales(df, campos, decimales):
    for campo in campos:
        df[campo] = df[campo].apply(
            lambda x: int(round(float(x), decimales)) if pd.notna(x) and pd.api.types.is_number(x) else x
        )
    return df

def dividemil(df, campos):
    for campo in campos:
        def safe_dividir(valor):
            try:
                return int(round(float(valor) / 1000))
            except Exception:
                return "-"  # o valor si prefieres
        df[campo] = df[campo].apply(safe_dividir)#.astype("Int64")  # <- tipo entero nativo de pandas
    return df


def reemplazar_none_por_guion(df, columnas):
    for col in columnas:
        df[col] = df[col].apply(lambda x: "-" if x is None else x)
    return df

def ordenar_por_compania(df):

    # Orden personalizado
    orden_personalizado = pd.DataFrame({
        "Compañía": ["MLP", "CEN", "ANT", "CMZ"],
        "Orden": [1, 2, 3, 4]
    })

    # Hacer el merge con el orden
    df_ordenado = df.merge(orden_personalizado, on="Compañía", how="left")

    # Ordenar según la columna auxiliar
    df_ordenado = df_ordenado.sort_values(by="Orden", na_position="last")

    # Eliminar la columna auxiliar
    df_ordenado = df_ordenado.drop(columns="Orden")

    # Resetear índice si lo deseas
    df_ordenado = df_ordenado.reset_index(drop=True)

    return df_ordenado


def limpiar_campos(df, campos):
    """
    Reemplaza valores NaN, None, vacíos o 'null' por '-' en las columnas indicadas.
    Mantiene el resto de los valores sin modificar.
    """
    for campo in campos:
        def convertir(val):
            # Detectar NaN, None, cadenas vacías o valores tipo 'null'
            if pd.isna(val) or str(val).strip().lower() in ["nan", "none", "", "null", "-"]:
                return "-"
            try:
                return val  # mantener el valor original
            except Exception:
                return "-"
        df[campo] = df[campo].apply(convertir)
    return df

@gastos_bp.route('/gastos')
@login_required
@permission_required(Permission.VER_DASHBOARD.value)
def mostrar_reporte_gastos():


    # from app.databricks.services.gastos_service import GastosService
    # service = GastosService()
    # df_gastos_realvppto = service.get_gastos_realvppto()

    df_gastos_realvppto = trae_datos("Ppto", "")


    totales_tabla = calcula_totales(df_gastos_realvppto, '', 'ppto')


    #Más que nada renombra los campos
    df_gastos_realvppto = gt_prepara_Df(df_gastos_realvppto, "ppto")
    totales_tabla = gt_prepara_Df(totales_tabla, "ppto")
    # print(totales_tabla)
    #-----Inicio tarjeta------- 

    suma_valor_real_mensual, valor_ppto_acumulado, suma_valor_real_ytd, valor_ppto_acumulado_ytd = valores_tarjeta(df_gastos_realvppto,'ppto')
    #-----fin tarjeta-------


    #-----Inicio tabla-------
    ###PPTO
    #Agrupa para la tabla
    columnas_categorias_int = ["Gerencia", "Moneda"]
    columnas_categorias_dis = ["Compañía", "Moneda"]
    columnas_mensuales = ["Real Mensual", "Ppto. Mensual", "Diferencia Mensual", "Diferencia Porcentual Mensual"]
    columnas_ytd = ["Real YTD", "Ppto. YTD", "Diferencia YTD", "Diferencia Porcentual YTD"]




    #Formatea campos
    df_gastos_realvppto['Moneda'] = df_gastos_realvppto['Moneda'].apply(lambda x: 'USD $k' if x == 'USD' else x)

    tb_datos_rvp = transformar_a_porcentaje(df_gastos_realvppto, ['Diferencia Porcentual Mensual', 'Diferencia Porcentual YTD'], decimales=1)
    tb_datos_rvp = dividemil(tb_datos_rvp, ["Real Mensual", "Ppto. Mensual", "Diferencia Mensual", "Real YTD", "Ppto. YTD", "Diferencia YTD"])


    tb_datos_rvp_int = tb_datos_rvp[tb_datos_rvp['Origen'] == 'Interno']

    tb_datos_rvp_int = tb_datos_rvp_int.to_dict(orient='records')



    tb_datos_rvp_dist = tb_datos_rvp[tb_datos_rvp['Origen'] == 'Distribuible']
    tb_datos_rvp_dist = ordenar_por_compania(tb_datos_rvp_dist)
    
    # print(tb_datos_rvp_dist)

    tb_datos_rvp_dist = tb_datos_rvp_dist.to_dict(orient='records')


    totales_tabla['Moneda'] = totales_tabla['Moneda'].apply(lambda x: 'USD $k' if x == 'USD' else x)

    totales_tabla_trunc = transformar_a_porcentaje(totales_tabla, ['Diferencia Porcentual Mensual', 'Diferencia Porcentual YTD'], 1)

    totales_tabla_trunc = dividemil(totales_tabla_trunc, ["Real Mensual", "Ppto. Mensual", "Diferencia Mensual", "Real YTD", "Ppto. YTD", "Diferencia YTD"])

    # print(totales_tabla_trunc)

    totales_tabla_trunc = totales_tabla_trunc.to_dict(orient='records')



    #Actuliza los nombres para la tabla (2 niveles de columnas)
    tb_grupos_columnas_int = [
    {"titulo": "Categorias", "subcolumnas": [{"nombre": c, "etiqueta": c} for c in columnas_categorias_int]},
    {"titulo": "Mensual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" Mensual", "")} for c in columnas_mensuales]},
    {"titulo": "Anual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" YTD", "")} for c in columnas_ytd]}
    ]

    tb_grupos_columnas_dist = [
    {"titulo": "Categorias", "subcolumnas": [{"nombre": c, "etiqueta": c} for c in columnas_categorias_dis]},
    {"titulo": "Mensual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" Mensual", "")} for c in columnas_mensuales]},
    {"titulo": "Anual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" YTD", "")} for c in columnas_ytd]}
    ] 

    #---fin tabla-------

    #---inicio waterfall-------

    # waterfallfig = mostrar_waterfall()
    df_gastos_realvpptowt = df_gastos_realvppto[df_gastos_realvppto['Origen'] == 'Interno']
    waterfallfig = waterfall_chart(df_gastos_realvpptowt, 'Ppto', suma_valor_real_mensual, valor_ppto_acumulado)
    # print(waterfallfig)

    #---fin waterfall-------



    #####Datos O6+6


    # from app.databricks.services.gastos_service import GastosService
    # service = GastosService()
    # df_gastos_realvppto = service.get_gastos_realvppto()

    df_gastos_realvo66 = trae_datos("O66", "")

    totales_tabla_o66 = calcula_totales(df_gastos_realvo66, '', 'O66')


    #Más que nada renombra los campos
    df_gastos_realvo66 = gt_prepara_Df(df_gastos_realvo66, "O66")
    totales_tabla_o66 = gt_prepara_Df(totales_tabla_o66, "O66")

    #-----Inicio tarjeta-------

    suma_valor_real_mensual_o66, valor_o66_acumulado, suma_valor_real_o66_ytd, valor_ppto_acumulado_o66_ytd = valores_tarjeta(df_gastos_realvo66, 'o66')

    #-----fin tarjeta-------


    #-----Inicio tabla-------
    ###PPTO
    #Agrupa para la tabla
    columnas_categorias_int_o66 = ["Gerencia", "Moneda"]
    columnas_categorias_dis_o66 = ["Compañía", "Moneda"]
    columnas_mensuales_o66 = ["Real Mensual", "O6+6 Mensual", "Diferencia Mensual", "Diferencia Porcentual Mensual"]
    columnas_ytd_o66 = ["Real YTD", "O6+6 YTD", "Diferencia YTD", "Diferencia Porcentual YTD"]



    #Formatea campos
    df_gastos_realvo66['Moneda'] = df_gastos_realvo66['Moneda'].apply(lambda x: 'USD $k' if x == 'USD' else x)

    tb_datos_rvp_o66 = transformar_a_porcentaje(df_gastos_realvo66, ['Diferencia Porcentual Mensual', 'Diferencia Porcentual YTD'], 1)
    tb_datos_rvp_o66 = dividemil(tb_datos_rvp_o66, ["Real Mensual", "O6+6 Mensual", "Diferencia Mensual", "Real YTD", "O6+6 YTD", "Diferencia YTD"])

    tb_datos_rvp_int_o66 = tb_datos_rvp_o66[tb_datos_rvp_o66['Origen'] == 'Interno']
    tb_datos_rvp_int_o66 = tb_datos_rvp_int_o66.to_dict(orient='records')

    tb_datos_rvp_dist_o66 = tb_datos_rvp_o66[tb_datos_rvp_o66['Origen'] == 'Distribuible']
    tb_datos_rvp_dist_o66 = ordenar_por_compania(tb_datos_rvp_dist_o66)

    tb_datos_rvp_dist_o66 = tb_datos_rvp_dist_o66.to_dict(orient='records')


    totales_tabla_o66['Moneda'] = totales_tabla_o66['Moneda'].apply(lambda x: 'USD $k' if x == 'USD' else x)

    totales_tabla_o66_trunc = transformar_a_porcentaje(totales_tabla_o66, ['Diferencia Porcentual Mensual', 'Diferencia Porcentual YTD'], 1)
    totales_tabla_o66_trunc = dividemil(totales_tabla_o66_trunc, ["Real Mensual", "O6+6 Mensual", "Diferencia Mensual", "Real YTD", "O6+6 YTD", "Diferencia YTD"])


    totales_tabla_o66_trunc = totales_tabla_o66_trunc.to_dict(orient='records')
    # print(totales_tabla_o66_trunc)


    #Actuliza los nombres para la tabla (2 niveles de columnas)
    tb_grupos_columnas_int_o66 = [
    {"titulo": "Categorias", "subcolumnas": [{"nombre": c, "etiqueta": c} for c in columnas_categorias_int_o66]},
    {"titulo": "Mensual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" Mensual", "")} for c in columnas_mensuales_o66]},
    {"titulo": "Anual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" YTD", "")} for c in columnas_ytd_o66]}
    ]

    tb_grupos_columnas_dist_o66 = [
    {"titulo": "Categorias", "subcolumnas": [{"nombre": c, "etiqueta": c} for c in columnas_categorias_dis_o66]},
    {"titulo": "Mensual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" Mensual", "")} for c in columnas_mensuales_o66]},
    {"titulo": "Anual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" YTD", "")} for c in columnas_ytd_o66]}
    ] 

    #---fin tabla-------

    #---inicio waterfall-------

    # waterfallfig = mostrar_waterfall()
    df_gastos_realvo66wt = df_gastos_realvo66[df_gastos_realvo66['Origen'] == 'Interno']
    waterfallfig_o66 = waterfall_chart(df_gastos_realvo66wt, 'O66', suma_valor_real_mensual_o66, valor_o66_acumulado)
    # print(waterfallfig_o66)

    #---fin waterfall-------



    return render_template(
        'gastos/gastos.html',
        # columnas=tb_columnas_rvp,
        datos_rvp_int=tb_datos_rvp_int,
        datos_rvp_dist=tb_datos_rvp_dist,
        datos_totales_tabla=totales_tabla_trunc,
        grupos_columnas_int=tb_grupos_columnas_int,
        grupos_columnas_dist=tb_grupos_columnas_dist,
        valor_real_mtd=suma_valor_real_mensual,
        valor_ppto_mtd=valor_ppto_acumulado,
        valor_real_ytd=suma_valor_real_ytd,
        valor_ppto_ytd=valor_ppto_acumulado_ytd,
        chart_data_waterfall = waterfallfig,
        # rvpmtdvalor=1,

        datos_rvp_int_o66=tb_datos_rvp_int_o66,
        datos_rvp_dist_o66=tb_datos_rvp_dist_o66,
        datos_totales_o66_tabla=totales_tabla_o66_trunc,
        grupos_columnas_int_o66=tb_grupos_columnas_int_o66,
        grupos_columnas_dist_o66=tb_grupos_columnas_dist_o66,
        valor_real_mtd_o66=suma_valor_real_mensual_o66,
        valor_o66_mtd=valor_o66_acumulado,
        valor_real_ytd_o66=suma_valor_real_o66_ytd,
        valor_o66_ytd=valor_ppto_acumulado_o66_ytd,
        chart_data_waterfall_o66 = waterfallfig_o66

    )






@gastos_bp.route('/gastos-por-gerencia')
@login_required
@permission_required(Permission.VER_DASHBOARD.value)
def mostrar_reporte_por_gerencia():

    anio_actual = datetime.datetime.today().year
    mes_actual = datetime.datetime.today().month

    gerencia = request.args.get("gerencia", "VPST")  # valor del select
    periodo = request.args.get("periodo", f"{anio_actual}-{mes_actual:02d}")  # valor del select

    df_gastos_realvppto = trae_datos("Ppto", "Gerencia")


    #---inicio lista de gerencias y periodos
    lista_gerencias = sorted(df_gastos_realvppto["centro_costos"].dropna().unique().tolist())
    lista_periodos = obtener_periodos(df_gastos_realvppto)
    #---fin lista de gerencias y periodos

    df_gastos_realvppto = filtra_por_gerencia(df_gastos_realvppto, gerencia)
    df_gastos_realvppto_barras = df_gastos_realvppto
    df_gastos_realvppto = filtra_por_periodo(df_gastos_realvppto, periodo)
    # print("datos prueba 2")


    totales_tabla = calcula_totales(df_gastos_realvppto, '', 'ppto')


    #Más que nada renombra los campos
    df_gastos_realvppto = gt_prepara_Df(df_gastos_realvppto, "ppto")
    totales_tabla = gt_prepara_Df(totales_tabla, "ppto")



    # print(totales_tabla)
    #-----Inicio tarjeta-------

    suma_valor_real_mensual, valor_ppto_acumulado, suma_valor_real_ytd, valor_ppto_acumulado_ytd = valores_tarjeta(df_gastos_realvppto,'ppto')
    #-----fin tarjeta-------


    #-----Inicio tabla-------
    ###PPTO
    #Agrupa para la tabla
    columnas_categorias_int = ["Item Relevante", "Moneda"]
    columnas_categorias_dis = ["Compañía", "Moneda"]
    columnas_mensuales = ["Real Mensual", "Ppto. Mensual", "Diferencia Mensual", "Diferencia Porcentual Mensual"]
    columnas_ytd = ["Real YTD", "Ppto. YTD", "Diferencia YTD", "Diferencia Porcentual YTD"]




    #Datos para la tabla

    # tb_columnas_rvp = df_gastos_realvppto.columns.tolist()
    # df_gastos_realvppto_int = df_gastos_realvppto[df_gastos_realvppto['Origen'] == 'Interno']
    # df_gastos_realvppto_dist = df_gastos_realvppto[df_gastos_realvppto['Origen'] == 'Distribuible']
    # print("datos ppto distribuibles para la suma")
    # print(df_gastos_realvppto_dist)
    

    # tb_datos_rvp_int = tb_datos_rvp_int.to_dict(orient='records')
    # tb_datos_rvp_dist = tb_datos_rvp_dist.to_dict(orient='records')


    #Formatea campos
    df_gastos_realvppto['Moneda'] = df_gastos_realvppto['Moneda'].apply(lambda x: 'USD $k' if x == 'USD' else x)

    tb_datos_rvp = transformar_a_porcentaje(df_gastos_realvppto, ['Diferencia Porcentual Mensual', 'Diferencia Porcentual YTD'], 1)
    tb_datos_rvp = dividemil(tb_datos_rvp, ["Real Mensual", "Ppto. Mensual", "Diferencia Mensual", "Real YTD", "Ppto. YTD", "Diferencia YTD"])


    tb_datos_rvp_int = tb_datos_rvp[tb_datos_rvp['Origen'] == 'Interno']

    tb_datos_rvp_int = tb_datos_rvp_int.to_dict(orient='records')



    tb_datos_rvp_dist = tb_datos_rvp[tb_datos_rvp['Origen'] == 'Distribuible']
    tb_datos_rvp_dist = ordenar_por_compania(tb_datos_rvp_dist)

    tb_datos_rvp_dist = tb_datos_rvp_dist.to_dict(orient='records')


    totales_tabla['Moneda'] = totales_tabla['Moneda'].apply(lambda x: 'USD $k' if x == 'USD' else x)

    totales_tabla_trunc = transformar_a_porcentaje(totales_tabla, ['Diferencia Porcentual Mensual', 'Diferencia Porcentual YTD'], 1)
    totales_tabla_trunc = dividemil(totales_tabla_trunc, ["Real Mensual", "Ppto. Mensual", "Diferencia Mensual", "Real YTD", "Ppto. YTD", "Diferencia YTD"])

    totales_tabla_trunc = totales_tabla_trunc.to_dict(orient='records')


    #Actuliza los nombres para la tabla (2 niveles de columnas)
    tb_grupos_columnas_int = [
    {"titulo": "Categorias", "subcolumnas": [{"nombre": c, "etiqueta": c} for c in columnas_categorias_int]},
    {"titulo": "Mensual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" Mensual", "")} for c in columnas_mensuales]},
    {"titulo": "Anual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" YTD", "")} for c in columnas_ytd]}
    ]

    tb_grupos_columnas_dist = [
    {"titulo": "Categorias", "subcolumnas": [{"nombre": c, "etiqueta": c} for c in columnas_categorias_dis]},
    {"titulo": "Mensual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" Mensual", "")} for c in columnas_mensuales]},
    {"titulo": "Anual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" YTD", "")} for c in columnas_ytd]}
    ] 

    #---fin tabla-------

    #---inicio barras-------
    datos_barras_ppto = barras_mensual_chart(df_gastos_realvppto_barras, periodo, 'ppto', 'Interno')
    datos_barras_ppto = datos_barras_ppto.to_dict(orient="list")

    datos_barras_acum_ppto = barras_acumulada_chart(df_gastos_realvppto_barras, periodo, 'ppto')
    datos_barras_acum_ppto = datos_barras_acum_ppto.to_dict(orient="list")

    datos_barras_ppto_dist = barras_mensual_chart(df_gastos_realvppto_barras, periodo, 'ppto', 'Distribuible')
    # print(datos_barras_ppto_dist) 
    datos_barras_ppto_dist = datos_barras_ppto_dist.to_dict(orient="list")

    #---fin barras-------



    #####Datos O6+6


    # from app.databricks.services.gastos_service import GastosService
    # service = GastosService()
    # df_gastos_realvppto = service.get_gastos_realvppto()

    df_gastos_realvo66 = trae_datos("O66", "Gerencia")

    df_gastos_realvo66 = filtra_por_gerencia(df_gastos_realvo66, gerencia)
    df_gastos_realvo66_barras = df_gastos_realvo66
    df_gastos_realvo66 = filtra_por_periodo(df_gastos_realvo66, periodo)

    totales_tabla_o66 = calcula_totales(df_gastos_realvo66, '', 'O66')
 
    #Más que nada renombra los campos
    df_gastos_realvo66 = gt_prepara_Df(df_gastos_realvo66, "O66")
    totales_tabla_o66 = gt_prepara_Df(totales_tabla_o66, "O66")

    #-----Inicio tarjeta-------

    suma_valor_real_mensual_o66, valor_o66_acumulado, suma_valor_real_o66_ytd, valor_ppto_acumulado_o66_ytd = valores_tarjeta(df_gastos_realvo66, 'o66')

    #-----fin tarjeta-------


    #-----Inicio tabla-------
    ###PPTO
    #Agrupa para la tabla
    columnas_categorias_int_o66 = ["Item Relevante", "Moneda"]
    columnas_categorias_dis_o66 = ["Compañía", "Moneda"]
    columnas_mensuales_o66 = ["Real Mensual", "O6+6 Mensual", "Diferencia Mensual", "Diferencia Porcentual Mensual"]
    columnas_ytd_o66 = ["Real YTD", "O6+6 YTD", "Diferencia YTD", "Diferencia Porcentual YTD"]




    #Formatea campos
    df_gastos_realvo66['Moneda'] = df_gastos_realvo66['Moneda'].apply(lambda x: 'USD $k' if x == 'USD' else x)

    tb_datos_rvp_o66 = transformar_a_porcentaje(df_gastos_realvo66, ['Diferencia Porcentual Mensual', 'Diferencia Porcentual YTD'],1)
    tb_datos_rvp_o66 = dividemil(tb_datos_rvp_o66, ["Real Mensual", "O6+6 Mensual", "Diferencia Mensual", "Real YTD", "O6+6 YTD", "Diferencia YTD"])

    tb_datos_rvp_int_o66 = tb_datos_rvp_o66[tb_datos_rvp_o66['Origen'] == 'Interno']
    tb_datos_rvp_int_o66 = tb_datos_rvp_int_o66.to_dict(orient='records')

    tb_datos_rvp_dist_o66 = tb_datos_rvp_o66[tb_datos_rvp_o66['Origen'] == 'Distribuible']
    tb_datos_rvp_dist_o66 = ordenar_por_compania(tb_datos_rvp_dist_o66)
    tb_datos_rvp_dist_o66 = tb_datos_rvp_dist_o66.to_dict(orient='records')


    totales_tabla_o66['Moneda'] = totales_tabla_o66['Moneda'].apply(lambda x: 'USD $k' if x == 'USD' else x)

    totales_tabla_o66_trunc = transformar_a_porcentaje(totales_tabla_o66, ['Diferencia Porcentual Mensual', 'Diferencia Porcentual YTD'], 1)
    totales_tabla_o66_trunc = dividemil(totales_tabla_o66_trunc, ["Real Mensual", "O6+6 Mensual", "Diferencia Mensual", "Real YTD", "O6+6 YTD", "Diferencia YTD"])


    totales_tabla_o66_trunc = totales_tabla_o66_trunc.to_dict(orient='records')
    # print(totales_tabla_o66_trunc)


    #Actuliza los nombres para la tabla (2 niveles de columnas)
    tb_grupos_columnas_int_o66 = [
    {"titulo": "Categorias", "subcolumnas": [{"nombre": c, "etiqueta": c} for c in columnas_categorias_int_o66]},
    {"titulo": "Mensual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" Mensual", "")} for c in columnas_mensuales_o66]},
    {"titulo": "Anual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" YTD", "")} for c in columnas_ytd_o66]}
    ]

    tb_grupos_columnas_dist_o66 = [
    {"titulo": "Categorias", "subcolumnas": [{"nombre": c, "etiqueta": c} for c in columnas_categorias_dis_o66]},
    {"titulo": "Mensual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" Mensual", "")} for c in columnas_mensuales_o66]},
    {"titulo": "Anual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" YTD", "")} for c in columnas_ytd_o66]}
    ] 

    #---fin tabla-------

    #---inicio barras-------
    datos_barras_o66 = barras_mensual_chart(df_gastos_realvo66_barras, periodo, 'O66', 'Interno')
    datos_barras_o66 = datos_barras_o66.to_dict(orient="list")

    
    datos_barras_acum_o66 = barras_acumulada_chart(df_gastos_realvo66_barras, periodo, 'O66')
    datos_barras_acum_o66 = datos_barras_acum_o66.to_dict(orient="list")

    datos_barras_o66_dist = barras_mensual_chart(df_gastos_realvo66_barras, periodo, 'O66', 'Distribuible')
    datos_barras_o66_dist = datos_barras_o66_dist.to_dict(orient="list")


    #---fin barras-------      



    return render_template(
        'gastos/gastos_por_gerencia.html',
        # columnas=tb_columnas_rvp,

        lista_gerencias=lista_gerencias,
        gerencia_seleccionada=gerencia,
        lista_periodos=lista_periodos,
        periodo_seleccionada=periodo,

        datos_rvp_int=tb_datos_rvp_int,
        datos_rvp_dist=tb_datos_rvp_dist,
        datos_totales_tabla=totales_tabla_trunc,
        grupos_columnas_int=tb_grupos_columnas_int,
        grupos_columnas_dist=tb_grupos_columnas_dist,
        valor_real_mtd=suma_valor_real_mensual,
        valor_ppto_mtd=valor_ppto_acumulado,
        valor_real_ytd=suma_valor_real_ytd,
        valor_ppto_ytd=valor_ppto_acumulado_ytd,
        chart_data_barras_ppto = datos_barras_ppto,
        chart_data_acum_barras_ppto = datos_barras_acum_ppto,
        chart_data_barras_ppto_dist = datos_barras_ppto_dist,

        datos_rvp_int_o66=tb_datos_rvp_int_o66,
        datos_rvp_dist_o66=tb_datos_rvp_dist_o66,
        datos_totales_o66_tabla=totales_tabla_o66_trunc,
        grupos_columnas_int_o66=tb_grupos_columnas_int_o66,
        grupos_columnas_dist_o66=tb_grupos_columnas_dist_o66,
        valor_real_mtd_o66=suma_valor_real_mensual_o66,
        valor_o66_mtd=valor_o66_acumulado,
        valor_real_ytd_o66=suma_valor_real_o66_ytd,
        valor_o66_ytd=valor_ppto_acumulado_o66_ytd,
        chart_data_barras_o66 = datos_barras_o66,
        chart_data_acum_barras_o66 = datos_barras_acum_o66,
        chart_data_barras_o66_dist = datos_barras_o66_dist,


    )


#INICIO - Código de contratos  

def gt_renombra_Df_contratos(df):

    # cambia nombres
    df_contratos = df.rename(columns={
    'contrato_marco': 'Contrato Marco',
    'fecha_contabilizacion': 'Fecha Contabilización',
    'documento_compras': 'Documento Compras',
    'texto_breve': 'Texto Breve',
    'num_proveedor': 'Num Proveedor',
    'nombre_proveedor': 'Proveedor',
    'ini_periodo_validez': 'Inicio Periodo Validez',
    'fin_periodo_validez': 'Fin Periodo Validez',
    'cant_solicitada': 'Cantidad Solicitada',
    'cant_entregada': 'Cantidad Entregada',
    'cant_por_entregar': 'Cantidad por Entregar',
    'precio_neto_unidad': 'Precio Neto Unidad',
    'solicitud_de_pedido': 'Solicitud de Pedido',
    'posicion': 'Posición',
    'valor_neto_de_pedido': 'Valor Neto Pedido',
    'valor_por_entregar': 'Valor por Entregar',
    'contrato': 'Contrato',
    'periodo_contrato': 'Periodo Contrato',
    'LIFN2': 'LIFN2',
    'moneda': 'Moneda',
    'tipo_cambio_moneda': 'Tipo Cambio Moneda',
    'meses_activo': 'Meses Activo',
    'periodo_contratos': 'Periodo Contratos',
    'gasto_planificado': 'Gasto Planificado',
    'adm_contrato': 'ADC',
    'suplente_adm_contrato': 'Suplente ADC',
    'gerencia': 'Gerencia',
    'porcentaje_avance_uso': '% Avance Uso',
    'porcentaje_avance_planificado': '% Avance Planificado',
    'estadoAvance': 'Estado Avance',
    'meses_restantes': 'Meses Restantes'
    })

    return df_contratos

def trae_datos_contratos():

    from app.databricks.services.gastos_service import GastosService
    service = GastosService()
    df_contratos = service.get_gastos_contratos()
    #Comentar si es test

    #Filtros
    # df_contratos = df_contratos[df_contratos['anio'] == 2025]
    # df_contratos = df_contratos[df_contratos['mes'] == 9]
    # df_gastos_realvppto = df_gastos_realvppto[df_gastos_realvppto['origen'] == 'Interno']

    return df_contratos

def valores_tarjeta_contratos(df):

    #Cuenta los contratos
    count_contratos_vigentes = df[df['contrato'] == 'Contratos Vigentes'].shape[0]
    count_contratos_vencidos = df[df['contrato'] == 'Contratos Vencidos'].shape[0]
    count_contratos_por_vencer = df[df['contrato'] == 'Próximos Vencimientos'].shape[0]
    return count_contratos_vigentes, count_contratos_vencidos, count_contratos_por_vencer

def valores_piechart_contratos(df):
    # Filtra los contratos vigentes
    contratos_vigentes = df[df['contrato'] == 'Contratos Vigentes']

    pie_contratos = contratos_vigentes[['gerencia', 'documento_compras']].drop_duplicates().groupby('gerencia').size().reset_index(name='cantidad_contratos')

    # Cuenta la cantidad de contratos por gerencia
    # pie_contratos = contratos_vigentes.groupby("gerencia").size().reset_index(name="cantidad_contratos")
    
    return pie_contratos



@gastos_bp.route('/gastos-contratos')
@login_required
@permission_required(Permission.VER_DASHBOARD.value)
def mostrar_gastos_contratos():



    df_contratos = trae_datos_contratos()


    df_contratos = transformar_a_porcentaje(df_contratos, ["porcentaje_avance_uso", "porcentaje_avance_planificado"], 1)
    df_contratos = truncar_decimales(df_contratos, ["valor_neto_de_pedido", "valor_por_entregar", "tipo_cambio_moneda", "gasto_planificado"], 0)
    df_contratos = reemplazar_none_por_guion(df_contratos, ["suplente_adm_contrato"])

# truncar_decimales
    # print("##########DATOS CONTRATOS############")
    # print(df_contratos)

    #---inicio lista de gerencias y periodos
    lista_gerencias = sorted(df_contratos["gerencia"].dropna().unique().tolist())
    lista_adc = sorted(df_contratos["adm_contrato"].dropna().unique().tolist())
    lista_proveedor = sorted(df_contratos["nombre_proveedor"].dropna().unique().tolist())

    contratos_combinaciones_unicas = df_contratos[["gerencia", "adm_contrato", "nombre_proveedor"]].rename(columns={
        "gerencia": "Gerencia",
        "adm_contrato": "ADC",
        "nombre_proveedor": "Proveedor"
    }).drop_duplicates()
    # print(contratos_combinaciones_unicas)
    contratos_combinaciones_unicas = contratos_combinaciones_unicas.to_dict(orient='records')    

    #---fin lista de gerencias y periodos

    #-----Inicio tarjeta-------

    count_contratos_vigentes, count_contratos_vencidos, count_contratos_por_vencer = valores_tarjeta_contratos(df_contratos)
    piechart_contratos_vigentes = valores_piechart_contratos(df_contratos).to_dict(orient='records')  

    #-----fin tarjeta------- 

    #-----Inicio tabla-------
    ###PPTO
    #Agrupa para la tabla
    columnas_contratos_vig_proxven = ["Gerencia", "Documento Compras", "Posición", "Texto Breve"
                                      , "Proveedor", "ADC", "Suplente ADC", "Fin Periodo Validez"
                                      , "Estado Avance", "Valor por Entregar", "Moneda", "% Avance Uso"]
    columnas_contratos_vencidos = ["Gerencia", "Documento Compras", "Posición", "Texto Breve"
                                      , "Proveedor", "ADC", "Suplente ADC", "Fin Periodo Validez"
                                      , "Meses Restantes", "Valor Neto Pedido", "Valor por Entregar", "Moneda"]


    #Datos para la tabla

    df_contratos = gt_renombra_Df_contratos(df_contratos)
    df_contratos = df_contratos.sort_values(by=['Gerencia', 'Fin Periodo Validez', 'Documento Compras', 'Posición'], ascending=[True, False, True, True])
    datos_df_contratos = df_contratos.to_dict(orient='records')

    #---fin tabla-------




    return render_template(
        'gastos/contratos.html',

        datos_df_contratos=datos_df_contratos,
        count_contratos_vigentes=count_contratos_vigentes,
        count_contratos_vencidos=count_contratos_vencidos,
        count_contratos_por_vencer=count_contratos_por_vencer,
        columnas_contratos_vig_proxven=columnas_contratos_vig_proxven,
        columnas_contratos_vencidos=columnas_contratos_vencidos,
        lista_gerencias=lista_gerencias,
        lista_adc=lista_adc,
        lista_proveedor=lista_proveedor,
        combinaciones_unicas=contratos_combinaciones_unicas,
        piechart_contratos_vigentes=piechart_contratos_vigentes
        


    )







@gastos_bp.route('/gastos-detalles')
@login_required
@permission_required(Permission.VER_DASHBOARD.value)
def mostrar_reporte_gastos_detalles():


    from app.databricks.services.gastos_service import GastosService
    service = GastosService()
    df_gastos_realvppto = service.get_gastos_realvppto_detalles()


    #Más que nada renombra los campos
    df_gastos_realvppto = gt_prepara_Df(df_gastos_realvppto, "ppto")
    df_gastos_realvppto['Mes'] = df_gastos_realvppto['Mes'].astype('Int64')
    df_gastos_realvppto['Año'] = df_gastos_realvppto['Año'].astype('Int64')
    # print(totales_tabla)

    #-----Inicio tabla-------
    ###PPTO
    #Agrupa para la tabla
    columnas_categorias = ["Gerencia", "Moneda", "Mes", "Año", "Compañía", "Item Relevante", "Origen"]
    columnas_mensuales = ["Real Mensual", "Ppto. Mensual", "Diferencia Mensual", "Diferencia Porcentual Mensual"]
    columnas_ytd = ["Real YTD", "Ppto. YTD", "Diferencia YTD", "Diferencia Porcentual YTD"]


    #Formatea campos
    # df_gastos_realvppto['Moneda'] = df_gastos_realvppto['Moneda'].apply(lambda x: 'USD $k' if x == 'USD' else x)

    df_gastos_realvppto = transformar_a_porcentaje(df_gastos_realvppto, ['Diferencia Porcentual Mensual', 'Diferencia Porcentual YTD'], 2)
    # tb_datos_rvp = dividemil(tb_datos_rvp, ["Real Mensual", "Ppto. Mensual", "Diferencia Mensual", "Real YTD", "Ppto. YTD", "Diferencia YTD"])
    df_gastos_realvppto = limpiar_campos(df_gastos_realvppto, ["Real Mensual", "Ppto. Mensual", "Diferencia Mensual", "Real YTD", "Ppto. YTD", "Diferencia YTD", "Diferencia Porcentual Mensual", "Diferencia Porcentual YTD"])
    df_gastos_realvppto = truncar_decimales(df_gastos_realvppto, ["Real Mensual", "Ppto. Mensual", "Diferencia Mensual", "Real YTD", "Ppto. YTD", "Diferencia YTD", "Diferencia Porcentual Mensual", "Diferencia Porcentual YTD"], 0)

    # print(df_gastos_realvppto)
    #limpiar_campos

    df_datos_realvppto = df_gastos_realvppto.to_dict(orient='records')



    #Actuliza los nombres para la tabla (2 niveles de columnas)
    tb_grupos_columnas = [
    {"titulo": "Categorias", "subcolumnas": [{"nombre": c, "etiqueta": c} for c in columnas_categorias]},
    {"titulo": "Mensual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" Mensual", "")} for c in columnas_mensuales]},
    {"titulo": "Anual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" YTD", "")} for c in columnas_ytd]}
    ]

    #---fin tabla-------




    #####Datos O6+6

    df_gastos_realvo66 = service.get_gastos_realvo66_detalles()


    #Más que nada renombra los campos
    df_gastos_realvo66 = gt_prepara_Df(df_gastos_realvo66, "O66")
    df_gastos_realvo66['Mes'] = df_gastos_realvo66['Mes'].astype('Int64')
    df_gastos_realvo66['Año'] = df_gastos_realvo66['Año'].astype('Int64')


    #-----Inicio tabla-------

    #Agrupa para la tabla
    columnas_categorias_o66 = ["Gerencia", "Moneda", "Mes", "Año", "Compañía", "Item Relevante", "Origen"]
    columnas_mensuales_o66 = ["Real Mensual", "O6+6 Mensual", "Diferencia Mensual", "Diferencia Porcentual Mensual"]
    columnas_ytd_o66 = ["Real YTD", "O6+6 YTD", "Diferencia YTD", "Diferencia Porcentual YTD"]



    #Formatea campos
    # df_gastos_realvo66['Moneda'] = df_gastos_realvo66['Moneda'].apply(lambda x: 'USD $k' if x == 'USD' else x)

    df_gastos_realvo66 = transformar_a_porcentaje(df_gastos_realvo66, ['Diferencia Porcentual Mensual', 'Diferencia Porcentual YTD'], 2)
    # tb_datos_rvp_o66 = dividemil(tb_datos_rvp_o66, ["Real Mensual", "O6+6 Mensual", "Diferencia Mensual", "Real YTD", "O6+6 YTD", "Diferencia YTD"])

    df_gastos_realvo66 = limpiar_campos(df_gastos_realvo66, ["Real Mensual", "O6+6 Mensual", "Diferencia Mensual", "Real YTD", "O6+6 YTD", "Diferencia YTD", "Diferencia Porcentual Mensual", "Diferencia Porcentual YTD"])
    df_gastos_realvo66 = truncar_decimales(df_gastos_realvo66, ["Real Mensual", "O6+6 Mensual", "Diferencia Mensual", "Real YTD", "O6+6 YTD", "Diferencia YTD", "Diferencia Porcentual Mensual", "Diferencia Porcentual YTD"], 0)
    
    df_datos_realvo66 = df_gastos_realvo66.to_dict(orient='records')


    #Actuliza los nombres para la tabla (2 niveles de columnas)
    tb_grupos_columnas_o66 = [
    {"titulo": "Categorias", "subcolumnas": [{"nombre": c, "etiqueta": c} for c in columnas_categorias_o66]},
    {"titulo": "Mensual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" Mensual", "")} for c in columnas_mensuales_o66]},
    {"titulo": "Anual", "subcolumnas": [{"nombre": c, "etiqueta": c.replace(" YTD", "")} for c in columnas_ytd_o66]}
    ]

    #---fin tabla-------


    lista_gerencias = sorted(df_gastos_realvppto["Gerencia"].dropna().unique().tolist())
    lista_itemrelevante = sorted(df_gastos_realvppto["Item Relevante"].dropna().unique().tolist())
    lista_origen = sorted(df_gastos_realvppto["Origen"].dropna().unique().tolist())
    # lista_periodos = obtener_periodos(df_gastos_realvppto)
    lista_anio = sorted(df_gastos_realvppto["Año"].dropna().astype(int).unique().tolist())
    print(lista_anio)
    lista_mes = sorted(df_gastos_realvppto["Mes"].dropna().astype(int).unique().tolist())

    # print(lista_itemrelevante)


    return render_template(
        'gastos/gastos_detalles.html',
        # columnas=tb_columnas_rvp,
        datos_rvp_detalles_ppto=df_datos_realvppto,
        grupos_columnas_detalles_ppto=tb_grupos_columnas,

        datos_rvp_detalles_o66=df_datos_realvo66,
        grupos_columnas_detalles_o66=tb_grupos_columnas_o66,
        lista_gerencias_detalle=lista_gerencias,
        lista_itemrelevante_detalle=lista_itemrelevante,
        lista_origen=lista_origen,
        lista_periodos=lista_itemrelevante,
        lista_anio=lista_anio,
        lista_mes=lista_mes

    )






@gastos_bp.route('/gastos-contratos-detalles')
@login_required
@permission_required(Permission.VER_DASHBOARD.value)
def mostrar_gastos_contratos_detalles():



    df_contratos = trae_datos_contratos()


    df_contratos = transformar_a_porcentaje(df_contratos, ["porcentaje_avance_uso", "porcentaje_avance_planificado"], 1)
    df_contratos = truncar_decimales(df_contratos, ["valor_neto_de_pedido", "valor_por_entregar", "tipo_cambio_moneda", "gasto_planificado"], 0)
    df_contratos = reemplazar_none_por_guion(df_contratos, ["suplente_adm_contrato"])

# truncar_decimales
    # print("##########DATOS CONTRATOS############")
    # print(df_contratos)

    #---inicio lista de gerencias y periodos
    # lista_gerencias = sorted(df_contratos["gerencia"].dropna().unique().tolist())
    # lista_adc = sorted(df_contratos["adm_contrato"].dropna().unique().tolist())
    # lista_proveedor = sorted(df_contratos["nombre_proveedor"].dropna().unique().tolist())

    contratos_combinaciones_unicas = df_contratos[["gerencia", "adm_contrato", "nombre_proveedor"]].rename(columns={
        "gerencia": "Gerencia",
        "adm_contrato": "ADC",
        "nombre_proveedor": "Proveedor"
    }).drop_duplicates()
    # print(contratos_combinaciones_unicas)
    contratos_combinaciones_unicas = contratos_combinaciones_unicas.to_dict(orient='records')    

    #---fin lista de gerencias y periodos

    #-----Inicio tabla-------
    ###PPTO
    #Agrupa para la tabla
    # columnas_contratos_detalles = [
    #                     'Contrato Marco',
    #                     'Fecha Contabilización',
    #                     'Documento Compras',
    #                     'Texto Breve',
    #                     'Num Proveedor',
    #                     'Proveedor',
    #                     'Inicio Periodo Validez',
    #                     'Fin Periodo Validez',
    #                     'Cantidad Solicitada',
    #                     'Cantidad Entregada',
    #                     'Cantidad por Entregar',
    #                     'Precio Neto Unidad',
    #                     'Solicitud de Pedido',
    #                     'Posición',
    #                     'Valor Neto Pedido',
    #                     'Valor por Entregar',
    #                     'Contrato',
    #                     'Periodo Contrato',
    #                     'Moneda',
    #                     'Tipo Cambio Moneda',
    #                     'Meses Activo',
    #                     'Periodo Contratos',
    #                     'Gasto Planificado',
    #                     'ADC',
    #                     'Suplente ADC',
    #                     'Gerencia',
    #                     '% Avance Uso',
    #                     '% Avance Planificado',
    #                     'Estado Avance',
    #                     'Meses Restantes']


    columnas_contratos_detalles = [
                        'Gerencia',
                        'Documento Compras',
                        'Solicitud de Pedido',
                        'Texto Breve',
                        'Proveedor',
                        'Inicio Periodo Validez',
                        'Fin Periodo Validez',
                        'Posición',
                        'Valor Neto Pedido',
                        'Valor por Entregar',
                        'Moneda',
                        'ADC',
                        'Suplente ADC',
                        '% Avance Planificado'
                        ]



    #Datos para la tabla

    df_contratos = gt_renombra_Df_contratos(df_contratos)
    # print(df_contratos)

    datos_df_contratos = df_contratos.to_dict(orient='records')

    #---fin tabla-------




    return render_template(
        'gastos/contratos_detalles.html',

        datos_df_contratos_detalles=datos_df_contratos,
        columnas_contratos_detalles=columnas_contratos_detalles,
        combinaciones_unicas=contratos_combinaciones_unicas
        


    )
