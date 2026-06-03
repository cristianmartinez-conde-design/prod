OEE_REPORT_DATA_QUERY_DAY = """
select
id_kpi
,nombre_visualizacion
,unidad
,nivel
,valor as valor_day
FROM mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_planes_filtered_aux
where id_kpi in (
'PLANTA_CONCENTRADORA_TRATAMIENTO'
,'RENDIMIENTO'
,'COEFICIENTE_DE_MARCHA'
,'DISPONIBILIDAD_FISICA_CAEX'
,'UEBD_CAEX'
,'RENDIMIENTO_CAEX'
,'DISPONIBILIDAD_FISICA_CHANCADO'
,'UEBD_CHANCADO'
,'RENDIMIENTO_CHANCADO'
,'PLANTA_CONCENTRADORA_TRATAMIENTO'
,'COEFICIENTE_DE_MARCHA'
,'PLANTA_CONCENTRADORA_RECUPERACION_CU'
,'LEY_CONCENTRADO_CU'
)
and timestamp = '{fecha_actual}T00:00:00.000+00:00'
and nivel = 'DAY'
and unidad is not null
"""
OEE_REPORT_DATA_QUERY_DAYM = """
select
id_kpi
,nombre_visualizacion
,unidad
,nivel
,valor as valor_daym
FROM mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_planes_filtered_aux
where id_kpi in (
'PLANTA_CONCENTRADORA_TRATAMIENTO'
,'RENDIMIENTO'
,'COEFICIENTE_DE_MARCHA'
,'DISPONIBILIDAD_FISICA_CAEX'
,'UEBD_CAEX'
,'RENDIMIENTO_CAEX'
,'DISPONIBILIDAD_FISICA_CHANCADO'
,'UEBD_CHANCADO'
,'RENDIMIENTO_CHANCADO'
,'PLANTA_CONCENTRADORA_TRATAMIENTO'
,'COEFICIENTE_DE_MARCHA'
,'PLANTA_CONCENTRADORA_RECUPERACION_CU'
,'LEY_CONCENTRADO_CU'
)
and timestamp = '{fecha_actual}T00:00:00.000+00:00'
and nivel = 'DAYM'
and unidad is not null
"""
OEE_REPORT_DATA_QUERY_REAL = """
select
id_kpi
,nombre_visualizacion
,unidad
,nivel
,valor as valor_real
FROM mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_kpi_filtered_aux
where id_kpi in (
'PLANTA_CONCENTRADORA_TRATAMIENTO'
,'RENDIMIENTO'
,'COEFICIENTE_DE_MARCHA'
,'DISPONIBILIDAD_FISICA_CAEX'
,'UEBD_CAEX'
,'RENDIMIENTO_CAEX' 
,'DISPONIBILIDAD_FISICA_CHANCADO'
,'UEBD_CHANCADO'
,'RENDIMIENTO_CHANCADO'
,'PLANTA_CONCENTRADORA_TRATAMIENTO'
,'COEFICIENTE_DE_MARCHA'
,'PLANTA_CONCENTRADORA_RECUPERACION_CU'
,'LEY_CONCENTRADO_CU'
)
and timestamp = '{fecha_actual}T00:00:00.000+00:00'
and nivel = 'DAY'
and unidad is not null
"""
