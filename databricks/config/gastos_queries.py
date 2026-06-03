# query_download_gold_gastos_realvppto = """
# SELECT *
# FROM amsa_vpst.gold_gastos_realvppto
# """

query_download_gold_gastos_realvppto = """
  SELECT centro_costos, moneda_informe, mes, anio, compania, item_relevante
, sum(valor_real_mensual) as valor_real_mensual
, sum(valor_ppto_mensual) as valor_ppto_mensual
, sum(valor_diferencia_mensual) as valor_diferencia_mensual
, (sum(valor_real_mensual) - sum(valor_ppto_mensual))/sum(valor_ppto_mensual) as diferencia_porcentual_mensual
, sum(valor_real_ytd) as valor_real_ytd
, sum(valor_ppto_ytd) as valor_ppto_ytd
, sum(valor_diferencia_ytd) as valor_diferencia_ytd
, (sum(valor_real_ytd) - sum(valor_ppto_ytd))/sum(valor_ppto_ytd) as diferencia_porcentual_ytd
, origen
, 1 as nivel
FROM amsa_vpst.gold_gastos_realvppto
WHERE origen = 'Interno'
group by
centro_costos, moneda_informe, mes, anio, compania, item_relevante, origen

union all

SELECT centro_costos, moneda_informe, mes, anio, compania, item_relevante
, sum(valor_real_mensual) as sum_valor_real_mensual
, sum(valor_ppto_mensual) as sum_valor_ppto_mensual
, sum(valor_diferencia_mensual) as sum_valor_diferencia_mensual
, (sum(valor_real_mensual) - sum(valor_ppto_mensual))/sum(valor_ppto_mensual) as diferencia_porcentual_mensual
, sum(valor_real_ytd) as sum_valor_real_ytd
, sum(valor_ppto_ytd) as sum_valor_ppto_ytd
, sum(valor_diferencia_ytd) as sum_valor_diferencia_ytd
, (sum(valor_real_ytd) - sum(valor_ppto_ytd))/sum(valor_ppto_ytd) as diferencia_porcentual_ytd
, origen
, 2 as nivel
FROM amsa_vpst.gold_gastos_realvppto
WHERE origen = 'Distribuible'
group by
centro_costos, moneda_informe, mes, anio, compania, item_relevante, origen

union all

SELECT centro_costos, moneda_informe, mes, anio, compania, '1' AS item_relevante
, sum(valor_real_mensual) as sum_valor_real_mensual
, sum(valor_ppto_mensual) as sum_valor_ppto_mensual
, sum(valor_diferencia_mensual) as sum_valor_diferencia_mensual
, (sum(valor_real_mensual) - sum(valor_ppto_mensual))/sum(valor_ppto_mensual) as diferencia_porcentual_mensual
, sum(valor_real_ytd) as sum_valor_real_ytd
, sum(valor_ppto_ytd) as sum_valor_ppto_ytd
, sum(valor_diferencia_ytd) as sum_valor_diferencia_ytd
, (sum(valor_real_ytd) - sum(valor_ppto_ytd))/sum(valor_ppto_ytd) as diferencia_porcentual_ytd
, origen
, 1 as nivel
FROM amsa_vpst.gold_gastos_realvppto
WHERE origen = 'Distribuible'
group by
moneda_informe, mes, anio, compania, origen, centro_costos
"""

# query_download_gold_gastos_realvo66 = """
# SELECT *
# FROM amsa_vpst.gold_gastos_realvo66
# """


query_download_gold_gastos_realvo66 = """
  SELECT centro_costos, moneda_informe, mes, anio, compania, item_relevante
, sum(valor_real_mensual) as valor_real_mensual
, sum(valor_O66_mensual) as valor_O66_mensual
, sum(valor_diferencia_mensual) as valor_diferencia_mensual
, (sum(valor_real_mensual) - sum(valor_O66_mensual))/sum(valor_O66_mensual) as diferencia_porcentual_mensual
, sum(valor_real_ytd) as valor_real_ytd
, sum(valor_O66_ytd) as valor_O66_ytd
, sum(valor_diferencia_ytd) as valor_diferencia_ytd
, (sum(valor_real_ytd) - sum(valor_O66_ytd))/sum(valor_O66_ytd) as diferencia_porcentual_ytd
, origen
, 1 as nivel
FROM amsa_vpst.gold_gastos_realvO66
WHERE origen = 'Interno'
group by
centro_costos, moneda_informe, mes, anio, compania, item_relevante, origen

union all

SELECT centro_costos, moneda_informe, mes, anio, compania, item_relevante
, sum(valor_real_mensual) as sum_valor_real_mensual
, sum(valor_O66_mensual) as sum_valor_O66_mensual
, sum(valor_diferencia_mensual) as sum_valor_diferencia_mensual
, (sum(valor_real_mensual) - sum(valor_O66_mensual))/sum(valor_O66_mensual) as diferencia_porcentual_mensual
, sum(valor_real_ytd) as sum_valor_real_ytd
, sum(valor_O66_ytd) as sum_valor_O66_ytd
, sum(valor_diferencia_ytd) as sum_valor_diferencia_ytd
, (sum(valor_real_ytd) - sum(valor_O66_ytd))/sum(valor_O66_ytd) as diferencia_porcentual_ytd
, origen
, 2 as nivel
FROM amsa_vpst.gold_gastos_realvO66
WHERE origen = 'Distribuible'
group by
centro_costos, moneda_informe, mes, anio, compania, item_relevante, origen

union all

SELECT centro_costos, moneda_informe, mes, anio, compania, '1' AS item_relevante
, sum(valor_real_mensual) as sum_valor_real_mensual
, sum(valor_O66_mensual) as sum_valor_O66_mensual
, sum(valor_diferencia_mensual) as sum_valor_diferencia_mensual
, (sum(valor_real_mensual) - sum(valor_O66_mensual))/sum(valor_O66_mensual) as diferencia_porcentual_mensual
, sum(valor_real_ytd) as sum_valor_real_ytd
, sum(valor_O66_ytd) as sum_valor_O66_ytd
, sum(valor_diferencia_ytd) as sum_valor_diferencia_ytd
, (sum(valor_real_ytd) - sum(valor_O66_ytd))/sum(valor_O66_ytd) as diferencia_porcentual_ytd
, origen
, 1 as nivel
FROM amsa_vpst.gold_gastos_realvO66
WHERE origen = 'Distribuible'
group by
moneda_informe, mes, anio, compania, origen, centro_costos

"""

query_download_gold_gastos_realvppto_no_item_rel = """
SELECT *
FROM amsa_vpst.gold_gastos_realvppto_cecoUdist
"""

query_download_gold_gastos_realvo66_no_item_rel = """
SELECT *
FROM amsa_vpst.gold_gastos_realvo66_cecoUdist
"""

query_download_gold_contratos = """
SELECT *
FROM amsa_vpst.gold_contratos
"""


query_download_gold_gastos_realvppto_detalles = """
SELECT *
FROM amsa_vpst.gold_gastos_realvppto
"""

query_download_gold_gastos_realvo66_detalles= """
SELECT *
FROM amsa_vpst.gold_gastos_realvo66
"""
