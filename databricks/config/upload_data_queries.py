# query_reportes_disponibles - Para llenar el combo de reportes
query_reportes_disponibles = """
    SELECT DISTINCT 
        id_reporte,
        nombre_reporte
    FROM cen_provisioning.reportabilidad_user_uploads
    ORDER BY id_reporte
"""

# query_secciones_por_reporte - Para llenar el combo de secciones
query_secciones_por_reporte = """
    SELECT DISTINCT 
        seccion
    FROM cen_provisioning.reportabilidad_user_uploads
    WHERE id_reporte = {id_reporte}
    ORDER BY seccion
"""

# query_origen_nivel_seccion - Obtener configuración de la sección
query_origen_nivel_seccion = """
    SELECT DISTINCT 
        origen,
        nivel
    FROM cen_provisioning.reportabilidad_user_uploads
    WHERE id_reporte = {id_reporte}
        AND seccion = '{seccion}'
    ORDER BY origen, nivel
"""

# query_weekly_data - Obtiene datos para la grilla
query_weekly_data = """
    SELECT 
        fecha,
        id_kpi,
        nombre_visualizacion,
        unidad,
        origen,
        nivel,
        valor,
        orden
    FROM cen_provisioning.reportabilidad_user_uploads
    WHERE id_reporte = {id_reporte}
        AND seccion = '{seccion}'
        AND fecha = '{lunes}'
    ORDER BY id_kpi, origen, nivel
"""

# query_update_valor - Actualiza un valor específico
query_update_valor = """
    UPDATE cen_provisioning.reportabilidad_user_uploads
    SET valor = {nuevo_valor},
        user_insercion = '{user}',
        timestamp_insercion = from_utc_timestamp(current_timestamp(), 'America/Santiago')
    WHERE id_reporte = {id_reporte}
        AND seccion = '{seccion}'
        AND fecha = '{fecha}'
        AND id_kpi = '{id_kpi}'
        AND origen = '{origen}'
        AND nivel = '{nivel}'
"""

# query_merge_update - Actualiza múltiples valores en una sola operación
query_merge_update = """
    MERGE INTO cen_provisioning.reportabilidad_user_uploads AS target
    USING (
        SELECT 
            id_reporte, 
            seccion, 
            fecha, 
            id_kpi, 
            origen, 
            nivel, 
            valor, 
            user_insercion
        FROM (
            VALUES {valores_sql}
        ) AS source(id_reporte, seccion, fecha, id_kpi, origen, nivel, valor, user_insercion)
    ) AS source
    ON target.id_reporte = source.id_reporte
       AND target.seccion = source.seccion
       AND target.fecha = source.fecha
       AND target.id_kpi = source.id_kpi
       AND target.origen = source.origen
       AND target.nivel = source.nivel
    WHEN MATCHED THEN
        UPDATE SET 
            valor = source.valor,
            user_insercion = source.user_insercion,
            timestamp_insercion = from_utc_timestamp(current_timestamp(), 'America/Santiago')
    WHEN NOT MATCHED THEN
        INSERT (
            id_reporte, 
            seccion, 
            fecha, 
            id_kpi, 
            origen, 
            nivel, 
            valor, 
            user_insercion, 
            timestamp_insercion
        )
        VALUES (
            source.id_reporte, 
            source.seccion, 
            source.fecha, 
            source.id_kpi, 
            source.origen, 
            source.nivel, 
            source.valor, 
            source.user_insercion,
            from_utc_timestamp(current_timestamp(), 'America/Santiago')
        )
"""