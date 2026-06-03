# Queries for 'VALUE TREES'
query_trees = """
select 
id_kpi_visualizacion as id_kpi
,CAST(
      TRY_CAST(
          regexp_replace(valor, '[^0-9.-]', '') AS DOUBLE
      ) AS DECIMAL(18,5)
  ) AS valor
,unidad
,nivel
,tipo
FROM cen_provisioning.reportabilidad_value_tree_era_cen
WHERE substring(fecha, 1, 10) = '{date}'  
and nivel = '{nivel_real}'
and id_kpi_visualizacion in ({id_values_str})

UNION

select 
id_kpi_visualizacion as id_kpi
,CAST(
      TRY_CAST(
          regexp_replace(valor, '[^0-9.-]', '') AS DOUBLE
      ) AS DECIMAL(18,5)
  ) AS valor
,unidad
,nivel
,tipo
FROM cen_provisioning.reportabilidad_value_tree_era_cen
WHERE substring(fecha, 1, 10) = '{date}'
and nivel = '{nivel_plan}'
and id_kpi_visualizacion in ({id_values_str})
"""# date format yyyy-mm-dd