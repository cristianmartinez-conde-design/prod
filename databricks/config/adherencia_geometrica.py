query_download_data = """
SELECT *
FROM amsa_provisioning.reportabilidad_data_entry_adherencia_geometrica
"""

query_download_data_cierre_mes = """
SELECT *
FROM amsa_provisioning.reportabilidad_data_entry_adherencia_geometrica_cierre_mes
"""

query_download_data_ppto = """
SELECT *
FROM delta.`/mnt/provisioning/amsa/vpst/reportabilidad/adherencia_geometrica/output_data_adh_geo_ppto`
"""

query_download_data_ppto_fases = """
SELECT *
FROM delta.`/mnt/provisioning/amsa/vpst/reportabilidad/adherencia_geometrica/output_data_adh_geo_fases_ppto`
"""