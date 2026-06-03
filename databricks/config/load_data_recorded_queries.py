value_load_recorded_data = """
select 
   proceso,
   `sub-proceso` AS sub_proceso,
   item,
   tipo_planificacion,
   tag,
   nombre_visualizacion AS id_kpi_visualizacion,
   equipo
from  mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_kpi_tag
order by 
   nombre_visualizacion
  ASC
"""