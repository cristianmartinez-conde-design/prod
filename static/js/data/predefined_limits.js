const PREDEFINED_LIMITS = {
    'MOVIMIENTO_MINA': {
        'yaxis_min': 0,
        'yaxis_max': 800,
        'lcl': 400,
        'ucl': 550
    },
    'EXTRACCION_MINA': {
        'yaxis_min': 0,
        'yaxis_max': 800,
        'lcl': 300,
        'ucl': 500
    },
    'PLANTA_CONCENTRADORA_TRATAMIENTO': {
        'yaxis_min': 0,
        'yaxis_max': 300,
        'lcl': 190,
        'ucl': 225
    },
    'TRANSPORTADO_STMG': {
        'yaxis_min': 0,
        'yaxis_max': 450,
        'lcl': 190,
        'ucl': 260
    },
    'PORC_SOLIDOS_STC': {
        'yaxis_min': 45,
        'yaxis_max': 75,
        'lcl': 59.9,
        'ucl': 65.1
    },
    'PORC_SOLIDOS_STR': {
        'yaxis_min': 50,
        'yaxis_max': 70,
        'lcl': 58,
        'ucl': 61
    },
    'ARENAS_PRODUCIDAS': {
        'yaxis_min': -50,
        'yaxis_max': 50,
        'lcl': 15,
        'ucl': 30
    },
    'ARENAS_COMPACTADAS': {
        'yaxis_min': -50,
        'yaxis_max': 50,
        'lcl': 15,
        'ucl': 30
    },
    'PUERTO_CU_FINO_FILTRADO_PAGABLE': {
        'yaxis_min': -1000,
        'yaxis_max': 3000,
        'lcl': 900,
        'ucl': 1400
    },
    'ENVIO_DESALADORA_PROMEDIO_DIA': {
        'yaxis_min': 100,
        'yaxis_max': 700,
        'lcl': 360,
        'ucl': 405
    },
    'COEFICIENTE_DE_MARCHA': {
        'yaxis_min': 30,
        'yaxis_max': 150,
        'lcl': 90,
        'ucl': 100
    },
    'TRANSPORTADO_STC': {
        'yaxis_min': 0,
        'yaxis_max': 7000,
        'lcl': 3500,
        'ucl': 4400
    },
    'PLANTA_CONCENTRADORA_RECUPERACION_CU': {
        'yaxis_min': 70,
        'yaxis_max': 100,
        'lcl': 88,
        'ucl': 94
    }
};

// Exportar para uso en otros archivos
if (typeof module !== 'undefined' && module.exports) {
    module.exports = PREDEFINED_LIMITS;
}