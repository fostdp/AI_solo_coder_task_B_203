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
    for (let i = 0; i < 300; i++) {
      expParticles.push({
        angle: Math.random() * Math.PI * 2,
        radius: 0.75 + Math.random() * 0.2,
        speed: 0.001 + Math.random() * 0.003,
        size: 1.5 + Math.random() * 2.5,
        trail: [],
        maxTrail: 5,
      });
    }
  }

  function getFilmThicknessColor(normalizedThickness, alpha = 1.0) {
    const t = Math.max(0, Math.min(1, normalizedThickness));
    let r, g, b;
    if (t < 0.25) {
      const k = t / 0.25;
      r = Math.round(26 + (66 - 26) * k);
      g = Math.round(35 + (129 - 35) * k);
      b = Math.round(245 + (245 - 245) * k);
    } else if (t < 0.5) {
      const k = (t - 0.25) / 0.25;
      r = Math.round(66 + (79 - 66) * k);
      g = Math.round(129 + (195 - 129) * k);
      b = Math.round(245 + (247 - 245) * k);
    } else if (t < 0.75) {
      const k = (t - 0.5) / 0.25;
      r = Math.round(79 + (38 - 79) * k);
      g = Math.round(195 + (198 - 195) * k);
      b = Math.round(247 + (218 - 247) * k);
    } else {
      const k = (t - 0.75) / 0.25;
      r = Math.round(38 + (102 - 38) * k);
      g = Math.round(198 + (187 - 198) * k);
      b = Math.round(218 + (106 - 218) * k);
    }
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
  }

  function getWearModeColor(mode, alpha = 1.0) {
    const colors = {
      'full_film': { r: 76, g: 175, b: 80 },
      'mixed_film': { r: 255, g: 152, b: 0 },
      'boundary_mixed': { r: 255, g: 87, b: 34 },
      'boundary': { r: 211, g: 47, b: 47 },
    };
    const c = colors[mode] || { r: 158, g: 158, b: 158 };
    return `rgba(${c.r}, ${c.g}, ${c.b}, ${alpha})`;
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
      const eccentricity = expEcc || 0.3;
      const shaftOffsetX = eccentricity * R * 0.15;

      expCtx.clearRect(0, 0, w, h);

      const bgGrad = expCtx.createRadialGradient(cx, cy, R * 0.5, cx, cy, R * 1.5);
      bgGrad.addColorStop(0, 'rgba(15, 30, 50, 0.6)');
      bgGrad.addColorStop(1, 'rgba(5, 10, 20, 0.9)');
      expCtx.fillStyle = bgGrad;
      expCtx.fillRect(0, 0, w, h);

      drawBearingOuter(cx, cy, R);

      drawWaterFilm(cx, cy, innerR, R, eccentricity);

      drawShaft(cx + shaftOffsetX, cy, innerR);

      drawParticles(cx, cy, R, innerR, eccentricity);

      drawVelocityVectors(cx, cy, R, innerR, eccentricity);

      drawColorScale(cx, cy, R);

      drawLegend(cx, cy, R, w);

      expAnimationId = requestAnimationFrame(draw);
    };

    function drawBearingOuter(cx, cy, R) {
      const bearingGrad = expCtx.createRadialGradient(cx, cy, R * 0.9, cx, cy, R * 1.1);
      bearingGrad.addColorStop(0, 'rgba(93, 64, 55, 0.8)');
      bearingGrad.addColorStop(0.5, 'rgba(62, 39, 35, 0.9)');
      bearingGrad.addColorStop(1, 'rgba(48, 30, 27, 0.95)');

      expCtx.beginPath();
      expCtx.arc(cx, cy, R * 1.05, 0, Math.PI * 2);
      expCtx.fillStyle = bearingGrad;
      expCtx.fill();

      expCtx.strokeStyle = '#5d4037';
      expCtx.lineWidth = 3;
      expCtx.stroke();

      expCtx.beginPath();
      expCtx.arc(cx, cy, R, 0, Math.PI * 2);
      expCtx.strokeStyle = '#8d6e63';
      expCtx.lineWidth = 1;
      expCtx.stroke();
    }

    function drawWaterFilm(cx, cy, innerR, R, eccentricity) {
      const segments = 72;
      const shaftOffsetX = eccentricity * R * 0.15;

      expCtx.beginPath();
      for (let i = 0; i <= segments; i++) {
        const angle = (i / segments) * Math.PI * 2;
        const xOuter = cx + Math.cos(angle) * R;
        const yOuter = cy + Math.sin(angle) * R;
        if (i === 0) {
          expCtx.moveTo(xOuter, yOuter);
        } else {
          expCtx.lineTo(xOuter, yOuter);
        }
      }
      for (let i = segments; i >= 0; i--) {
        const angle = (i / segments) * Math.PI * 2;
        const gapFactor = 1 - eccentricity * Math.cos(angle - Math.PI);
        const radius = innerR * (0.92 + gapFactor * 0.08);
        const xInner = cx + shaftOffsetX + Math.cos(angle) * radius;
        const yInner = cy + Math.sin(angle) * radius;
        expCtx.lineTo(xInner, yInner);
      }
      expCtx.closePath();

      const filmGrad = expCtx.createRadialGradient(
        cx + shaftOffsetX, cy, innerR * 0.85,
        cx + shaftOffsetX, cy, R
      );
      filmGrad.addColorStop(0, getFilmThicknessColor(0.1, 0.3));
      filmGrad.addColorStop(0.25, getFilmThicknessColor(0.25, 0.5));
      filmGrad.addColorStop(0.5, getFilmThicknessColor(0.5, 0.65));
      filmGrad.addColorStop(0.75, getFilmThicknessColor(0.75, 0.5));
      filmGrad.addColorStop(1, getFilmThicknessColor(1.0, 0.3));
      expCtx.fillStyle = filmGrad;
      expCtx.fill();

      const minGapAngle = Math.PI;
      const maxGapAngle = 0;
      const minGap = innerR * (0.92 + (1 - eccentricity) * 0.08);
      const maxGap = innerR * (0.92 + (1 + eccentricity) * 0.08);

      drawGapIndicator(cx, cy, R, minGapAngle, minGap, getFilmThicknessColor(0.05, 0.9), '最薄');
      drawGapIndicator(cx, cy, R, maxGapAngle, maxGap, getFilmThicknessColor(1.0, 0.9), '最厚');
    }

    function drawGapIndicator(cx, cy, R, angle, gap, color, label) {
      const xStart = cx + Math.cos(angle) * (R + 5);
      const yStart = cy + Math.sin(angle) * (R + 5);
      const xEnd = cx + Math.cos(angle) * (R + 25);
      const yEnd = cy + Math.sin(angle) * (R + 25);

      expCtx.beginPath();
      expCtx.moveTo(xStart, yStart);
      expCtx.lineTo(xEnd, yEnd);
      expCtx.strokeStyle = color;
      expCtx.lineWidth = 2;
      expCtx.stroke();

      expCtx.beginPath();
      expCtx.arc(xEnd, yEnd, 4, 0, Math.PI * 2);
      expCtx.fillStyle = color;
      expCtx.fill();

      expCtx.font = '11px sans-serif';
      expCtx.fillStyle = color;
      expCtx.textAlign = angle > Math.PI / 2 && angle < Math.PI * 1.5 ? 'right' : 'left';
      const labelX = xEnd + (angle > Math.PI / 2 && angle < Math.PI * 1.5 ? -8 : 8);
      expCtx.fillText(label, labelX, yEnd + 4);
    }

    function drawShaft(cx, cy, innerR) {
      const shaftGrad = expCtx.createRadialGradient(
        cx - innerR * 0.3, cy - innerR * 0.3, 0,
        cx, cy, innerR
      );
      shaftGrad.addColorStop(0, '#bcaaa4');
      shaftGrad.addColorStop(0.5, '#8d6e63');
      shaftGrad.addColorStop(1, '#5d4037');

      expCtx.beginPath();
      expCtx.arc(cx, cy, innerR, 0, Math.PI * 2);
      expCtx.fillStyle = shaftGrad;
      expCtx.fill();
      expCtx.strokeStyle = '#4e342e';
      expCtx.lineWidth = 2;
      expCtx.stroke();

      const centerR = innerR * 0.3;
      expCtx.beginPath();
      expCtx.arc(cx, cy, centerR, 0, Math.PI * 2);
      const centerGrad = expCtx.createRadialGradient(
        cx - 5, cy - 5, 0,
        cx, cy, centerR
      );
      centerGrad.addColorStop(0, '#a1887f');
      centerGrad.addColorStop(1, '#6d4c41');
      expCtx.fillStyle = centerGrad;
      expCtx.fill();
      expCtx.strokeStyle = '#5d4037';
      expCtx.lineWidth = 1;
      expCtx.stroke();

      expCtx.beginPath();
      expCtx.moveTo(cx - centerR * 0.8, cy);
      expCtx.lineTo(cx + centerR * 0.8, cy);
      expCtx.moveTo(cx, cy - centerR * 0.8);
      expCtx.lineTo(cx, cy + centerR * 0.8);
      expCtx.strokeStyle = '#4e342e';
      expCtx.lineWidth = 2;
      expCtx.stroke();
    }

    function drawParticles(cx, cy, R, innerR, eccentricity) {
      const shaftOffsetX = eccentricity * R * 0.15;

      expParticles.forEach(p => {
        const velocityFactor = (expRpm || 10) / 30;
        p.angle += p.speed * (expRpm / 10) * (1 + (1 - p.radius) * 0.5);

        const gapFactor = 1 - eccentricity * Math.cos(p.angle - Math.PI);
        const adjustedRadius = innerR * 0.9 + (R - innerR * 0.9) * (0.5 + gapFactor * 0.5);
        const px = cx + shaftOffsetX * (1 - p.radius * 0.3) + Math.cos(p.angle) * adjustedRadius * p.radius;
        const py = cy + Math.sin(p.angle) * adjustedRadius * p.radius;

        p.trail.unshift({ x: px, y: py, alpha: 0.8 });
        if (p.trail.length > p.maxTrail) {
          p.trail.pop();
        }

        p.trail.forEach((pos, i) => {
          const trailAlpha = pos.alpha * (1 - i / p.maxTrail) * (0.3 + velocityFactor * 0.5);
          const thicknessColor = getFilmThicknessColor(p.radius, trailAlpha);
          expCtx.beginPath();
          expCtx.arc(pos.x, pos.y, p.size * (1 - i / p.maxTrail) * 0.8, 0, Math.PI * 2);
          expCtx.fillStyle = thicknessColor;
          expCtx.fill();
        });

        const headAlpha = 0.6 + velocityFactor * 0.3;
        expCtx.beginPath();
        expCtx.arc(px, py, p.size, 0, Math.PI * 2);
        expCtx.fillStyle = getFilmThicknessColor(p.radius, headAlpha);
        expCtx.fill();
        expCtx.strokeStyle = getFilmThicknessColor(p.radius, 0.9);
        expCtx.lineWidth = 0.5;
        expCtx.stroke();
      });
    }

    function drawVelocityVectors(cx, cy, R, innerR, eccentricity) {
      if ((expRpm || 10) < 5) return;

      const numVectors = 16;
      const velocityFactor = (expRpm || 10) / 50;
      const midR = (innerR + R) / 2;

      for (let i = 0; i < numVectors; i++) {
        const angle = (i / numVectors) * Math.PI * 2;
        const gapFactor = 1 - eccentricity * Math.cos(angle - Math.PI);
        const speedScale = gapFactor * (0.5 + velocityFactor * 0.8);

        const xStart = cx + Math.cos(angle) * midR;
        const yStart = cy + Math.sin(angle) * midR;

        const tangentAngle = angle + Math.PI / 2;
        const vectorLength = 8 + speedScale * 25;
        const xEnd = xStart + Math.cos(tangentAngle) * vectorLength;
        const yEnd = yStart + Math.sin(tangentAngle) * vectorLength;

        const alpha = 0.2 + speedScale * 0.4;
        expCtx.beginPath();
        expCtx.moveTo(xStart, yStart);
        expCtx.lineTo(xEnd, yEnd);
        expCtx.strokeStyle = getWearModeColor(expRegime, alpha);
        expCtx.lineWidth = 1.5;
        expCtx.stroke();

        const headLength = 4;
        const headAngle = Math.PI / 6;
        expCtx.beginPath();
        expCtx.moveTo(xEnd, yEnd);
        expCtx.lineTo(
          xEnd - headLength * Math.cos(tangentAngle - headAngle),
          yEnd - headLength * Math.sin(tangentAngle - headAngle)
        );
        expCtx.moveTo(xEnd, yEnd);
        expCtx.lineTo(
          xEnd - headLength * Math.cos(tangentAngle + headAngle),
          yEnd - headLength * Math.sin(tangentAngle + headAngle)
        );
        expCtx.strokeStyle = getWearModeColor(expRegime, alpha * 1.2);
        expCtx.lineWidth = 2;
        expCtx.stroke();
      }
    }

    function drawColorScale(cx, cy, R) {
      const scaleX = cx + R * 1.3;
      const scaleY = cy - R * 0.6;
      const scaleWidth = 15;
      const scaleHeight = R * 1.2;

      for (let i = 0; i < scaleHeight; i++) {
        const t = i / scaleHeight;
        expCtx.fillStyle = getFilmThicknessColor(t, 0.8);
        expCtx.fillRect(scaleX, scaleY + scaleHeight - i, scaleWidth, 1);
      }

      expCtx.strokeStyle = 'rgba(255,255,255,0.5)';
      expCtx.lineWidth = 1;
      expCtx.strokeRect(scaleX, scaleY, scaleWidth, scaleHeight);

      expCtx.font = '10px sans-serif';
      expCtx.fillStyle = 'rgba(255,255,255,0.8)';
      expCtx.textAlign = 'left';
      expCtx.fillText('水膜厚度', scaleX, scaleY - 8);
      expCtx.fillText('厚', scaleX + scaleWidth + 5, scaleY + 5);
      expCtx.fillText('薄', scaleX + scaleWidth + 5, scaleY + scaleHeight);
    }

    function drawLegend(cx, cy, R, w) {
      const legendX = cx - R * 1.2;
      const legendY = cy + R * 0.7;

      const items = [
        { label: '完全流体动压', mode: 'full_film' },
        { label: '混合润滑', mode: 'mixed_film' },
        { label: '边界混合', mode: 'boundary_mixed' },
        { label: '边界润滑', mode: 'boundary' },
      ];

      expCtx.font = '11px sans-serif';
      expCtx.textAlign = 'left';

      items.forEach((item, i) => {
        const y = legendY + i * 18;
        const isActive = expRegime === item.mode;

        expCtx.beginPath();
        expCtx.arc(legendX + 6, y, 5, 0, Math.PI * 2);
        expCtx.fillStyle = getWearModeColor(item.mode, isActive ? 1.0 : 0.5);
        expCtx.fill();
        if (isActive) {
          expCtx.strokeStyle = '#fff';
          expCtx.lineWidth = 2;
          expCtx.stroke();
        }

        expCtx.fillStyle = isActive ? 'rgba(255,255,255,1.0)' : 'rgba(255,255,255,0.6)';
        expCtx.fillText(item.label, legendX + 18, y + 4);
      });

      expCtx.font = 'bold 12px sans-serif';
      expCtx.fillStyle = 'rgba(255,255,255,0.9)';
      expCtx.fillText('润滑状态', legendX, legendY - 8);

      const rpmText = `转速: ${expRpm || 0} RPM`;
      const thicknessText = `水膜: ${(expFilmThickness || 0).toFixed(1)} μm`;
      const qualityText = `质量: ${document.getElementById('expQuality')?.textContent || '--'}`;

      expCtx.font = '11px sans-serif';
      expCtx.fillStyle = 'rgba(255,255,255,0.9)';
      expCtx.textAlign = 'right';
      expCtx.fillText(rpmText, w - 20, legendY);
      expCtx.fillText(thicknessText, w - 20, legendY + 18);
      expCtx.fillText(qualityText, w - 20, legendY + 36);
    }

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
