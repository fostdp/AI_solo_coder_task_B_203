/**
 * features.js — 新功能模块
 * 包含：材料对比、跨时代对比、泥沙磨损、虚拟体验
 */
(function (global) {
  'use strict';

  const API_BASE = window.location.origin;

  // ========== 1. Tab 导航管理 ==========
  class TabManager {
    constructor() {
      this.tabs = document.querySelectorAll('.tab-btn');
      this.contents = document.querySelectorAll('.tab-content');
      this.init();
    }

    init() {
      this.tabs.forEach(tab => {
        tab.addEventListener('click', (e) => this.switchTab(e.target.dataset.tab));
      });
    }

    switchTab(tabId) {
      this.tabs.forEach(t => t.classList.remove('active'));
      this.contents.forEach(c => c.classList.remove('active'));

      const activeTab = document.querySelector(`.tab-btn[data-tab="${tabId}"]`);
      const activeContent = document.getElementById(`tab-${tabId}`);

      if (activeTab) activeTab.classList.add('active');
      if (activeContent) activeContent.classList.add('active');

      if (tabId === 'materials' && !window._materialInit) {
        initMaterialComparison();
        window._materialInit = true;
      }
      if (tabId === 'cross_era' && !window._crossEraInit) {
        initCrossEraComparison();
        window._crossEraInit = true;
      }
      if (tabId === 'wear' && !window._wearInit) {
        initWearAnalysis();
        window._wearInit = true;
      }
      if (tabId === 'experience' && !window._expInit) {
        initVirtualExperience();
        window._expInit = true;
      }
    }
  }

  // ========== 2. 材料对比模块 ==========
  let materialRadarChart = null;
  let rpmSweepChart = null;

  function initMaterialComparison() {
    loadMaterials();
    bindMaterialEvents();
    initMaterialCharts();
  }

  async function loadMaterials() {
    try {
      const r = await fetch(API_BASE + '/api/materials');
      const data = await r.json();
      const container = document.getElementById('materialCheckboxes');
      if (!container) return;

      container.innerHTML = data.materials.map(m => `
        <label class="material-checkbox">
          <input type="checkbox" value="${m.id}" ${m.id === 'tielimu' || m.id === 'yuchuangmu' || m.id === 'xiangjiaomu' ? 'checked' : ''}>
          <span class="mat-name">${m.name}</span>
          <span class="mat-type badge-small ${m.category === 'ancient' ? 'badge-ancient' : 'badge-modern'}">${m.category === 'ancient' ? '古代' : '现代'}</span>
        </label>
      `).join('');
    } catch (e) {
      console.error('加载材料列表失败', e);
    }
  }

  function bindMaterialEvents() {
    const rpmSlider = document.getElementById('matRpm');
    const rpmVal = document.getElementById('matRpmValue');
    const loadSlider = document.getElementById('matLoad');
    const loadVal = document.getElementById('matLoadValue');
    const compareBtn = document.getElementById('matCompareBtn');

    if (rpmSlider && rpmVal) {
      rpmSlider.addEventListener('input', () => {
        rpmVal.textContent = rpmSlider.value;
      });
    }
    if (loadSlider && loadVal) {
      loadSlider.addEventListener('input', () => {
        loadVal.textContent = loadSlider.value;
      });
    }
    if (compareBtn) {
      compareBtn.addEventListener('click', runMaterialComparison);
    }

    setTimeout(runMaterialComparison, 500);
  }

  function initMaterialCharts() {
    const radarCtx = document.getElementById('materialRadarChart');
    const sweepCtx = document.getElementById('rpmSweepChart');

    if (radarCtx && Chart) {
      materialRadarChart = new Chart(radarCtx, {
        type: 'radar',
        data: { labels: [], datasets: [] },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { labels: { color: '#e0e0e0' } },
            title: { display: true, text: '材料性能雷达图', color: '#fff', font: { size: 14 } },
          },
          scales: {
            r: {
              angleLines: { color: 'rgba(255,255,255,0.1)' },
              grid: { color: 'rgba(255,255,255,0.1)' },
              pointLabels: { color: '#b0bec5' },
              ticks: { color: '#78909c', backdropColor: 'transparent' },
              suggestedMin: 0,
              suggestedMax: 100,
            },
          },
        },
      });
    }

    if (sweepCtx && Chart) {
      rpmSweepChart = new Chart(sweepCtx, {
        type: 'line',
        data: { labels: [], datasets: [] },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          interaction: { mode: 'index', intersect: false },
          plugins: {
            legend: { labels: { color: '#e0e0e0' } },
            title: { display: true, text: '转速-摩擦系数曲线', color: '#fff', font: { size: 14 } },
          },
          scales: {
            x: {
              title: { display: true, text: '转速 (RPM)', color: '#aaa' },
              ticks: { color: '#aaa' },
              grid: { color: 'rgba(255,255,255,0.05)' },
            },
            y: {
              title: { display: true, text: '摩擦系数', color: '#aaa' },
              ticks: { color: '#aaa' },
              grid: { color: 'rgba(255,255,255,0.05)' },
            },
          },
        },
      });
    }
  }

  async function runMaterialComparison() {
    const checkboxes = document.querySelectorAll('#materialCheckboxes input:checked');
    const materialIds = Array.from(checkboxes).map(c => c.value);

    if (materialIds.length === 0) {
      alert('请至少选择一种材料');
      return;
    }

    const rpm = Number(document.getElementById('matRpm')?.value || 30);
    const load_n = Number(document.getElementById('matLoad')?.value || 1000);

    try {
      const r = await fetch(API_BASE + '/api/materials/compare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ material_ids: materialIds, rpm, load_n, temperature_c: 20 }),
      });
      const data = await r.json();
      updateMaterialRadar(data);
      updateMaterialCards(data);
      loadRpmSweep(materialIds);
    } catch (e) {
      console.error('材料对比失败', e);
    }
  }

  function updateMaterialRadar(data) {
    if (!materialRadarChart || !data.ranked_results) return;

    const labels = ['效率评分', '承载能力', '耐磨性能', '热性能'];
    const colors = ['#4fc3f7', '#81c784', '#ffb74d', '#f06292', '#ba68c8', '#ffd54f'];

    const datasets = data.ranked_results.map((r, i) => ({
      label: r.material_name,
      data: [
        r.scores.efficiency_score,
        r.scores.load_capacity_score,
        r.scores.wear_resistance_score,
        r.scores.thermal_performance_score,
      ],
      borderColor: colors[i % colors.length],
      backgroundColor: colors[i % colors.length] + '33',
      borderWidth: 2,
      pointBackgroundColor: colors[i % colors.length],
    }));

    materialRadarChart.data.labels = labels;
    materialRadarChart.data.datasets = datasets;
    materialRadarChart.update();
  }

  function updateMaterialCards(data) {
    const container = document.getElementById('materialCards');
    if (!container || !data.ranked_results) return;

    container.innerHTML = data.ranked_results.map((r, idx) => {
      const score = r.scores.overall_score.toFixed(1);
      const cat = r.category === 'ancient' ? '古代材料' : '现代材料';
      return `
        <div class="material-card ${r.category}">
          <h3>${idx + 1}. ${r.material_name}</h3>
          <div class="mat-subtitle">${r.scientific_name} · ${cat}</div>
          <div class="score-ring" style="--score: ${score}">
            <span class="score-value">${score}</span>
          </div>
          <div class="mat-props">
            <div class="mat-prop">
              <span class="prop-label">摩擦系数</span>
              <span class="prop-value">${r.friction.friction_coefficient_wet.toFixed(4)}</span>
            </div>
            <div class="mat-prop">
              <span class="prop-label">磨损率(μm/h)</span>
              <span class="prop-value">${r.wear.wear_rate_um_hour.toFixed(3)}</span>
            </div>
            <div class="mat-prop">
              <span class="prop-label">最大压力(MPa)</span>
              <span class="prop-value">${r.pressure.max_allowable_pressure_mpa}</span>
            </div>
            <div class="mat-prop">
              <span class="prop-label">最高温度(°C)</span>
              <span class="prop-value">${r.thermal.max_allowable_temp_c}</span>
            </div>
          </div>
          <div style="margin-top:10px;font-size:12px;color:#78909c;">${r.description}</div>
        </div>
      `;
    }).join('');
  }

  async function loadRpmSweep(materialIds) {
    if (!rpmSweepChart || materialIds.length === 0) return;

    const colors = ['#4fc3f7', '#81c784', '#ffb74d', '#f06292', '#ba68c8', '#ffd54f'];
    const load_n = Number(document.getElementById('matLoad')?.value || 1000);

    const datasets = [];
    let labels = [];

    for (let i = 0; i < materialIds.length; i++) {
      try {
        const r = await fetch(API_BASE + `/api/materials/${materialIds[i]}/rpm_sweep?rpm_min=5&rpm_max=100&rpm_steps=20&load_n=${load_n}`);
        const data = await r.json();
        const curve = data.material_curves?.[materialIds[i]] || [];

        if (i === 0) {
          labels = curve.map(d => d.rpm.toFixed(0));
        }

        const matName = curve[0] ? '' : materialIds[i];
        datasets.push({
          label: matName || materialIds[i],
          data: curve.map(d => d.friction_coefficient),
          borderColor: colors[i % colors.length],
          backgroundColor: 'transparent',
          borderWidth: 2,
          tension: 0.3,
          pointRadius: 3,
        });
      } catch (e) {
        console.error(`加载 ${materialIds[i]} 转速曲线失败`, e);
      }
    }

    rpmSweepChart.data.labels = labels;
    rpmSweepChart.data.datasets = datasets;
    rpmSweepChart.update();
  }

  // ========== 3. 跨时代对比模块 ==========
  let evolutionChart = null;

  function initCrossEraComparison() {
    initEvolutionChart();
    document.getElementById('crossEraBtn')?.addEventListener('click', loadCrossEraComparison);
    setTimeout(loadCrossEraComparison, 300);
  }

  function initEvolutionChart() {
    const ctx = document.getElementById('evolutionChart');
    if (!ctx || !Chart) return;

    evolutionChart = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: ['摩擦降低', '耐磨提升', '承载力提升', '耐温提升', '综合评分'],
        datasets: [{
          label: '技术进步幅度 (%)',
          data: [],
          backgroundColor: [
            'rgba(79, 195, 247, 0.6)',
            'rgba(129, 199, 132, 0.6)',
            'rgba(255, 183, 77, 0.6)',
            'rgba(240, 98, 146, 0.6)',
            'rgba(186, 104, 200, 0.6)',
          ],
          borderColor: [
            '#4fc3f7', '#81c784', '#ffb74d', '#f06292', '#ba68c8',
          ],
          borderWidth: 2,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          title: { display: true, text: '从古代到现代的技术演进 (%)', color: '#fff', font: { size: 14 } },
        },
        scales: {
          x: {
            ticks: { color: '#aaa' },
            grid: { color: 'rgba(255,255,255,0.05)' },
          },
          y: {
            beginAtZero: true,
            title: { display: true, text: '提升幅度 (%)', color: '#aaa' },
            ticks: { color: '#aaa' },
            grid: { color: 'rgba(255,255,255,0.05)' },
          },
        },
      },
    });
  }

  async function loadCrossEraComparison() {
    try {
      const r = await fetch(API_BASE + '/api/comparison/cross_era?rpm=30&load_n=1000&temperature_c=20');
      const data = await r.json();

      const ancientFeat = document.getElementById('ancientFeatures');
      const modernFeat = document.getElementById('modernFeatures');
      const ancientStats = document.getElementById('ancientStats');
      const modernStats = document.getElementById('modernStats');
      const techEvo = document.getElementById('techEvolution');

      if (ancientFeat && data.ancient?.era_features) {
        ancientFeat.innerHTML = '<ul>' + data.ancient.era_features.map(f => `<li>${f}</li>`).join('') + '</ul>';
      }
      if (modernFeat && data.modern?.era_features) {
        modernFeat.innerHTML = '<ul>' + data.modern.era_features.map(f => `<li>${f}</li>`).join('') + '</ul>';
      }

      if (ancientStats && data.ancient?.best_material) {
        const bestAncient = data.ancient.best_material;
        const avgScore = data.ancient.average_score.toFixed(1);
        ancientStats.innerHTML = `
          <div class="era-stat-item">
            <span class="era-stat-label">最佳材料</span>
            <span class="era-stat-value">${bestAncient.name}</span>
          </div>
          <div class="era-stat-item">
            <span class="era-stat-label">综合评分</span>
            <span class="era-stat-value">${bestAncient.overall_score.toFixed(1)}</span>
          </div>
          <div class="era-stat-item">
            <span class="era-stat-label">平均评分</span>
            <span class="era-stat-value">${avgScore}</span>
          </div>
          <div class="era-stat-item">
            <span class="era-stat-label">材料数量</span>
            <span class="era-stat-value">${data.ancient.materials?.materials_analyzed || 0} 种</span>
          </div>
        `;
      }

      if (modernStats && data.modern?.best_material) {
        const bestModern = data.modern.best_material;
        const avgScore = data.modern.average_score.toFixed(1);
        modernStats.innerHTML = `
          <div class="era-stat-item">
            <span class="era-stat-label">最佳材料</span>
            <span class="era-stat-value">${bestModern.name}</span>
          </div>
          <div class="era-stat-item">
            <span class="era-stat-label">综合评分</span>
            <span class="era-stat-value">${bestModern.overall_score.toFixed(1)}</span>
          </div>
          <div class="era-stat-item">
            <span class="era-stat-label">平均评分</span>
            <span class="era-stat-value">${avgScore}</span>
          </div>
          <div class="era-stat-item">
            <span class="era-stat-label">材料数量</span>
            <span class="era-stat-value">${data.modern.materials?.materials_analyzed || 0} 种</span>
          </div>
        `;
      }

      if (techEvo && data.technology_evolution) {
        const evo = data.technology_evolution;
        techEvo.innerHTML = `
          <div class="evolution-item">
            <span class="evolution-label">摩擦降低</span>
            <span class="evolution-value">${evo.friction_reduction?.toFixed(1) || 0}%</span>
          </div>
          <div class="evolution-item">
            <span class="evolution-label">耐磨提升</span>
            <span class="evolution-value">${evo.wear_improvement?.toFixed(1) || 0}%</span>
          </div>
          <div class="evolution-item">
            <span class="evolution-label">承载力</span>
            <span class="evolution-value">+${evo.load_capacity_increase?.toFixed(1) || 0}%</span>
          </div>
          <div class="evolution-item">
            <span class="evolution-label">耐温提升</span>
            <span class="evolution-value">+${evo.temp_tolerance_increase?.toFixed(1) || 0}%</span>
          </div>
        `;

        if (evolutionChart) {
          evolutionChart.data.datasets[0].data = [
            evo.friction_reduction || 0,
            evo.wear_improvement || 0,
            evo.load_capacity_increase || 0,
            evo.temp_tolerance_increase || 0,
            evo.overall_score_improvement || 0,
          ];
          evolutionChart.update();
        }
      }
    } catch (e) {
      console.error('加载跨时代对比失败', e);
    }
  }

  // ========== 4. 泥沙磨损模块 ==========
  let wearCurveChart = null;
  let wearCompareChart = null;

  function initWearAnalysis() {
    initWearCharts();
    bindWearEvents();
    updateWearAnalysis();
  }

  function initWearCharts() {
    const curveCtx = document.getElementById('wearCurveChart');
    const compareCtx = document.getElementById('wearCompareChart');

    if (curveCtx && Chart) {
      wearCurveChart = new Chart(curveCtx, {
        type: 'line',
        data: { labels: [], datasets: [] },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            title: { display: true, text: '磨损率 vs 泥沙浓度', color: '#fff', font: { size: 14 } },
          },
          scales: {
            x: {
              title: { display: true, text: '泥沙浓度 (kg/m³)', color: '#aaa' },
              ticks: { color: '#aaa' },
              grid: { color: 'rgba(255,255,255,0.05)' },
            },
            y: {
              type: 'logarithmic',
              title: { display: true, text: '磨损率 (μm/h)', color: '#aaa' },
              ticks: { color: '#aaa' },
              grid: { color: 'rgba(255,255,255,0.05)' },
            },
          },
        },
      });
    }

    if (compareCtx && Chart) {
      wearCompareChart = new Chart(compareCtx, {
        type: 'bar',
        data: { labels: [], datasets: [] },
        options: {
          indexAxis: 'y',
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            title: { display: true, text: '各材料磨损率对比 (越低越好)', color: '#fff', font: { size: 14 } },
          },
          scales: {
            x: {
              type: 'logarithmic',
              title: { display: true, text: '磨损率 (μm/h)', color: '#aaa' },
              ticks: { color: '#aaa' },
              grid: { color: 'rgba(255,255,255,0.05)' },
            },
            y: {
              ticks: { color: '#aaa' },
              grid: { color: 'rgba(255,255,255,0.05)' },
            },
          },
        },
      });
    }
  }

  function bindWearEvents() {
    const wearMat = document.getElementById('wearMaterialSelect');
    const wearRpm = document.getElementById('wearRpm');
    const wearLoad = document.getElementById('wearLoad');
    const wearConc = document.getElementById('wearConc');

    if (wearRpm) {
      wearRpm.addEventListener('input', () => {
        document.getElementById('wearRpmValue').textContent = wearRpm.value;
        updateWearAnalysis();
      });
    }
    if (wearLoad) {
      wearLoad.addEventListener('input', () => {
        document.getElementById('wearLoadValue').textContent = wearLoad.value;
        updateWearAnalysis();
      });
    }
    if (wearConc) {
      wearConc.addEventListener('input', () => {
        document.getElementById('wearConcValue').textContent = wearConc.value;
        updateWearAnalysis();
      });
    }
    if (wearMat) {
      wearMat.addEventListener('change', () => {
        updateWearAnalysis();
        updateWearCurve();
      });
    }

    document.getElementById('wearCompareBtn')?.addEventListener('click', compareAllMaterialsWear);

    setTimeout(() => {
      updateWearCurve();
      compareAllMaterialsWear();
    }, 300);
  }

  async function updateWearAnalysis() {
    const mat = document.getElementById('wearMaterialSelect')?.value || 'tielimu';
    const rpm = Number(document.getElementById('wearRpm')?.value || 30);
    const load = Number(document.getElementById('wearLoad')?.value || 1000);
    const conc = Number(document.getElementById('wearConc')?.value || 5);

    try {
      const r = await fetch(API_BASE + `/api/wear/sediment/${mat}?rpm=${rpm}&load_n=${load}&sediment_concentration_kgm3=${conc}`);
      const data = await r.json();

      document.getElementById('wearRateResult').textContent = data.wear?.wear_rate_um_hour?.toFixed(4) + ' μm/h';
      const modeEl = document.getElementById('wearModeResult');
      const mode = data.abrasive?.wear_mode || 'normal';
      const modeMap = {
        'normal': '正常磨损',
        'mild_abrasion': '轻度磨粒',
        'moderate_abrasion': '中度磨粒',
        'severe_abrasion': '严重磨粒',
        'catastrophic_abrasion': '灾难性',
      };
      modeEl.textContent = modeMap[mode] || mode;
      modeEl.className = 'result-value badge wear-mode-' + mode.replace('_abrasion', '');

      document.getElementById('wearFactorResult').textContent = data.abrasive?.abrasive_factor?.toFixed(2) || '--';

      const lifeR = await fetch(API_BASE + `/api/wear/service_life/${mat}?sediment_concentration_kgm3=${conc}&rpm=${rpm}&load_n=${load}`);
      const lifeData = await lifeR.json();
      const lifeYears = lifeData.estimated_service_life?.years;
      document.getElementById('wearLifeResult').textContent =
        isFinite(lifeYears) ? lifeYears.toFixed(1) + ' 年' : '极长';
    } catch (e) {
      console.error('更新磨损分析失败', e);
    }
  }

  async function updateWearCurve() {
    if (!wearCurveChart) return;

    const mat = document.getElementById('wearMaterialSelect')?.value || 'tielimu';
    const rpm = Number(document.getElementById('wearRpm')?.value || 30);
    const load = Number(document.getElementById('wearLoad')?.value || 1000);

    try {
      const r = await fetch(API_BASE + `/api/wear/sediment_sweep/${mat}?rpm=${rpm}&load_n=${load}&conc_min=0&conc_max=50&conc_steps=25`);
      const data = await r.json();

      const labels = data.wear_curve?.map(d => d.sediment_concentration_kgm3.toFixed(1)) || [];
      const values = data.wear_curve?.map(d => d.wear_rate_um_hour) || [];

      wearCurveChart.data.labels = labels;
      wearCurveChart.data.datasets = [{
        label: data.material_name || mat,
        data: values,
        borderColor: '#ff9800',
        backgroundColor: 'rgba(255, 152, 0, 0.1)',
        borderWidth: 2,
        fill: true,
        tension: 0.3,
      }];
      wearCurveChart.update();
    } catch (e) {
      console.error('加载磨损曲线失败', e);
    }
  }

  async function compareAllMaterialsWear() {
    if (!wearCompareChart) return;

    const allMats = ['tielimu', 'yuchuangmu', 'xiangjiaomu', 'bronze', 'ptfe', 'ceramic'];
    const conc = Number(document.getElementById('wearConc')?.value || 5);
    const rpm = Number(document.getElementById('wearRpm')?.value || 30);
    const load = Number(document.getElementById('wearLoad')?.value || 1000);

    try {
      const r = await fetch(API_BASE + '/api/wear/compare_sediment', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          material_ids: allMats,
          rpm, load_n: load,
          sediment_concentration_kgm3: conc,
          particle_size_um: 50,
        }),
      });
      const data = await r.json();

      const labels = data.ranked_results?.map(d => d.material_name) || [];
      const values = data.ranked_results?.map(d => d.wear?.wear_rate_um_hour) || [];

      wearCompareChart.data.labels = labels;
      wearCompareChart.data.datasets = [{
        data: values,
        backgroundColor: [
          'rgba(141, 110, 99, 0.6)',
          'rgba(121, 85, 72, 0.6)',
          'rgba(161, 136, 127, 0.6)',
          'rgba(158, 158, 158, 0.6)',
          'rgba(38, 198, 218, 0.6)',
          'rgba(186, 104, 200, 0.6)',
        ],
        borderColor: [
          '#8d6e63', '#795548', '#a1887f', '#9e9e9e', '#26c6da', '#ba68c8',
        ],
        borderWidth: 2,
      }];
      wearCompareChart.update();

      const recEl = document.getElementById('wearRecommendations');
      if (recEl && data.ranked_results?.length > 0) {
        const best = data.ranked_results[0];
        const worst = data.ranked_results[data.ranked_results.length - 1];
        recEl.innerHTML = `
          <h4>📋 分析结论</h4>
          <ul>
            <li>最佳抗磨材料：<b>${best.material_name}</b>，磨损率仅 ${best.wear?.wear_rate_um_hour?.toFixed(4)} μm/h</li>
            <li>磨损率差距：最佳 vs 最差 相差 ${(worst.wear?.wear_rate_um_hour / best.wear?.wear_rate_um_hour).toFixed(1)} 倍</li>
            <li>泥沙浓度 ${conc} kg/m³ 时，${worst.material_name} 磨损模式为 ${worst.abrasive?.wear_mode?.replace(/_/g, '') || 'normal'}</li>
            <li>建议：泥沙含量高的水域应优先选择 ${best.material_name} 等硬材料</li>
          </ul>
        `;
      }
    } catch (e) {
      console.error('对比所有材料磨损失败', e);
    }
  }

  // ========== 5. 虚拟体验模块 ==========
  let expAnimationId = null;
  let expCtx = null;
  let expFilmChart = null;
  let expParticles = [];
  let expRpm = 10;
  let expEcc = 0.3;
  let expFilmThickness = 80;
  let expPressure = 10;
  let expRegime = 'boundary';

  function initVirtualExperience() {
    const canvas = document.getElementById('experienceCanvas');
    if (canvas) {
      expCtx = canvas.getContext('2d');
      resizeExpCanvas();
      window.addEventListener('resize', resizeExpCanvas);
    }

    const filmChartCtx = document.getElementById('expFilmChart');
    if (filmChartCtx && Chart) {
      expFilmChart = new Chart(filmChartCtx, {
        type: 'line',
        data: {
          labels: Array.from({ length: 36 }, (_, i) => (i * 10) + '°'),
          datasets: [{
            label: '水膜厚度 (μm)',
            data: [],
            borderColor: '#4fc3f7',
            backgroundColor: 'rgba(79, 195, 247, 0.2)',
            fill: true,
            tension: 0.4,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            title: { display: true, text: '周向水膜厚度分布', color: '#fff', font: { size: 14 } },
          },
          scales: {
            x: {
              ticks: { color: '#aaa', maxTicksLimit: 8 },
              grid: { color: 'rgba(255,255,255,0.05)' },
            },
            y: {
              beginAtZero: true,
              title: { display: true, text: 'μm', color: '#aaa' },
              ticks: { color: '#aaa' },
              grid: { color: 'rgba(255,255,255,0.05)' },
            },
          },
        },
      });
    }

    bindExpEvents();
    initExpParticles();
    startExpAnimation();
    setTimeout(runExpSimulation, 200);
  }

  function resizeExpCanvas() {
    const canvas = document.getElementById('experienceCanvas');
    if (!canvas || !canvas.parentElement) return;
    const dpr = window.devicePixelRatio || 1;
    const w = canvas.parentElement.clientWidth;
    const h = canvas.parentElement.clientHeight;
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    canvas.style.width = w + 'px';
    canvas.style.height = h + 'px';
    expCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function initExpParticles() {
    expParticles = [];
    for (let i = 0; i < 200; i++) {
      expParticles.push({
        angle: Math.random() * Math.PI * 2,
        radius: 0.75 + Math.random() * 0.2,
        speed: 0.001 + Math.random() * 0.003,
        size: 1.5 + Math.random() * 2,
      });
    }
  }

  function bindExpEvents() {
    const rpmSlider = document.getElementById('expRpm');
    const rpmVal = document.getElementById('expRpmValue');
    const eccSlider = document.getElementById('expEcc');
    const eccVal = document.getElementById('expEccValue');
    const tempSlider = document.getElementById('expTemp');
    const tempVal = document.getElementById('expTempValue');
    const simBtn = document.getElementById('expSimulateBtn');

    if (rpmSlider && rpmVal) {
      rpmSlider.addEventListener('input', () => {
        rpmVal.textContent = rpmSlider.value;
        expRpm = Number(rpmSlider.value);
      });
    }
    if (eccSlider && eccVal) {
      eccSlider.addEventListener('input', () => {
        eccVal.textContent = Number(eccSlider.value).toFixed(2);
        expEcc = Number(eccSlider.value);
      });
    }
    if (tempSlider && tempVal) {
      tempSlider.addEventListener('input', () => {
        tempVal.textContent = tempSlider.value;
      });
    }
    if (simBtn) {
      simBtn.addEventListener('click', runExpSimulation);
    }

    let debounceTimer;
    [rpmSlider, eccSlider, tempSlider].forEach(el => {
      if (el) {
        el.addEventListener('input', () => {
          clearTimeout(debounceTimer);
          debounceTimer = setTimeout(runExpSimulation, 300);
        });
      }
    });
  }

  async function runExpSimulation() {
    const rpm = Number(document.getElementById('expRpm')?.value || 10);
    const ecc = Number(document.getElementById('expEcc')?.value || 0.3);
    const temp = Number(document.getElementById('expTemp')?.value || 20);

    try {
      const r = await fetch(
        API_BASE + `/api/virtual_experience/film_formation?rpm=${rpm}&eccentricity_ratio=${ecc}&temperature_c=${temp}`
      );
      const data = await r.json();

      expFilmThickness = data.film?.avg_thickness_micron || 50;
      expPressure = data.pressure?.max_pressure_kpa || 10;
      expRegime = data.lubrication_regime?.regime || 'boundary';

      document.getElementById('expFilmThickness').textContent =
        data.film?.min_thickness_micron?.toFixed(2) + ' μm';
      document.getElementById('expMaxPressure').textContent =
        data.pressure?.max_pressure_kpa?.toFixed(1) + ' kPa';
      document.getElementById('expRegime').textContent =
        data.lubrication_regime?.name || '--';
      document.getElementById('expQuality').textContent =
        data.lubrication_regime?.quality_score?.toFixed(0) + ' 分';

      const badge = document.getElementById('expRegimeBadge');
      if (badge) {
        badge.textContent = data.lubrication_regime?.name || '';
        badge.className = 'badge ' + (
          expRegime === 'full_film' ? 'badge-normal' :
          expRegime === 'mixed_film' ? 'badge-warning' : 'badge-critical'
        );
      }

      if (expFilmChart && data.film?.thickness_distribution_micron) {
        const dist = data.film.thickness_distribution_micron;
        const labels = dist.map((_, i) => (i / dist.length * 360).toFixed(0) + '°');
        expFilmChart.data.labels = labels;
        expFilmChart.data.datasets[0].data = dist;
        expFilmChart.update();
      }
    } catch (e) {
      console.error('虚拟体验仿真失败', e);
    }
  }

  function startExpAnimation() {
    const draw = () => {
      if (!expCtx) return;
      const canvas = expCtx.canvas;
      const w = canvas.width / (window.devicePixelRatio || 1);
      const h = canvas.height / (window.devicePixelRatio || 1);
      const cx = w / 2, cy = h / 2;
      const R = Math.min(w, h) * 0.3;
      const innerR = R * 0.82;

      expCtx.clearRect(0, 0, w, h);

      const bgGrad = expCtx.createRadialGradient(cx, cy, R * 0.5, cx, cy, R * 1.5);
      bgGrad.addColorStop(0, 'rgba(30, 60, 100, 0.4)');
      bgGrad.addColorStop(1, 'rgba(5, 15, 30, 0.8)');
      expCtx.fillStyle = bgGrad;
      expCtx.fillRect(0, 0, w, h);

      const filmColor = expRegime === 'full_film' ? 'rgba(79, 195, 247, 0.6)' :
                        expRegime === 'mixed_film' ? 'rgba(255, 183, 77, 0.5)' :
                        'rgba(244, 67, 54, 0.4)';

      expCtx.beginPath();
      expCtx.arc(cx, cy, R, 0, Math.PI * 2);
      expCtx.fillStyle = 'rgba(62, 39, 35, 0.3)';
      expCtx.fill();
      expCtx.strokeStyle = '#5d4037';
      expCtx.lineWidth = 3;
      expCtx.stroke();

      const filmGrad = expCtx.createRadialGradient(
        cx + expEcc * R * 0.1, cy, innerR * 0.95,
        cx + expEcc * R * 0.1, cy, R * 0.98
      );
      filmGrad.addColorStop(0, 'rgba(79, 195, 247, 0.1)');
      filmGrad.addColorStop(0.5, filmColor);
      filmGrad.addColorStop(1, 'rgba(79, 195, 247, 0.05)');

      expCtx.beginPath();
      expCtx.arc(cx, cy, R * 0.98, 0, Math.PI * 2);
      expCtx.arc(cx + expEcc * R * 0.1, cy, innerR, 0, Math.PI * 2, true);
      expCtx.fillStyle = filmGrad;
      expCtx.fill();

      expCtx.beginPath();
      expCtx.arc(cx + expEcc * R * 0.1, cy, innerR, 0, Math.PI * 2);
      expCtx.fillStyle = 'rgba(141, 110, 99, 0.6)';
      expCtx.fill();
      expCtx.strokeStyle = '#8d6e63';
      expCtx.lineWidth = 2;
      expCtx.stroke();

      expParticles.forEach(p => {
        p.angle += p.speed * (expRpm / 10) * (1 + (1 - p.radius) * 0.5);
        const px = cx + Math.cos(p.angle) * R * p.radius * 0.9 + expEcc * R * 0.05 * (1 - p.radius);
        const py = cy + Math.sin(p.angle) * R * p.radius * 0.9;

        const speedFactor = expRpm / 50;
        const alpha = 0.3 + speedFactor * 0.6;

        expCtx.beginPath();
        expCtx.arc(px, py, p.size, 0, Math.PI * 2);
        expCtx.fillStyle = `rgba(79, 195, 247, ${alpha})`;
        expCtx.fill();
      });

      const centerR = R * 0.25;
      expCtx.beginPath();
      expCtx.arc(cx + expEcc * R * 0.1, cy, centerR, 0, Math.PI * 2);
      const centerGrad = expCtx.createRadialGradient(
        cx + expEcc * R * 0.1 - 5, cy - 5, 0,
        cx + expEcc * R * 0.1, cy, centerR
      );
      centerGrad.addColorStop(0, '#a1887f');
      centerGrad.addColorStop(1, '#5d4037');
      expCtx.fillStyle = centerGrad;
      expCtx.fill();

      const infoY = cy - R * 0.6;
      expCtx.fillStyle = 'rgba(0,0,0,0.5)';
      expCtx.fillRect(cx - 80, infoY - 10, 160, 30);
      expCtx.fillStyle = '#fff';
      expCtx.font = 'bold 14px sans-serif';
      expCtx.textAlign = 'center';
      expCtx.fillText(expRpm.toFixed(0) + ' RPM', cx, infoY + 10);

      expAnimationId = requestAnimationFrame(draw);
    };

    draw();
  }

  // ========== 导出 ==========
  global.FeaturesModule = {
    TabManager,
    initMaterialComparison,
    initCrossEraComparison,
    initWearAnalysis,
    initVirtualExperience,
  };

  document.addEventListener('DOMContentLoaded', function () {
    window.tabManager = new TabManager();
  });
})(window);
