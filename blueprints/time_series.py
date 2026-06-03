from flask import Blueprint, render_template, current_app, jsonify, request
from flask_login import login_required, current_user
from ..utils.decorators import role_required, permission_required
from ..models.role import Permission
from ..models.time_series_config import TimeSeriesConfig
from ..utils.cosmos_helpers import get_time_series_container
from app.databricks.services.time_series_service import TimeSeriesService

import traceback
import pandas as pd
import plotly
import plotly.io as pio
import plotly.graph_objs as go
import numpy as np

def get_time_series_data_response(request):
    
    def get_color_palette():
        """Retorna una paleta de colores distintivos para gráficos"""
        return [
            '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', 
            '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf',
            '#aec7e8', '#ffbb78', '#98df8a', '#ff9896', '#c5b0d5',
            '#c49c94', '#f7b6d3', '#c7c7c7', '#dbdb8d', '#9edae5'
        ]
    
    def get_red_palette():
        """Retorna una paleta de colores rojos para promedios"""
        return [
            '#d62728', '#e74c3c', '#c0392b', '#a93226', '#922b21',
            '#ff4757', '#ff3838', '#ff2e2e', '#ee5a52', '#ff6b6b',
            '#ff5252', '#f44336', '#e53935', '#d32f2f', '#c62828',
            '#b71c1c', '#ff1744', '#f50057', '#c51162', '#ad1457'
        ]
    
    def get_dynamic_color(dataset, color_index, color_palette):
        """Obtiene un color dinámico para un dataset, usando la paleta si es necesario"""
        existing_color = dataset.get('borderColor')
        # Si no hay color o es uno de los colores hardcodeados, usar la paleta
        if not existing_color or existing_color in ['lightblue', 'red']:
            return color_palette[color_index % len(color_palette)]
        return existing_color
    
    def is_average_dataset(dataset_label):
        """Determina si un dataset es de promedio basado en su nombre"""
        if not dataset_label:
            return False
        label_lower = dataset_label.lower()
        return any(keyword in label_lower for keyword in ['promedio', 'average', 'media', 'mensual', 'monthly'])
    
    try:
        # Obtener datos reales del servicio (similar a get_time_series_data)
        current_app.logger.info("Iniciando consulta de datos para example_dash_plotly_2")
        
        # Obtener parámetros del JSON
        filtros = request.get_json()
        if not filtros:
            return jsonify({
                'success': False,
                'error': 'No se enviaron datos en la solicitud',
                'charts': {
                    'serie_plot': "<div class='alert alert-danger'>Error: No se enviaron datos</div>",
                    'histograma_plot': "<div class='alert alert-danger'>Error: No se enviaron datos</div>",
                    'boxplot_plot': "<div class='alert alert-danger'>Error: No se enviaron datos</div>",
                    'correlacion_plot': "<div class='alert alert-danger'>Error: No se enviaron datos</div>"
                }
            })

        kpis = filtros.get('kpi')
        kpi_names = filtros.get('kpiNames')
        proceso = filtros.get('proceso', '')
        subproceso = filtros.get('subproceso', '')
        periodo_a = filtros.get('periodoA', {})
        fecha_inicio = periodo_a.get('inicio')
        fecha_fin = periodo_a.get('fin')
        period_group = filtros.get('periodGroup', 'diario')
        prom_mensual = filtros.get('promMensual')
        planes = filtros.get('planes', [])

        current_app.logger.info(f"Configuración de filtros - prom_mensual: {prom_mensual}, planes: {planes}")

        # Validar parámetros requeridos
        if not kpis or not kpi_names or not fecha_inicio or not fecha_fin:
            error_msg = "Faltan parámetros requeridos: kpi, kpiNames, periodoA con inicio y fin"
            current_app.logger.error(error_msg)
            return jsonify({
                'success': False,
                'error': error_msg,
                'charts': {
                    'serie_plot': f"<div class='alert alert-danger'>Error: {error_msg}</div>",
                    'histograma_plot': f"<div class='alert alert-danger'>Error: {error_msg}</div>",
                    'boxplot_plot': f"<div class='alert alert-danger'>Error: {error_msg}</div>",
                    'correlacion_plot': f"<div class='alert alert-danger'>Error: {error_msg}</div>"
                }
            })
        
        # Parámetros de filtros
        example_filters = {
            'kpi': kpis,
            'kpiNames': kpi_names,
            'proceso': proceso,
            'subproceso': subproceso,
            'periodoA': {
                'inicio': fecha_inicio,
                'fin': fecha_fin
            },
            'periodGroup': period_group
        }
        current_app.logger.info(f"Filtros aplicados: {example_filters}")
        
        # Usar el TimeSeriesService para obtener los datos
        service = TimeSeriesService()
        data = service.get_time_series_data(
            selected_ids_kpi=example_filters['kpi'],
            selected_kpi_names=example_filters['kpiNames'],
            selected_proceso=example_filters.get('proceso'),
            selected_sub_proceso=example_filters.get('subproceso'),
            start_date=example_filters['periodoA']['inicio'],
            end_date=example_filters['periodoA']['fin'],
            period_group=example_filters.get('periodGroup', 'diario')
        )
        
        current_app.logger.info(f"Datos obtenidos del servicio: {type(data)}")
        current_app.logger.debug(f"Estructura de datos: {list(data.keys()) if isinstance(data, dict) else 'No es dict'}")
        
        # Log de datos de ejemplo para debug
        if isinstance(data, dict) and 'periodoA' in data and 'datasets' in data['periodoA']:
            for i, ds in enumerate(data['periodoA']['datasets'][:2]):  # Solo los primeros 2 para no saturar log
                sample_data = ds.get('data', [])[:5] if ds.get('data') else []
                current_app.logger.debug(f"Dataset {i}: {ds.get('label', 'unknown')} - sample data: {sample_data} (types: {[type(x) for x in sample_data]})")
        
        # Si no hay datos, mostrar error
        if not data or (isinstance(data, dict) and not data.get('periodoA', {}).get('datasets')):
            current_app.logger.warning("No se encontraron datos para los filtros especificados")
            return jsonify({
                'success': False,
                'error': 'No se encontraron datos para los filtros especificados',
                'charts': {
                    'serie_plot': "<div class='alert alert-warning'>No se encontraron datos para los filtros especificados</div>",
                    'histograma_plot': "<div class='alert alert-warning'>No se encontraron datos para los filtros especificados</div>",
                    'boxplot_plot': "<div class='alert alert-warning'>No se encontraron datos para los filtros especificados</div>",
                    'correlacion_plot': "<div class='alert alert-warning'>No se encontraron datos para los filtros especificados</div>"
                }
            })
    
    except Exception as e:
        current_app.logger.error(f"Error obteniendo datos del servicio: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        error_msg = f"<div class='alert alert-danger'>Error: {str(e)}</div>"
        
        return jsonify({
            'success': False,
            'error': str(e),
            'charts': {
                'serie_plot': error_msg,
                'histograma_plot': error_msg,
                'boxplot_plot': error_msg,
                'correlacion_plot': error_msg
            }
        })

    # Generar los 4 gráficos con los datos obtenidos
    try:
        def clean_numeric_data(data_list):
            """Convierte una lista de datos a números, removiendo valores inválidos"""
            cleaned = []
            for item in data_list:
                try:
                    if item is not None and item != '' and str(item).lower() not in ['null', 'nan', 'none']:
                        num_val = float(item)
                        if not np.isnan(num_val) and not np.isinf(num_val):
                            cleaned.append(num_val)
                except (ValueError, TypeError):
                    continue
            current_app.logger.debug(f"Cleaned data: {len(data_list)} -> {len(cleaned)} valid numbers")
            return cleaned

        current_app.logger.info("Iniciando generación de gráficos Plotly")

        # Obtener paletas de colores
        color_palette = get_color_palette()
        red_palette = get_red_palette()
        
        # 1. Serie de tiempo (periodoA) - Valores reales con promedio mensual y planes según filtros
        serie_fig = go.Figure()
        
        # Filtrar datos reales
        real_datasets = [ds for ds in data['periodoA']['datasets'] if ds.get('tipo_dato') == 'Real']
        
        # Filtrar datasets de planes según el array 'planes'
        plan_datasets = []
        if planes:  # Solo si el array planes no está vacío
            for ds in data['periodoA']['datasets']:
                ds_tipo = ds.get('tipo_dato')
                # Solo incluir Ps (plan semanal) y St (plan mensual), ignorar Bud
                if ds_tipo == 'Ps' and 'Ps' in planes:
                    plan_datasets.append(ds)
                elif ds_tipo == 'St' and 'St' in planes:
                    plan_datasets.append(ds)
        
        current_app.logger.info(f"Datasets procesados - Real: {len(real_datasets)}, Planes: {len(plan_datasets)} (filtros activos: {planes})")
        
        color_index = 0
        red_color_index = 0
        plan_color_index = 0
        
        # Procesar datasets reales
        for idx, ds in enumerate(real_datasets):
            # Limpiar datos para el gráfico de serie
            clean_data = clean_numeric_data(ds['data'])
            labels = data['periodoA']['labels'][:len(clean_data)] if len(clean_data) < len(data['periodoA']['labels']) else data['periodoA']['labels']
            
            if len(clean_data) > 0 and len(labels) > 0:
                # Crear DataFrame para calcular promedio mensual
                df_temp = pd.DataFrame({
                    'fecha': pd.to_datetime(labels),
                    'valor': clean_data
                })
                df_temp = df_temp.reset_index(drop=True)
                df_temp = df_temp.dropna(subset=['valor'])
                
                # Obtener colores: serie diaria de paleta normal, promedio mensual de paleta roja
                daily_color = get_dynamic_color(ds, color_index, color_palette)
                
                # Nombre de la serie basado en el dataset
                series_name = ds.get('label', f'Serie {idx + 1}')
                
                # Agregar serie diaria (valores reales) - línea continua
                serie_fig.add_trace(go.Scatter(
                    x=df_temp['fecha'].dt.strftime('%Y-%m-%d').tolist(),
                    y=df_temp['valor'].tolist(),
                    mode='lines+markers',  # Líneas con marcadores
                    name=f'{series_name} - Diario',
                    line=dict(color=daily_color, width=2),
                    marker=dict(symbol='circle', size=8, color=daily_color),
                    hovertemplate=(
                        '<b>Fecha: %{x|%Y-%m-%d}</b><br>'
                        '<span style="color:' + daily_color + '; font-size:18px;">&#9679;</span> '
                        f'{series_name}: ' + '%{y:.2f} ' + ds.get('unit', '') +
                        '<extra></extra>'
                    )
                ))
                
                # Solo agregar promedio mensual si prom_mensual es True
                if prom_mensual:
                    # Calcular promedio mensual
                    df_temp['mes'] = df_temp['fecha'].dt.to_period('M')
                    promedio_mensual = df_temp.groupby('mes')['valor'].mean().reset_index()
                    promedio_mensual['fecha'] = promedio_mensual['mes'].dt.to_timestamp() + pd.Timedelta(days=14)
                    
                    monthly_color = red_palette[red_color_index % len(red_palette)]  # Siempre rojo para promedios
                    
                    # Agregar promedio mensual - línea punteada con puntos ROJA
                    serie_fig.add_trace(go.Scatter(
                        x=promedio_mensual['fecha'].dt.strftime('%Y-%m-%d').tolist(),
                        y=promedio_mensual['valor'].tolist(),
                        mode='lines+markers',  # Líneas con marcadores
                        marker=dict(color=monthly_color, size=8),
                        line=dict(color=monthly_color, width=2, dash='dot'),
                        name=f'{series_name} - Promedio Mensual',
                        hovertemplate=(
                            '<b>Fecha: %{x|%Y-%m-%d}</b><br>'
                            '<span style="color:' + monthly_color + '; font-size:18px;">&#9679;</span> '
                            f'{series_name} - Promedio Mensual: ' + '%{y:.2f} ' + ds.get('unit', '') +
                            '<extra></extra>'
                        )
                    ))
                    
                    red_color_index += 1
                
                # Incrementar índice de color para datasets reales
                color_index += 1
        
        # Procesar datasets de planes (solo si hay planes seleccionados)
        for idx, ds in enumerate(plan_datasets):
            # Limpiar datos para el gráfico de serie
            clean_data = clean_numeric_data(ds['data'])
            labels = data['periodoA']['labels'][:len(clean_data)] if len(clean_data) < len(data['periodoA']['labels']) else data['periodoA']['labels']
            
            if len(clean_data) > 0 and len(labels) > 0:
                # Crear DataFrame
                df_temp = pd.DataFrame({
                    'fecha': pd.to_datetime(labels),
                    'valor': clean_data
                })
                df_temp = df_temp.reset_index(drop=True)
                df_temp = df_temp.dropna(subset=['valor'])
                
                # Obtener color para planes
                plan_color = color_palette[(color_index + plan_color_index) % len(color_palette)]
                
                # Nombre de la serie basado en el tipo de plan
                plan_type_name = "Plan Semanal" if ds.get('tipo_dato') == 'Ps' else "Plan Mensual"
                series_name = ds.get('label', f'{plan_type_name} {idx + 1}')
                
                # Buscar valores Real, Plan Mensual y Plan Semanal para la misma fecha
                def get_value_for_date(datasets, tipo, fecha):
                    for d in datasets:
                        if d.get('tipo_dato') == tipo:
                            # Buscar índice de la fecha
                            labels = data['periodoA']['labels']
                            if fecha in labels:
                                idx = labels.index(fecha)
                                vals = d.get('data', [])
                                if idx < len(vals):
                                    return vals[idx]
                    return None

                labels_list = df_temp['fecha'].dt.strftime('%Y-%m-%d').tolist()
                y_values = df_temp['valor'].tolist()
                unit = ds.get('unit', '')
                kpi_label = ds.get('label', series_name)
                
                hovertemplate = (
                    '<b>Fecha: %{x|%Y-%m-%d}</b><br>'
                    '<span style="color:' + plan_color + '; font-size:18px;">&#9679;</span><br>'
                    f'{kpi_label} - Real: ' + '%{customdata[0]:.2f} ' + unit + '<br>'
                    f'{kpi_label} - Plan Mensual: ' + '%{customdata[1]:.2f} ' + unit + '<br>'
                    f'{kpi_label} - Plan Semanal: ' + '%{customdata[2]:.2f} ' + unit +
                    '<extra></extra>'
                )

                # Construir customdata para cada punto
                customdata = []
                for fecha in labels_list:
                    val_real = get_value_for_date(data['periodoA']['datasets'], 'Real', fecha)
                    val_st = get_value_for_date(data['periodoA']['datasets'], 'St', fecha)
                    val_ps = get_value_for_date(data['periodoA']['datasets'], 'Ps', fecha)
                    # Si no hay valor, poner None para que Plotly muestre vacío
                    customdata.append([
                        float(val_real) if val_real not in [None, '', 'null', 'nan'] else None,
                        float(val_st) if val_st not in [None, '', 'null', 'nan'] else None,
                        float(val_ps) if val_ps not in [None, '', 'null', 'nan'] else None
                    ])

                serie_fig.add_trace(go.Scatter(
                    x=labels_list,
                    y=y_values,
                    mode='lines+markers',  # Líneas con marcadores
                    name=series_name,
                    line=dict(color=plan_color, width=2, dash='dash'),  # Línea discontinua para planes
                    marker=dict(symbol='circle', size=8, color=plan_color),
                    customdata=customdata,
                    hovertemplate=hovertemplate
                ))
                
                plan_color_index += 1
        
        # Crear título dinámico con las fechas del periodo A
        title_serie = f"Vista General - Periodo A ({fecha_inicio} - {fecha_fin})"
        
        # Calcular hasta 12 fechas distribuidas uniformemente para el eje X
        all_labels = data['periodoA']['labels'] if 'labels' in data['periodoA'] else []
        num_labels = len(all_labels)
        max_ticks = 12
        if num_labels > max_ticks:
            step = num_labels // (max_ticks - 1) if max_ticks > 1 else 1
            tickvals = [all_labels[i] for i in range(0, num_labels, step)]
            # Asegurarse que el último valor esté incluido
            if tickvals[-1] != all_labels[-1]:
                tickvals.append(all_labels[-1])
        else:
            tickvals = all_labels

        serie_fig.update_layout(
            title=dict(
                text=f"<b>{title_serie}</b>",
                font=dict(size=22, color="#222", family="Arial"),
                x=0.5,
                xanchor="center",
                y=0.98,
                yanchor="top",
                pad=dict(t=12, b=8)
            ),
            xaxis=dict(
                title='Fecha',
                tickformat='%Y-%m-%d',
                tickangle=45,
                showgrid=True,  # Mostrar líneas de cuadrícula en X
                gridwidth=1,    # Ancho de las líneas de cuadrícula
                gridcolor='lightgray',  # Color de las líneas de cuadrícula
                tickvals=tickvals,
                automargin=True
            ),
            yaxis=dict(
                title='Valor',
                showgrid=True,  # Mostrar líneas de cuadrícula en Y
                gridwidth=1,    # Ancho de las líneas de cuadrícula
                gridcolor='lightgray',  # Color de las líneas de cuadrícula
                automargin=True
            ),
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.08,
                xanchor='center',
                x=0.5
            ),
            margin=dict(l=50, r=20, t=120, b=100),  # más espacio para título y leyenda superior
            plot_bgcolor='white',  # Fondo del área de trazado blanco
            paper_bgcolor='white'  # Fondo del papel blanco
        )
        serie_plot = pio.to_html(serie_fig, full_html=False)

        # 2. Histograma - incluir datos reales y planes filtrados
        hist_data_source = data['periodoA']  # Usar periodoA como fuente principal
        histograma_fig = go.Figure()
        hist_color_index = 0
        
        # Filtrar datasets para histograma: reales + planes seleccionados
        hist_datasets = []
        
        # Agregar datasets reales
        for ds in hist_data_source['datasets']:
            if ds.get('tipo_dato') == 'Real':
                hist_datasets.append(ds)
        
        # Agregar datasets de planes filtrados
        if planes:  # Solo si el array planes no está vacío
            for ds in hist_data_source['datasets']:
                ds_tipo = ds.get('tipo_dato')
                if ds_tipo == 'Ps' and 'Ps' in planes:
                    hist_datasets.append(ds)
                elif ds_tipo == 'St' and 'St' in planes:
                    hist_datasets.append(ds)
        
        for idx, ds in enumerate(hist_datasets):
            clean_data = clean_numeric_data(ds['data'])
            if len(clean_data) > 0:  # Solo agregar si hay datos válidos
                # Usar función helper para obtener color
                hist_color = get_dynamic_color(ds, hist_color_index, color_palette)
                hist_color_index += 1
                
                # Obtener nombre apropiado para la serie
                if ds.get('tipo_dato') == 'Real':
                    series_name = ds.get('label', f'Real {idx + 1}')
                elif ds.get('tipo_dato') == 'Ps':
                    series_name = ds.get('label', f'Plan Semanal {idx + 1}')
                elif ds.get('tipo_dato') == 'St':
                    series_name = ds.get('label', f'Plan Mensual {idx + 1}')
                else:
                    series_name = ds.get('label', f'Serie {idx + 1}')
                
                histograma_fig.add_trace(go.Histogram(
                    x=clean_data,
                    name=series_name,
                    marker_color=hist_color,
                    opacity=0.85,
                    nbinsx=20,  # Usar nbinsx en lugar de xbins
                    hovertemplate=f'Rango: %{{x}} {ds.get("unit", "")}<br>%{{fullData.name}}: %{{y}} ocurrencias<extra></extra>'
                ))
        histograma_fig.update_layout(
            barmode='overlay',
            title=dict(
                text='<b>Histograma de Frecuencia</b>',
                font=dict(size=20, color="#222", family="Arial"),
                x=0.5,
                xanchor="center",
                y=0.98,
                yanchor="top",
                pad=dict(t=12, b=8)
            ),
            xaxis_title='Valor',
            yaxis_title='Frecuencia',
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.08,
                xanchor='center',
                x=0.5
            ),
            font=dict(color='#4e5d6c'),
            xaxis=dict(automargin=True),
            yaxis=dict(automargin=True),
            margin=dict(t=120, b=100, l=60, r=40)
        )
        histograma_plot = pio.to_html(histograma_fig, full_html=False)

        # 3. Boxplot - incluir datos reales y planes filtrados
        boxplot_data_source = data['periodoA']  # Usar periodoA como fuente principal
        boxplot_fig = go.Figure()
        box_color_index = 0
        
        # Filtrar datasets para boxplot: reales + planes seleccionados
        box_datasets = []
        
        # Agregar datasets reales
        for ds in boxplot_data_source['datasets']:
            if ds.get('tipo_dato') == 'Real':
                box_datasets.append(ds)
        
        # Agregar datasets de planes filtrados
        if planes:  # Solo si el array planes no está vacío
            for ds in boxplot_data_source['datasets']:
                ds_tipo = ds.get('tipo_dato')
                if ds_tipo == 'Ps' and 'Ps' in planes:
                    box_datasets.append(ds)
                elif ds_tipo == 'St' and 'St' in planes:
                    box_datasets.append(ds)
        
        for idx, ds in enumerate(box_datasets):
            y = clean_numeric_data(ds['data'])
            if len(y) > 0:  # Verificar que hay datos válidos
                try:
                    # Usar función helper para obtener color
                    box_color = get_dynamic_color(ds, box_color_index, color_palette)
                    box_color_index += 1
                    
                    y_array = np.array(y)
                    q1 = np.percentile(y_array, 25)
                    median = np.median(y_array)
                    q3 = np.percentile(y_array, 75)
                    min_val = np.min(y_array)
                    max_val = np.max(y_array)
                    # Outliers (usando método IQR)
                    iqr = q3 - q1
                    lower_bound = q1 - 1.5 * iqr
                    upper_bound = q3 + 1.5 * iqr
                    outliers = [v for v in y if v < lower_bound or v > upper_bound]
                    unit = ds.get('unit', '')
                    
                    # Obtener nombre apropiado para la serie
                    if ds.get('tipo_dato') == 'Real':
                        series_name = ds.get('label', f'Real {idx + 1}')
                    elif ds.get('tipo_dato') == 'Ps':
                        series_name = ds.get('label', f'Plan Semanal {idx + 1}')
                    elif ds.get('tipo_dato') == 'St':
                        series_name = ds.get('label', f'Plan Mensual {idx + 1}')
                    else:
                        series_name = ds.get('label', f'Serie {idx + 1}')
                    
                    hovertext = (
                        f"<b>Distribución</b><br>"
                        f"<span style='color:{box_color}'>■</span> {series_name}:<br>"
                        f"Mínimo: {min_val:.2f}{unit}<br>"
                        f"Q1: {q1:.2f}{unit}<br>"
                        f"Mediana: {median:.2f}{unit}<br>"
                        f"Q3: {q3:.2f}{unit}<br>"
                        f"Máximo: {max_val:.2f}{unit}<br>"
                        f"Outliers: {len(outliers)}"
                    )
                    boxplot_fig.add_trace(go.Box(
                        y=y,
                        x=[series_name] * len(y),
                        name=series_name,
                        marker_color=box_color,
                        boxpoints='outliers',
                        hoverinfo='skip',
                        hovertemplate=hovertext + '<extra></extra>'
                    ))
                except Exception as e:
                    current_app.logger.warning(f"Error procesando dataset {ds.get('label', 'unknown')} para boxplot: {str(e)}")
                    continue
        boxplot_fig.update_layout(
            title=dict(
                text='<b>Boxplot</b>',
                font=dict(size=20, color="#222", family="Arial"),
                x=0.5,
                xanchor="center",
                y=0.98,
                yanchor="top",
                pad=dict(t=12, b=8)
            ),
            xaxis_title='Distribución',
            yaxis_title='Valor',
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.08,
                xanchor='center',
                x=0.5
            ),
            font=dict(color='#4e5d6c'),
            xaxis=dict(automargin=True),
            yaxis=dict(automargin=True),
            margin=dict(t=120, l=60, r=40, b=100)
        )
        boxplot_plot = pio.to_html(boxplot_fig, full_html=False)

        # 4. Correlación (periodoA) - necesita al menos 2 datasets
        correlacion_fig = go.Figure()
        datasets = data['periodoA']['datasets']
        
        if len(datasets) >= 2:
            # Buscar dataset Real
            real_dataset = None
            plan_datasets = []
            
            for ds in datasets:
                if ds.get('tipo_dato') == 'Real':
                    real_dataset = ds
                elif planes:  # Solo incluir planes si el array planes no está vacío
                    ds_tipo = ds.get('tipo_dato')
                    # Solo incluir Ps (plan semanal) y St (plan mensual), ignorar Bud
                    if ds_tipo == 'Ps' and 'Ps' in planes:
                        plan_datasets.append(ds)
                    elif ds_tipo == 'St' and 'St' in planes:
                        plan_datasets.append(ds)
            
            if real_dataset and len(plan_datasets) > 0:
                y_real = clean_numeric_data(real_dataset['data'])
                corr_color_index = 0
                
                # Agregar scatter plots para cada plan vs real
                for plan_ds in plan_datasets:
                    x_plan = clean_numeric_data(plan_ds['data'])
                    
                    # Asegurar que ambas listas tengan el mismo tamaño
                    min_len = min(len(x_plan), len(y_real))
                    if min_len > 0:
                        x_plan_trimmed = x_plan[:min_len]
                        y_real_trimmed = y_real[:min_len]
                        
                        # Usar función helper para obtener color
                        corr_color = get_dynamic_color(plan_ds, corr_color_index, color_palette)
                        corr_color_index += 1
                        
                        plan_type = "Plan Mensual" if plan_ds.get('tipo_dato') == 'St' else "Plan Semanal"
                        correlacion_fig.add_trace(go.Scatter(
                            x=x_plan_trimmed,
                            y=y_real_trimmed,
                            mode='markers',
                            name=f'{real_dataset.get("kpi", "KPI")} – Real vs {plan_type}',
                            marker=dict(color=corr_color, size=12),
                            opacity=0.7
                        ))
                
                # Línea de correlación perfecta
                all_plan_values = []
                for plan_ds in plan_datasets:
                    all_plan_values.extend(clean_numeric_data(plan_ds['data']))
                
                if all_plan_values and len(all_plan_values) > 0:
                    min_x = min(all_plan_values)
                    max_x = max(all_plan_values)
                    correlacion_fig.add_trace(go.Scatter(
                        x=[min_x, max_x],
                        y=[min_x, max_x],
                        mode='lines',
                        name='Correlación Perfecta',
                        line=dict(color='#666666', dash='dash', width=2),  # Cambiar color de blanco a gris
                        showlegend=True
                    ))
                
                kpi_name = real_dataset.get('kpi', 'KPI')
                correlacion_fig.update_layout(
                    title=dict(
                        text=f'<b>Correlación Real vs Plan – {kpi_name}</b>',
                        font=dict(size=20, color="#222", family="Arial"),
                        x=0.5,
                        xanchor="center",
                        y=0.98,
                        yanchor="top",
                        pad=dict(t=12, b=8)
                    ),
                    xaxis_title='Valores Plan',
                    yaxis_title='Valores Real',
                    legend=dict(
                        orientation='h',
                        yanchor='bottom',
                        y=1.08,
                        xanchor='center',
                        x=0.5
                    ),
                    font=dict(color='#4e5d6c'),
                    xaxis=dict(automargin=True),
                    yaxis=dict(automargin=True),
                    margin=dict(t=120, l=60, r=40, b=100)
                )
        
        if not correlacion_fig.data:  # Si no se pudo crear el gráfico
            correlacion_fig.add_trace(go.Scatter(
                x=[0], y=[0], mode='markers',
                name='No hay suficientes datos para correlación'
            ))
            correlacion_fig.update_layout(
                title=dict(
                    text='<b>Correlación - Sin datos suficientes</b>',
                    font=dict(size=20, color="#222", family="Arial"),
                    x=0.5,
                    xanchor="center",
                    y=0.98,
                    yanchor="top",
                    pad=dict(t=12, b=8)
                ),
                xaxis_title='Valores Plan',
                yaxis_title='Valores Real',
                legend=dict(
                    orientation='h',
                    yanchor='bottom',
                    y=1.08,
                    xanchor='center',
                    x=0.5
                ),
                xaxis=dict(automargin=True),
                yaxis=dict(automargin=True),
                margin=dict(t=120, l=60, r=40, b=100)
            )
        
        correlacion_plot = pio.to_html(correlacion_fig, full_html=False)

    except Exception as e:
        current_app.logger.error(f"Error generando gráficos: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        # Gráficos de error
        error_fig = go.Figure()
        error_fig.add_trace(go.Scatter(x=[0], y=[0], mode='markers', name='Error generando gráfico'))
        error_fig.update_layout(title='Error en la visualización')
        error_html = pio.to_html(error_fig, full_html=False)
        
        serie_plot = error_html
        histograma_plot = error_html
        boxplot_plot = error_html
        correlacion_plot = error_html

        # Retornar JSON con error
        return jsonify({
            'success': False,
            'error': f'Error generando gráficos: {str(e)}',
            'charts': {
                'serie_plot': error_html,
                'histograma_plot': error_html,
                'boxplot_plot': error_html,
                'correlacion_plot': error_html
            }
        })

    # Retornar JSON con los HTML de los gráficos
    return jsonify({
        'success': True,
        'charts': {
            'serie_plot': serie_plot,
            'histograma_plot': histograma_plot,
            'boxplot_plot': boxplot_plot,
            'correlacion_plot': correlacion_plot
        }
    })

def create_time_series_plotly_figure(time_series_json, use_normalized=False):
    """
    Crea un gráfico Plotly a partir del JSON de series de tiempo (como el de la API /api/time-series/data).
    Si use_normalized=True, usa el bloque 'normalized_period', si existe.
    """
    import plotly.graph_objs as go
    import numpy as np
    
    def get_color_palette():
        """Retorna una paleta de colores distintivos para gráficos"""
        return [
            '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', 
            '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf',
            '#aec7e8', '#ffbb78', '#98df8a', '#ff9896', '#c5b0d5',
            '#c49c94', '#f7b6d3', '#c7c7c7', '#dbdb8d', '#9edae5'
        ]
    
    def get_red_palette():
        """Retorna una paleta de colores rojos para promedios"""
        return [
            '#d62728', '#e74c3c', '#c0392b', '#a93226', '#922b21',
            '#ff4757', '#ff3838', '#ff2e2e', '#ee5a52', '#ff6b6b',
            '#ff5252', '#f44336', '#e53935', '#d32f2f', '#c62828',
            '#b71c1c', '#ff1744', '#f50057', '#c51162', '#ad1457'
        ]
    
    def get_dynamic_color(dataset, color_index, color_palette):
        """Obtiene un color dinámico para un dataset, usando la paleta si es necesario"""
        existing_color = dataset.get('borderColor')
        # Si no hay color o es uno de los colores hardcodeados, usar la paleta
        if not existing_color or existing_color in ['lightblue', 'red']:
            return color_palette[color_index % len(color_palette)]
        return existing_color
    
    def is_average_dataset(dataset_label):
        """Determina si un dataset es de promedio basado en su nombre"""
        if not dataset_label:
            return False
        label_lower = dataset_label.lower()
        return any(keyword in label_lower for keyword in ['promedio', 'average', 'media', 'mensual', 'monthly'])
    
    # Obtener paletas de colores
    color_palette = get_color_palette()
    red_palette = get_red_palette()
    
    # Seleccionar el bloque de datos principal
    if use_normalized and 'normalized_period' in time_series_json:
        period = time_series_json['normalized_period']
    else:
        period = time_series_json.get('periodoA', {})
    labels = period.get('labels', [])
    datasets = period.get('datasets', [])

    fig = go.Figure()
    color_index = 0
    red_color_index = 0
    
    for idx, ds in enumerate(datasets):
        # Convertir 'null' string a np.nan para Plotly
        y = [float(v) if v not in [None, 'null', 'None'] else np.nan for v in ds.get('data', [])]
        
        # Determinar si es un dataset de promedio y usar color apropiado
        if is_average_dataset(ds.get('label', '')):
            # Usar paleta roja para promedios
            assigned_color = red_palette[red_color_index % len(red_palette)]
            red_color_index += 1
        else:
            # Usar función helper para otros datasets
            assigned_color = get_dynamic_color(ds, color_index, color_palette)
            color_index += 1
        
        fig.add_trace(go.Scatter(
            x=labels,
            y=y,
            mode='lines+markers',
            name=ds.get('label', f'Serie {idx + 1}'),
            line=dict(
                color=assigned_color,
                width=ds.get('borderWidth', 2),
                dash='dot' if ds.get('borderDash') else 'solid'
            ),
            marker=dict(size=6),
            connectgaps=True
        ))

    # Opcional: agregar datasets de diferencias si existen
    diff = time_series_json.get('diff_datasets', {}).get('datasets', [])
    for diff_group in diff:
        diff_labels = diff_group.get('labels', labels)
        for ds in diff_group.get('datasets', []):
            y = [float(v) if v not in [None, 'null', 'None'] else np.nan for v in ds.get('data', [])]
            
            assigned_color = get_dynamic_color(ds, color_index, color_palette)
            color_index += 1
            
            fig.add_trace(go.Scatter(
                x=diff_labels,
                y=y,
                mode='lines+markers',
                name=ds.get('label', ''),
                line=dict(
                    color=assigned_color,
                    width=ds.get('borderWidth', 1),
                    dash='dot' if ds.get('borderDash') else 'solid'
                ),
                marker=dict(size=6, symbol='diamond'),
                connectgaps=True
            ))

    fig.update_layout(
        title='',
        xaxis=dict(title='Fecha', tickangle=45),
        yaxis=dict(title='Valor'),
        legend=dict(
            orientation='h',
            yanchor='top',
            y=-0.25,
            xanchor='center',
            x=0.5
        ),
        margin=dict(l=50, r=20, t=100, b=160) 
    )
    return fig

def save_time_series_config_logic(request, current_user):
    try:
        data = request.get_json()
        current_app.logger.info(f"Datos recibidos para guardar configuración de serie de tiempo: {data}")
        return jsonify({'error': 'Funcionalidad deshabilitada temporalmente'}), 503  # Deshabilitado temporalmente
    
    except Exception as e:
        current_app.logger.error(f"Error guardando configuración de serie de tiempo: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

def list_time_series_config_logic(current_user):
    try:
        current_app.logger.info("Solicitando lista de configuraciones de series de tiempo del usuario actual")
        container = get_time_series_container()
        query = """
            SELECT * FROM c 
            WHERE c.type = 'time_series_config' 
            AND c.user_id = @user_id 
            ORDER BY c.created_at DESC
        """
        parameters = [{"name": "@user_id", "value": current_user.id}]
        items = list(container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        return render_template('time_series/time_series_config_list.html', series=items)
    except Exception as e:
        current_app.logger.error(f"Error obteniendo lista de configuraciones de serie de tiempo: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return render_template('time_series/time_series_config_list.html', series=[])
# Vista para ver una configuración específica
def view_time_series_config_logic(config_id, current_user):
    try:
        container = get_time_series_container()
        query = """
            SELECT * FROM c 
            WHERE c.id = @id 
            AND c.type = 'time_series_config' 
            AND c.user_id = @user_id
        """
        parameters = [
            {"name": "@id", "value": config_id},
            {"name": "@user_id", "value": current_user.id}
        ]
        items = list(container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        if not items:
            return render_template('analysis/time_series_config_view.html', config=None)
        return render_template('analysis/time_series_config_view.html', config=items[0])
    except Exception as e:
        current_app.logger.error(f"Error obteniendo configuración de serie de tiempo: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return render_template('analysis/time_series_config_view.html', config=None)

# Eliminar una configuración de serie de tiempo guardada por el usuario actual
def delete_time_series_config_logic(config_id, current_user):
    """Elimina una configuración de serie de tiempo guardada por el usuario actual"""
    try:
        container = get_time_series_container()
        # Buscar el documento para asegurar que pertenece al usuario
        query = """
            SELECT * FROM c 
            WHERE c.id = @id 
            AND c.type = 'time_series_config' 
            AND c.user_id = @user_id
        """
        parameters = [
            {"name": "@id", "value": config_id},
            {"name": "@user_id", "value": current_user.id}
        ]
        items = list(container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        if not items:
            return jsonify({'error': 'No encontrada o no autorizada'}), 404
        # Eliminar el documento
        container.delete_item(item=config_id, partition_key=config_id)
        return jsonify({'success': True, 'message': 'Serie de tiempo eliminada exitosamente'})
    except Exception as e:
        current_app.logger.error(f"Error eliminando serie de tiempo: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

# Endpoint para obtener la configuración guardada como JSON puro
def get_time_series_config_json_logic(config_id, current_user):
    try:
        container = get_time_series_container()
        query = """
            SELECT * FROM c 
            WHERE c.id = @id 
            AND c.type = 'time_series_config' 
            AND c.user_id = @user_id
        """
        parameters = [
            {"name": "@id", "value": config_id},
            {"name": "@user_id", "value": current_user.id}
        ]
        items = list(container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        if not items:
            return jsonify({'error': 'No encontrada'}), 404
        return jsonify(items[0])
    except Exception as e:
        current_app.logger.error(f"Error obteniendo configuración de serie de tiempo (json): {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


