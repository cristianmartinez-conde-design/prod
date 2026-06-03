value_load_data = """
select 
  p_gio.id_kpi
  ,p_gio.nombre_visualizacion as id_kpi_visualizacion
  ,p_gio.certificacion_final
  ,p_gio.comentario_certificacion
  ,p_gio.nombre_fabrica
  ,p_gio.tag
  ,p_gio.nombre_propuesto
  ,p_gio.temporalidad
  ,p_gio.tipo_planificacion
  ,p_gio.proceso
  ,p_gio.sub_proceso
  ,p_gio.item
  ,p_gio.sub_item
  ,p_gio.nombre_visualizacion
  ,p_gio.comentarios
  ,p_gio.equipo
  ,p_gio.validacion_criterio_experto
  ,p_gio.unidad_de_medida
  ,p_gio.dominio
  ,p_gio.descripcion
  ,p_gio.formula
  ,p_gio.sistema_fuente
  ,p_gio.responsable
  ,p_gio.tag_real
  ,p_gio.tag_real_reemplazo
  ,p_gio.tag_plan_semanal
  ,p_gio.tag_plan_mensual
  ,p_gio.query
from mlp_raw.data_entry_glosario_nombres_plataforma_gio p_gio
where en_plataforma = 1
and p_gio.nombre_visualizacion is not null
and p_gio.id_kpi is not null
order by id_kpi ASC
"""

