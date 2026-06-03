EXECUTIVE_REPORT_MONTHLY_VIEW_QUERY = """
    select * from mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_ejecutivo_mensual_new_portal
    where timestamp = '{date_str}'
    AND id_kpi IN ({kpi_ids})
"""

EXECUTIVE_REPORT_DAILY_VIEW_QUERY="""
    select * from mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_ejecutivo_diario_new_portal
    where fecha = '{date_str}'
    AND id_kpi IN ({kpi_ids})
"""

METEOROLOGY_REPORT_MONTHLY_VIEW_QUERY="""
    SELECT *
    FROM delta.`/mnt/provisioning/mlp/gio/reportabilidad/framework_plataforma_operacional_grafico_segur_meteo_dm`
    WHERE kpi IN ('NIEVE_MLP','NIEVE_CHACAY', 'PRECIPITACIONES_MLP','PRECIPITACIONES_CHACAY')
    AND timestamp = '{date_str}'
    AND nivel = 'YTD'
    order by orden ASC
"""

MEDIO_AMBIENTE_REPORT_MONTHLY_VIEW_QUERY="""
    SELECT timestamp, kpi,valor_real,valor_plan
    FROM delta.`/mnt/provisioning/mlp/gio/reportabilidad/framework_plataforma_operacional_grafico_segur_meteo_dm`
    WHERE kpi IN ('MP10_HOTELMINA','MP10_CHACAY') 
    AND nivel = 'MTD'
    AND SUBSTRING(timestamp,1,4) = date_format(current_date(), 'yyyy')
    order by orden ASC
"""

SEGUDIDAD_REPORT_MONTHLY_VIEW_QUERY="""
    SELECT timestamp,kpi,valor_real,valor_plan
    FROM delta.`/mnt/provisioning/mlp/gio/reportabilidad/framework_plataforma_operacional_grafico_segur_meteo_dm`
    WHERE kpi IN ('AAP','IF','CTP') 
    AND nivel = 'MTD'
    AND SUBSTRING(timestamp,1,4) = date_format(current_date(), 'yyyy')
    order by orden ASC
"""

HOURLY_MP10_QUERY="""
    select *
    from delta.`/mnt/raw/mlp/pi_system/recorded_data`
    where id_tag in ('100:EMMIN3.MP10','300:EMCHY.MP10')
    and substring(timestamp,1,10) = '{date_str}'
    order by timestamp ASC
"""
