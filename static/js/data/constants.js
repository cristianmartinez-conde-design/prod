export const CHART_CONFIG = {
  PADDING: 20,
  LINE_TENSION: 0.4,
  TOOLTIP_OPACITY: 0.95,
  LEGEND_BOX_WIDTH: 8,
  AXIS_ROTATION: 45,
  RANGE_PADDING: 0.1
};

export const COLORS = {
  GRID: '#e2e8f0',
  BORDER: '#e5e7eb',
  TEXT: '#1f2937'
};

export const LINE_TYPES = {
  Real: {
      borderWidth: 2,
      borderDash: [],
      initiallyVisible: true
  },
  St: {
      borderWidth: 1,
      borderDash: [5, 5],
      initiallyVisible: false
  },
  Ps: {
      borderWidth: 1,
      borderDash: [2, 2],
      initiallyVisible: false
  }
};