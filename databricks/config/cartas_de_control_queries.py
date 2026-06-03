TABLE_DATA_QUERY ="""
WITH fechas_completas AS (
    SELECT DISTINCT fecha
    FROM mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_autogestion_grafico_new_portal
    WHERE fecha BETWEEN '{start_date}' AND '{end_date}'
),
datos_reales AS (
    -- Solo datos reales hasta hoy
    SELECT 
        fecha,
        id_kpi,
        tipo_dato,
        valor,
        unidad,
        grupo
    FROM mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_autogestion_grafico_new_portal
    WHERE id_kpi = '{selected_kpi}'
    AND tipo_dato = 'Real'
    AND fecha <= CURRENT_DATE()
),
datos_plan_actual AS (
    -- Datos de planes hasta hoy
    SELECT 
        fecha,
        id_kpi,
        tipo_dato,
        valor,
        unidad,
        grupo
    FROM mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_autogestion_grafico_new_portal
    WHERE id_kpi = '{selected_kpi}'
    AND tipo_dato IN ('St', 'Ps')
    AND fecha <= CURRENT_DATE()
),
datos_plan_futuro AS (
    -- Datos de planes futuros
    SELECT 
        fecha,
        id_kpi,
        tipo_dato,
        valor,
        unidad,
        grupo,
        ROW_NUMBER() OVER (PARTITION BY tipo_dato ORDER BY fecha DESC) as rn
    FROM mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_autogestion_grafico_new_portal
    WHERE id_kpi = '{selected_kpi}'
    AND tipo_dato IN ('St', 'Ps')
    AND fecha > CURRENT_DATE()
    AND fecha <= '{end_date}'
),
planes_combinados AS (
    -- Combinar planes actuales y futuros
    SELECT fecha, id_kpi, tipo_dato, valor, unidad, grupo
    FROM datos_plan_actual
    UNION ALL
    SELECT fecha, id_kpi, tipo_dato, valor, unidad, grupo
    FROM datos_plan_futuro
    WHERE rn = 1  -- Solo tomar el último valor para cada tipo de plan
)
SELECT 
    fc.fecha,
    COALESCE(r.id_kpi, p.id_kpi, '{selected_kpi}') as id_kpi,
    COALESCE(r.tipo_dato, p.tipo_dato) as tipo_dato,
    CASE 
        WHEN r.tipo_dato = 'Real' THEN r.valor
        WHEN p.tipo_dato IN ('St', 'Ps') THEN p.valor
    END as valor,
    COALESCE(r.unidad, p.unidad) as unidad,
    COALESCE(r.grupo, p.grupo) as grupo
FROM fechas_completas fc
LEFT JOIN datos_reales r
    ON fc.fecha = r.fecha
LEFT JOIN planes_combinados p
    ON fc.fecha = p.fecha
WHERE COALESCE(r.tipo_dato, p.tipo_dato) IN ('Real', 'St', 'Ps')
ORDER BY fc.fecha ASC
"""


KPI_OPTIONS_QUERY ="""
select 
    id_kpi
    ,item
    ,sub_item
    ,nivel
    ,grupo
    ,proceso
    ,sub_proceso
from mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_autogestion_grafico_new_portal
group by 
    id_kpi
    ,item
    ,sub_item
    ,nivel
    ,grupo
    ,proceso
    ,sub_proceso
order by 
    id_kpi
    ,item
    ,sub_item
    ,grupo asc
"""

KPI_DATA_DF = """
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
order by fecha asc
"""