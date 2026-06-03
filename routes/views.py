@views_bp.route('/home')
@login_required
def home():
    # Static KPI data example
    kpi_data = {
        'data': [
            {
                'title': "Movimiento Mina",
                'value': 1000,
                'target': 950,
                'previous_value': 900,
                'percent_difference': 5.3,
                'mtd_prom': 980,
                'icon': "chart-bar",
                'unit': "tm",
                'unit_calc': "tm",
                'color': "primary",
                'thousands_separator': True,
                'decimals': 0
            },
            {
                'title': "Tratamiento Molienda",
                'value': 2000,
                'target': 2100,
                'previous_value': 2050,
                'percent_difference': -4.8,
                'mtd_prom': 2025,
                'icon': "chart-bar",
                'unit': "tm",
                'unit_calc': "tm",
                'color': "secondary",
                'thousands_separator': True,
                'decimals': 0
            }
        ],
        'last_update': "2024-01-01 12:00:00"
    }

    # Static table data example
    table_data = {
        'data': [
            {'Indicador': 'Cu Fino Producido', 'Unidad': 'tmf', 'Real WTD': 100, 'Plan Semanal': 110, 'Diff% WTD': '-9%'}
        ],
        'headers': [
            'Indicador', 'Unidad', 
            'Real WTD', 'Plan Semanal', 'Diff% WTD',
            'Real MTD', 'Plan Mensual', 'Diff% MTD',
            'Real YTD', 'Plan Anual', 'Diff% YTD'
        ],
        'options': {},
        'id': 'executive_report',
        'title': 'Reporte Ejecutivo'
    }

    # Static safety data example
    safety_data = {
        'accidents': 0,
        'incidents': 0,
        'last_update': "2024-01-01 12:00:00"
    }

    return render_template(
        'dashboard/home.html',
        username=current_user.name,
        kpis=kpi_data,
        last_update=kpi_data.get('last_update'),
        safety_data=safety_data,
        table_data=table_data
    )