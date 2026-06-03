WEEKLY_REPORT_DATA_QUERY = """
SELECT
  id_kpi,
  DATE(timestamp) AS d,
  plan_reporte,
  nivel_reporte,
  MAX(valor) AS valor
FROM delta.`/mnt/provisioning/amsa/vpst/reportabilidad/plataforma/cross/input_data_reportes_cross_data_vpst`
WHERE nivel_reporte IN ('DAY','MTD','YTD')
  AND plan_reporte IN ('REAL','PM','BUDGET','FORECAST','OUTLOOK')
  AND id_kpi IN ({kpi_list})
  AND DATE(timestamp) BETWEEN '{start_of_year}' AND '{end_of_month}'
GROUP BY id_kpi, DATE(timestamp), plan_reporte, nivel_reporte
ORDER BY id_kpi, d, plan_reporte, nivel_reporte
"""

WEEKLY_BALANCE_LIBRO_MTDCB_QUERY = """
SELECT
  id_kpi,
  DATE(timestamp) AS d,
  plan_reporte,
  nivel_reporte,
  MAX(valor) AS valor
FROM amsa_provisioning.vpst_reportabilidad_cross_informes_cross_input_data_reportes_cross_cierre_balance
WHERE nivel_reporte IN ('MTDCB')
  AND plan_reporte IN ('REAL','BUDGET')
  AND id_kpi IN ({kpi_list})
  AND DATE(timestamp) BETWEEN '{start_of_year}' AND '{end_of_month}'
GROUP BY id_kpi, DATE(timestamp), plan_reporte, nivel_reporte
ORDER BY id_kpi, d, plan_reporte, nivel_reporte
"""