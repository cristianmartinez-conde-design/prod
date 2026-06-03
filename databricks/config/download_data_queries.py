query_download_data = """
  SELECT *
  FROM (
      SELECT
          fecha,
          id_kpi,
          unidad,
          id_kpi_visualizacion,
          cia,
          BUDGET,
          REAL,
          PM,
          CASE
              WHEN grupo='diario' THEN 'Diario'
              WHEN grupo='mensual' THEN 'Acumulado MTD'
              WHEN grupo='anual' THEN 'Acumulado YTD'
          END AS grupo
      FROM cen_provisioning.reportabilidad_cross_table_cen
      WHERE id_kpi IN ({id_kpi_visualizacion})
      AND CAST(fecha AS DATE) BETWEEN '{fecha_desde}' AND '{fecha_hasta}'
  ) t
  WHERE grupo IN ('{grupo}')
"""