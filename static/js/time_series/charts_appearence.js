class ChartAppearance {
  constructor() {
      this.defaultColors = {
          ps: '#4f43e5',      // azul
          real: '#10b911',        // verde
          st: '#f59e1b',        // naranja
          upperLimit: '#ef4444', // rojo
          lowerLimit: '#dc2626', // rojo oscuro
          limitLines: '#ef4444', // rojo
          limitPointSize: 4
      };

      this.initializeElements();
      this.setupEventListeners();
      this.loadSavedColors();
  }

  initializeElements() {
      this.realColor = document.getElementById('real-color');
      this.stColor = document.getElementById('st-color');
      this.psColor = document.getElementById('ps-color');
      this.upperLimitColor = document.getElementById('upper-limit-color');
      this.lowerLimitColor = document.getElementById('lower-limit-color');
      this.limitLinesColor = document.getElementById('limit-lines-color');
      this.limitPointSize = document.getElementById('limit-point-size');

      // Establecer colores por defecto
      this.realColor.value = this.defaultColors.real;
      this.stColor.value = this.defaultColors.st;
      this.psColor.value = this.defaultColors.ps;
      this.upperLimitColor.value = this.defaultColors.upperLimit;
      this.lowerLimitColor.value = this.defaultColors.lowerLimit;
      this.limitLinesColor.value = this.defaultColors.limitLines;
      this.limitPointSize.value = this.defaultColors.limitPointSize;
  }

  setupEventListeners() {
      const elements = [
          this.realColor, this.stColor, this.psColor,
          this.upperLimitColor, this.lowerLimitColor,
          this.limitLinesColor, this.limitPointSize
      ];

      elements.forEach(element => {
          element.addEventListener('change', () => {
              this.saveColors();
              // Actualizar gráficos si existen
              if (window.overviewChart) window.overviewChart.update();
              if (window.detailChart) window.detailChart.update();
          });
      });
  }

  generateRandomHexColor() {
      // Generate a random number between 0 and 0xFFFFFF and convert it to a hex string
      const randomColor = Math.floor(Math.random() * 0xFFFFFF).toString(16);
      // Ensure the hex string is always 6 characters long by padding with leading zeros if needed
      return `#${randomColor.padStart(6, '0')}`;
  }

  getColors() {
      return {
          real: this.realColor.value,
          st: this.stColor.value,
          ps: this.psColor.value,
      };
  }

  getDefaultColors() {
      return this.defaultColors;
  }

  saveColors() {
      localStorage.setItem('chartColors', JSON.stringify(this.getColors()));
  }

  loadSavedColors() {
      const savedColors = localStorage.getItem('chartColors');
      if (savedColors) {
          const colors = JSON.parse(savedColors);
          this.realColor.value = colors.real;
          this.stColor.value = colors.st;
          this.psColor.value = colors.ps;
      }
  }

  resetToDefaults() {
      Object.entries(this.defaultColors).forEach(([key, value]) => {
          const element = document.getElementById(`${key}-color`);
          if (element) {
              element.value = value;
          }
      });
      this.saveColors();
  }
} 