query_true_data = """
SELECT 
--timestampadd(HOUR, -3, timestamp) AS timestamp
timestamp
,id_tag as id_kpi
,CAST(valor AS DECIMAL(10,2)) AS valor
--FROM delta.`/mnt/raw/mlp/pi_system/recorded_data`
from mlp_raw.pi_system_data
where id_tag IN ({id_kpi_visualizacion})
and timestamp BETWEEN '{fecha_desde}' and '{fecha_hasta}'
order by timestamp
"""

