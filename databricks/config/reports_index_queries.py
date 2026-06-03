
EXECUTIVE_REPORT_DAILY_VIEW_QUERY="""
    select * from mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_ejecutivo_diario_new_portal
    where fecha = '{date_str}'
    AND id_kpi = 'PUERTO_CU_FINO_FILTRADO_PAGABLE'
"""
WEEKLY_REPORT_CARD_QUERY="""
    SELECT * FROM delta.`/mnt/provisioning/mlp/gio/reportabilidad/framework_test_datamart_informe_semanal`
    where fecha_id = '{date_str}'
    AND kpi = 'Mineral Procesado'
    AND plan = 'Real / plan_mensual'
    and filtro_plan = 'plan_mensual'
    and filtro_time = 'FWTD'
    and unidad = 'kt'
    AND filtro_time NOT IN ('MTDO6M6', 'YTDO6M6');
"""
EXECUTIVE_REPORT_LAST_UPDATED_QUERY="""
    describe history mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_kpi_filtered_aux
    limit 1
"""

#