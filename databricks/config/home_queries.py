# Queries for Home Dashboard 2
SECURITY_QUERY = """
SELECT 
timestamp,
id_tag,
CASE 
  WHEN id_tag = '000:CANT_AAP_D' THEN 'AAP'
  WHEN id_tag = '000:CANT_IF_D' THEN 'IF'
  WHEN id_tag = '000:CANT_CTP_D' THEN 'CTP'
END AS kpi,
valor
FROM delta.`/mnt/raw/mlp/pi_system/recorded_data`
WHERE timestamp = (
    SELECT max(timestamp)
    FROM delta.`/mnt/raw/mlp/pi_system/recorded_data`
    WHERE id_tag IN ('000:CANT_AAP_D', '000:CANT_IF_D', '000:CANT_CTP_D')
)
AND id_tag IN ('000:CANT_AAP_D', '000:CANT_IF_D', '000:CANT_CTP_D')
"""

TABLE_GENERAL_QUERY = """
WITH main_data AS (
  SELECT
      id_kpi,
      ANY_VALUE(unidad) AS unidad,
      ANY_VALUE(kpi_nombre_grafico) AS kpi_nombre_grafico,
      ANY_VALUE(cia) AS cia,
      ANY_VALUE(mina) AS mina,

      -- DAY
      MAX(CASE WHEN nivel_reporte = 'DAY' AND plan_reporte = 'PM' THEN valor END) AS day_pm,
      MAX(CASE WHEN nivel_reporte = 'DAY' AND plan_reporte = 'REAL' THEN valor END) AS day_real,
      MAX(CASE WHEN nivel_reporte = 'DAY' AND plan_reporte = 'REAL' THEN valor END) 
        - MAX(CASE WHEN nivel_reporte = 'DAY' AND plan_reporte = 'PM' THEN valor END) AS day_ratio_real_sub_pm,
      CASE 
          WHEN MAX(CASE WHEN nivel_reporte = 'DAY' AND plan_reporte = 'PM' THEN valor END) = 0 THEN NULL
          ELSE 
              MAX(CASE WHEN nivel_reporte = 'DAY' AND plan_reporte = 'REAL' THEN valor END) * 100.0 / 
              MAX(CASE WHEN nivel_reporte = 'DAY' AND plan_reporte = 'PM' THEN valor END)
      END AS day_ratio_real_div_pm,

      -- WTD
      MAX(CASE WHEN nivel_reporte = 'WTD' AND plan_reporte = 'PM' THEN valor END) AS wtd_pm,
      MAX(CASE WHEN nivel_reporte = 'WTD' AND plan_reporte = 'REAL' THEN valor END) AS wtd_real,
      MAX(CASE WHEN nivel_reporte = 'WTD' AND plan_reporte = 'REAL' THEN valor END) 
        - MAX(CASE WHEN nivel_reporte = 'WTD' AND plan_reporte = 'PM' THEN valor END) AS wtd_ratio_real_sub_pm,
      CASE 
          WHEN MAX(CASE WHEN nivel_reporte = 'WTD' AND plan_reporte = 'PM' THEN valor END) = 0 THEN NULL
          ELSE 
              MAX(CASE WHEN nivel_reporte = 'WTD' AND plan_reporte = 'REAL' THEN valor END) * 100.0 / 
              MAX(CASE WHEN nivel_reporte = 'WTD' AND plan_reporte = 'PM' THEN valor END)
      END AS wtd_ratio_real_div_pm,

      -- MTD
      MAX(CASE WHEN nivel_reporte = 'MTD' AND plan_reporte = 'BUDGET' THEN valor END) AS mtd_budget,
      MAX(CASE WHEN nivel_reporte = 'MTD' AND plan_reporte = 'FORECAST' THEN valor END) AS mtd_f39,
      MAX(CASE WHEN nivel_reporte = 'MTD' AND plan_reporte = 'OUTLOOK' THEN valor END) AS mtd_o66,
      MAX(CASE WHEN nivel_reporte = 'MTD' AND plan_reporte = 'PM' THEN valor END) AS mtd_pm,
      MAX(CASE WHEN nivel_reporte = 'MTD' AND plan_reporte = 'REAL' THEN valor END) AS mtd_real,
      MAX(CASE WHEN nivel_reporte = 'MTD' AND plan_reporte = 'REAL' THEN valor END) 
        - MAX(CASE WHEN nivel_reporte = 'MTD' AND plan_reporte = 'PM' THEN valor END) AS mtd_ratio_real_sub_pm,
      CASE 
          WHEN MAX(CASE WHEN nivel_reporte = 'MTD' AND plan_reporte = 'PM' THEN valor END) = 0 THEN NULL
          ELSE 
              MAX(CASE WHEN nivel_reporte = 'MTD' AND plan_reporte = 'REAL' THEN valor END) * 100.0 /
              MAX(CASE WHEN nivel_reporte = 'MTD' AND plan_reporte = 'PM' THEN valor END)
      END AS mtd_ratio_real_div_pm,

      -- YTD
      MAX(CASE WHEN nivel_reporte = 'YTD' AND plan_reporte = 'BUDGET' THEN valor END) AS ytd_budget,
      MAX(CASE WHEN nivel_reporte = 'YTD' AND plan_reporte = 'FORECAST' THEN valor END) AS ytd_f39,
      MAX(CASE WHEN nivel_reporte = 'YTD' AND plan_reporte = 'OUTLOOK' THEN valor END) AS ytd_o66,
      MAX(CASE WHEN nivel_reporte = 'YTD' AND plan_reporte = 'REAL' THEN valor END) AS ytd_real,
      MAX(CASE WHEN nivel_reporte = 'YTD' AND plan_reporte = 'REAL' THEN valor END) 
        - MAX(CASE WHEN nivel_reporte = 'YTD' AND plan_reporte = 'BUDGET' THEN valor END) AS ytd_ratio_real_sub_budget,
      CASE 
          WHEN MAX(CASE WHEN nivel_reporte = 'YTD' AND plan_reporte = 'BUDGET' THEN valor END) = 0 THEN NULL
          ELSE 
              MAX(CASE WHEN nivel_reporte = 'YTD' AND plan_reporte = 'REAL' THEN valor END) * 100.0 /
              MAX(CASE WHEN nivel_reporte = 'YTD' AND plan_reporte = 'BUDGET' THEN valor END)
      END AS ytd_ratio_real_div_budget

  FROM delta.`/mnt/provisioning/amsa/vpst/reportabilidad/cross/informes_cross/input_data_reportes_cross_data_vpst`
  WHERE nivel_reporte IN ('DAY', 'WTD', 'MTD', 'YTD')
    AND plan_reporte IN ('REAL', 'PM', 'BUDGET', 'FORECAST', 'OUTLOOK')
    AND id_kpi IS NOT NULL
    AND valor IS NOT NULL
    AND date(timestamp) = '{yesterday_date}'
  GROUP BY id_kpi
),
budget_mensual AS (
  SELECT 
    id_kpi,
    valor AS mtd_budget_mensual
  FROM delta.`/mnt/provisioning/amsa/vpst/reportabilidad/cross/informes_cross/input_data_reportes_cross_data_vpst`
  WHERE nivel_reporte = 'MTD'
    AND plan_reporte = 'BUDGET'
    AND date(timestamp) = '{end_of_month_date}'
),
budget_anual AS (
  SELECT 
    id_kpi,
    valor AS ytd_budget_anual
  FROM delta.`/mnt/provisioning/amsa/vpst/reportabilidad/cross/informes_cross/input_data_reportes_cross_data_vpst`
  WHERE nivel_reporte = 'YTD'
    AND plan_reporte = 'BUDGET'
    AND date(timestamp) = '{end_of_year_date}'
)

SELECT 
  m.*,
  b.ytd_budget_anual,
  c.mtd_budget_mensual
FROM main_data m
LEFT JOIN budget_anual b ON m.id_kpi = b.id_kpi
LEFT JOIN budget_mensual c ON m.id_kpi = c.id_kpi

ORDER BY m.id_kpi;
"""

