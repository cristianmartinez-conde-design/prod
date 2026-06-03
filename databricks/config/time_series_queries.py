QUERY_TABLE = """
select 
    fecha,
    id_kpi,
    tipo_dato,
    valor,
    unidad,
    grupo
from mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_autogestion_grafico_new_portal
where fecha between '{start_date}' and '{end_date}'
and tipo_dato in ('Real', 'St', 'Ps')
and grupo = 'diario'
""" 