// static/js/waterfall_renderer.js
// v5: Lógica avanzada migrada desde home.html

// console.log('🔧 [WF-RENDERER] Script INICIADO - v5');

(function () {
  // Helpers para identificar etiquetas
  const U = (l) => String(l || '').toUpperCase();
  function isStart(label) {
    const x = U(label);
    return x === 'PM' || x === 'BG' || x === 'BUDGET' || x === 'PRESUPUESTO';
  }
  function isREAL(label)  { return U(label) === 'REAL'; }
  function isDelta(label) {
    return !isStart(label) && !isREAL(label);
  }

  /**
   * Convierte valores simples [100, -10, 20, 110] en datos flotantes [[0, 100], [100, 90], [90, 110], [0, 110]]
   */
  function toFloatingData(labels, values) {
    const floats = [];
    let running = 0;

    for (let i = 0; i < labels.length; i++) {
      const lab = labels[i];
      const v   = Number(values[i] ?? 0);

      if (isStart(lab)) {
        floats.push([0, v]);
        running = v;
      } else if (isDelta(lab)) {
        const base = running;
        const top  = running + v;
        floats.push([base, top]);
        running = top;
      } else if (isREAL(lab)) {
        floats.push([0, v]);
      } else {
        // Fallback para etiquetas desconocidas
        if (running !== 0) {
          const base = running, top = running + v;
          floats.push([base, top]);
          running = top;
        } else {
          floats.push([0, v]);
        }
      }
    }
    return floats;
  }

  /**
   * Asigna colores a las barras
   */
  function pickColors(labels, values) {
    return values.map((val, idx) => {
      const lab = labels[idx];
      if (isStart(lab))  return '#00798D'; // PM o BG
      if (isREAL(lab))    return '#FFC000'; // REAL
      // Deltas
      return (Number(val) >= 0) ? '#2e7d32' : '#F44336'; // Verde / Rojo
    });
  }

  /**
   * Asegura que los datos estén en formato flotante [[base, top]]
   */
  function normalizeData(labels, data) {
    const looksFloating = Array.isArray(data?.[0]) && data[0].length === 2;
    return looksFloating ? data : toFloatingData(labels, data);
  }

  /**
   * Calcula los límites sugeridos del eje Y para dar margen
   */
  function getSuggestedLimits(floatData) {
    const nums = floatData.flatMap(d => [d[0], d[1]]);
    const minV = Math.min(...nums);
    const maxV = Math.max(...nums);
    const range = Math.max(1, maxV - minV);
    // Damos más margen arriba (para anotación) que abajo
    return { suggestedMax: maxV + range * 0.25, suggestedMin: minV - range * 0.1 };
  }

  /**
   * Plugin para dibujar líneas punteadas, anotación superior y la línea Y=0
   */
  const customAnnotationPlugin = (unit) => ({
    id: 'customAnnotation',
    beforeDraw: (chart) => {
      const { ctx, scales, chartArea } = chart;
      const yAxis = scales.y;

      // --- DIBUJAR LÍNEA EN Y = 0 ---
      if (yAxis.min <= 0 && yAxis.max >= 0) {
        const yZero = yAxis.getPixelForValue(0);
        // Aseguramos que la línea esté dentro del área visible del gráfico
        if (yZero >= chartArea.top && yZero <= chartArea.bottom) {
          ctx.save();
          ctx.strokeStyle = '#ced4da';
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(chartArea.left, yZero);
          ctx.lineTo(chartArea.right, yZero);
          ctx.stroke();
          ctx.restore();
        }
      }

      // --- RESTO DEL CÓDIGO (conexiones y anotación) ---
      const datasetMeta = chart.getDatasetMeta(0);
      const data = datasetMeta.data; // Barras
      const values = chart.data.datasets[0].data; // Valores [base, top]

      if (!data || data.length < 2) return;

      ctx.save();
      
      // --- 1. LÍNEAS CONECTORAS PUNTEADAS ---
      ctx.strokeStyle = '#666';
      ctx.lineWidth = 1;
      ctx.setLineDash([4, 4]);

      for (let i = 0; i < data.length - 1; i++) {
        const currentBar = data[i];
        const nextBar = data[i + 1];

        const currentBarRightEdge = currentBar.x + currentBar.width / 2;
        const nextBarLeftEdge = nextBar.x - nextBar.width / 2;
        
        // Y-coord del 'top' de la barra actual
        const currentTopY = yAxis.getPixelForValue(values[i][1]);
        
        let nextConnectorY;
        // Si es la penúltima barra (conectando a REAL)
        if (i === data.length - 2) {
          // Conecta al 'top' (final) de REAL
          nextConnectorY = yAxis.getPixelForValue(values[i+1][1]);
        } else {
          // Conecta al 'base' (inicio) de la siguiente barra delta
          nextConnectorY = yAxis.getPixelForValue(values[i+1][0]);
        }

        ctx.beginPath();
        ctx.moveTo(currentBarRightEdge, currentTopY);
        ctx.lineTo(nextBarLeftEdge, nextConnectorY);
        ctx.stroke();
      }
      
      ctx.setLineDash([]); // Restaurar líneas sólidas

      // --- 2. ANOTACIÓN SUPERIOR (PM vs REAL) ---
      const pmBar = data[0];
      const realBar = data[data.length - 1];
      const pmValue = values[0][1]; // top of PM/BG
      const realValue = values[values.length - 1][1]; // top of REAL

      const diff = realValue - pmValue;
      const percentDiff = pmValue !== 0 ? ((realValue / pmValue) * 100) - 100 : 0;

      const formattedDiff = Math.abs(diff).toLocaleString('es-CL', {
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
      });
      const formattedPercent = Math.abs(percentDiff).toFixed(1);

      const lineY = chartArea.top - 50; // 50px por encima del gráfico

      const xStart = pmBar.x;
      const xEnd = realBar.x;

      ctx.strokeStyle = '#000';
      ctx.lineWidth = 1;

      const gap = 60;
      const midX = (xStart + xEnd) / 2;

      // Línea horizontal
      ctx.beginPath();
      ctx.moveTo(xStart, lineY);
      ctx.lineTo(midX - gap, lineY);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(midX + gap, lineY);
      ctx.lineTo(xEnd, lineY);
      ctx.stroke();

      // Líneas verticales
      const labelYOffset = 30; // Distancia desde la barra
      const pmTargetY = pmBar.y - labelYOffset;
      ctx.beginPath();
      ctx.moveTo(xStart, lineY);
      ctx.lineTo(xStart, pmTargetY);
      ctx.stroke();

      const realTargetY = realBar.y - labelYOffset;
      ctx.beginPath();
      ctx.moveTo(xEnd, lineY);
      ctx.lineTo(xEnd, realTargetY);
      ctx.stroke();

      // Flecha
      ctx.beginPath();
      ctx.moveTo(xEnd - 5, realTargetY - 5);
      ctx.lineTo(xEnd, realTargetY);
      ctx.lineTo(xEnd + 5, realTargetY - 5);
      ctx.fill();

      // Texto
      ctx.font = 'lighter 20px Arial';
      ctx.textAlign = 'center';
      ctx.fillStyle = '#000';
      ctx.fillText(`${diff < 0 ? '−' : ''}${formattedDiff} ${unit}`, midX, lineY - 5);
      ctx.fillText(`(${percentDiff < 0 ? '−' : ''}${formattedPercent}%)`, midX, lineY + 15);

      ctx.restore();
    }
  });

  /**
   * La función de renderizado principal
   */
  window.renderWaterfallChart = function (el, labels, data, colors, unit = 'kt', overrideOptions = {}) {
    // console.log('🎯 [WF-RENDERER] Llamada a renderWaterfallChart', { 
      element: el ? 'ENCONTRADO' : 'NO ENCONTRADO',
      labels: labels?.length,
      data: data?.length,
      colors: colors?.length,
      unit: unit
    });

    if (!el || !window.Chart) {
      console.error('❌ [WF-RENDERER] Elemento o Chart no disponible');
      return;
    }

    // Registrar el plugin de datalabels (es seguro llamarlo múltiples veces)
    if (window.Chart && window.ChartDataLabels && !window.__CDL_REGISTERED_GLOBAL__) {
      try { 
        Chart.register(ChartDataLabels); 
        window.__CDL_REGISTERED_GLOBAL__ = true;
        // console.log('[wf] Renderer registered Datalabels');
      } catch(e){ console.error('[wf] Failed to register Datalabels', e); }
    }

    const floatData = normalizeData(labels, data);
	const { suggestedMax: defaultMax, suggestedMin: defaultMin } = getSuggestedLimits(floatData);

	// 2. Comprobar overrides
	const finalMin = (overrideOptions.min !== undefined) ? overrideOptions.min : defaultMin;
	const finalMax = (overrideOptions.max !== undefined) ? overrideOptions.max : defaultMax;
    const ctx = el.getContext('2d');

    const deltas = floatData.map(d => d[1] - d[0]);
    const usedColors = (Array.isArray(colors) && colors.length === labels.length)
      ? colors
      : pickColors(labels, deltas);

    if (el._wfChart) { try { el._wfChart.destroy(); } catch(_){} }

    el._wfChart = new Chart(ctx, {
      type: 'bar',
      data: { 
        labels, 
        datasets: [{ 
          data: floatData, 
          backgroundColor: usedColors, 
          borderColor: 'rgba(0,0,0,0.1)', 
          borderWidth: 1 
        }]
      },
      options: {
        responsive: true, 
        maintainAspectRatio: false, 
        layout: { padding: { top: 110 } }, // Espacio para anotación superior
        plugins: {
          legend: { display: false },
          tooltip: {
            enabled: true,
            callbacks: {
              label: (context) => {
                const [base, top] = context.parsed.y;
                const diff = top - base;
                const absDiff = Math.abs(diff);
                const formatted = absDiff.toLocaleString('es-CL', {
                  minimumFractionDigits: 0,
                  maximumFractionDigits: 0
                });
                return `${context.label}: ${diff < 0 ? '−' : ''}${formatted}`;
              }
            }
          },
          datalabels: {
            anchor: (context) => {
              const [base, top] = context.dataset.data[context.dataIndex];
              const diff = top - base;
              return diff >= 0 ? 'end' : 'start';
            },
            align: (context) => {
              const [base, top] = context.dataset.data[context.dataIndex];
              const diff = top - base;
              return diff >= 0 ? 'top' : 'bottom';
            },
            formatter: (value) => {
              const [base, top] = value;
              const diff = top - base;
              const absValue = Math.abs(diff);
              const formatted = absValue.toLocaleString('es-CL', {
                minimumFractionDigits: 0,
                maximumFractionDigits: 0
              });
              return diff < 0 ? `−${formatted}` : formatted;
            },
            color: (context) => {
              const label = context.chart.data.labels[context.dataIndex];
              const [base, top] = context.dataset.data[context.dataIndex];
              const diff = top - base;
              if (isStart(label) || isREAL(label)) {
                return '#000'; // Negro para PM/BG y REAL
              }
              return diff >= 0 ? '#2e7d32' : '#F44336'; // Verde / Rojo para deltas
            },
            font: { size: 14, weight: 'lighter' } // Ajustado para mejor legibilidad
          }
        },
        scales: {
          y: { 
            beginAtZero: false,
            grid: {
              drawBorder: true,          // mantenemos el eje X visible
              drawOnChartArea: false,    // ❌ NO dibujar líneas horizontales
              drawTicks: true,           // mantener ticks si los quieres
              color: 'rgba(0,0,0,0.0)',  // invisible (por si acaso)
            }, 
            max: finalMax, 
            min: finalMin,
            display: { display: false },
            border: { display: false },
            ticks: { display: false }
          },
          x: { 
            grid: {
              drawBorder: true,          // mantiene línea vertical del eje si la hubiera
              drawOnChartArea: false,    // ❌ NO dibujar líneas verticales
              drawTicks: true
            },
            border: { display: false },
            ticks: {
              display: true,
              padding: 5, // Padding normal
              font: (context) => {
                const label = context.tick.label;
                if (isStart(label) || isREAL(label)) {
                  return { size: 14, weight: 'bold' };
                }
                return { size: 14, weight: 'normal' };
              }
            } 
          }
        },
        animation: { duration: 300 }
      },
      plugins: [
        ChartDataLabels,
        customAnnotationPlugin(unit) // Pasa la unidad al plugin
      ]
    });

    return el._wfChart;
  };

//   console.log('✅ [WF-RENDERER] Función renderWaterfallChart registrada correctamente');
  window.__ChartUtils = window.__ChartUtils || {};
  window.__ChartUtils.normalizeData = normalizeData;
  window.__ChartUtils.getSuggestedLimits = getSuggestedLimits;
  
//   console.log('✅ [WF-RENDERER] Funciones auxiliares expuestas');
})();

// console.log('✅ [WF-RENDERER] Script COMPLETADO - función registrada:', typeof window.renderWaterfallChart);