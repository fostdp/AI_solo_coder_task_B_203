"""
v3.0 新增功能完整测试用例
覆盖：正常场景、边界场景、异常场景
测试模块：
1. 材料对比 - 摩擦系数验证
2. 跨时代对比 - 寿命验证
3. 泥沙分析 - 磨损速率验证
4. 虚拟体验 - 交互测试
"""
import sys
import os
import math

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from config import get_bearing_config, get_nested
from simulation.material_comparison import MaterialPerformanceAnalyzer
from simulation.sediment_wear import SedimentWearAnalyzer


class TestResult:
    def __init__(self, name, category, passed, actual=None, expected=None, message=""):
        self.name = name
        self.category = category
        self.passed = passed
        self.actual = actual
        self.expected = expected
        self.message = message

    def __str__(self):
        status = "[PASS] PASS" if self.passed else "[FAIL] FAIL"
        msg = f"  {status} | {self.category:<8} | {self.name}"
        if self.message:
            msg += f" - {self.message}"
        if not self.passed and self.expected is not None:
            msg += f" (期望: {self.expected}, 实际: {self.actual})"
        return msg


class FeatureTestSuite:
    def __init__(self):
        materials_cfg = get_nested(get_bearing_config(), 'materials', {})
        wear_cfg = get_nested(get_bearing_config(), 'wear_analysis', {})
        self.material_analyzer = MaterialPerformanceAnalyzer(materials_cfg)
        self.wear_analyzer = SedimentWearAnalyzer(wear_cfg, materials_cfg)
        self.results = []
        self.passed_count = 0
        self.failed_count = 0

    def add_result(self, result):
        self.results.append(result)
        if result.passed:
            self.passed_count += 1
        else:
            self.failed_count += 1

    def assert_almost_equal(self, name, category, actual, expected, tolerance=1e-6, message=""):
        passed = abs(actual - expected) <= tolerance
        self.add_result(TestResult(name, category, passed, actual, expected, message))
        return passed

    def assert_true(self, name, category, condition, message=""):
        self.add_result(TestResult(name, category, condition, None, None, message))
        return condition

    def assert_in_range(self, name, category, value, min_val, max_val, message=""):
        passed = min_val <= value <= max_val
        self.add_result(TestResult(
            name, category, passed, value, f"[{min_val}, {max_val}]", message
        ))
        return passed

    def assert_raises(self, name, category, func, *args, **kwargs):
        try:
            result = func(*args, **kwargs)
            if hasattr(result, '__await__'):
                import asyncio
                asyncio.get_event_loop().run_until_complete(result)
            self.add_result(TestResult(name, category, False, None, "应抛出异常", "未抛出异常"))
            return False
        except Exception as e:
            self.add_result(TestResult(name, category, True, None, None, f"正确抛出: {type(e).__name__}"))
            return True

    # ============================================================
    # 测试1：材料对比 - 摩擦系数验证
    # ============================================================
    def test_material_friction_coefficient(self):
        print("\n" + "=" * 70)
        print("  测试1：材料对比 - 摩擦系数验证")
        print("=" * 70)

        test_materials = ['tielimu', 'yuchuangmu', 'xiangjiaomu', 'bronze', 'ptfe', 'ceramic']

        # ---------- 正常场景 ----------
        print("\n  [NORMAL] 正常场景")

        # TC1.1: 标准工况下摩擦系数
        for mat_id in test_materials:
            result = self.material_analyzer.calculate_performance_score(mat_id, 30, 1000, 20)
            f_wet = result['friction']['friction_coefficient_wet']
            f_dry = result['friction']['friction_coefficient_dry']
            self.assert_in_range(
                f"TC1.1-{mat_id}: 湿摩擦系数在合理范围",
                "正常", f_wet, 0.01, 0.2,
                f"{result['material_name']}: {f_wet:.4f}"
            )
            self.assert_true(
                f"TC1.2-{mat_id}: 湿摩擦小于干摩擦",
                "正常", f_wet < f_dry,
                f"{result['material_name']}: 湿={f_wet:.4f}, 干={f_dry:.4f}"
            )

        # TC1.3: 摩擦降低比率 > 0
        for mat_id in test_materials:
            result = self.material_analyzer.calculate_performance_score(mat_id, 30, 1000, 20)
            reduction = result['friction']['friction_reduction_ratio']
            self.assert_in_range(
                f"TC1.3-{mat_id}: 摩擦降低比率合理",
                "正常", reduction, 0.0, 0.95,
                f"{result['material_name']}: {(reduction*100):.1f}%"
            )

        # TC1.4: 多材料对比排名合理性
        compare_result = self.material_analyzer.compare_materials(
            ['tielimu', 'yuchuangmu', 'xiangjiaomu'], 30, 1000, 20
        )
        self.assert_true(
            "TC1.4: 多材料对比返回3个结果",
            "正常", compare_result['materials_analyzed'] == 3
        )
        self.assert_true(
            "TC1.5: 排名按综合分降序",
            "正常",
            compare_result['ranked_results'][0]['scores']['overall_score'] >=
            compare_result['ranked_results'][-1]['scores']['overall_score']
        )

        # ---------- 边界场景 ----------
        print("\n  [BOUNDARY] 边界场景")

        # TC1.6: 极低转速 (1 RPM)
        for mat_id in ['tielimu', 'ptfe']:
            result = self.material_analyzer.calculate_performance_score(mat_id, 1, 1000, 20)
            self.assert_in_range(
                f"TC1.6-{mat_id}: 极低转速摩擦系数",
                "边界", result['friction']['friction_coefficient_wet'], 0.01, 0.2
            )

        # TC1.7: 极高转速 (200 RPM)
        for mat_id in ['tielimu', 'ptfe']:
            result = self.material_analyzer.calculate_performance_score(mat_id, 200, 1000, 20)
            self.assert_in_range(
                f"TC1.7-{mat_id}: 极高转速摩擦系数",
                "边界", result['friction']['friction_coefficient_wet'], 0.01, 0.2
            )

        # TC1.8: 极低载荷 (10 N)
        result = self.material_analyzer.calculate_performance_score('tielimu', 30, 10, 20)
        self.assert_in_range(
            "TC1.8: 极低载荷摩擦系数",
            "边界", result['friction']['friction_coefficient_wet'], 0.01, 0.2
        )

        # TC1.9: 极高载荷 (10000 N)
        result = self.material_analyzer.calculate_performance_score('tielimu', 30, 10000, 20)
        self.assert_in_range(
            "TC1.9: 极高载荷摩擦系数",
            "边界", result['friction']['friction_coefficient_wet'], 0.01, 0.2
        )

        # TC1.10: 极低温 (0°C)
        result = self.material_analyzer.calculate_performance_score('tielimu', 30, 1000, 0)
        self.assert_in_range(
            "TC1.10: 极低温摩擦系数",
            "边界", result['friction']['friction_coefficient_wet'], 0.01, 0.2
        )

        # TC1.11: 极高温 (100°C)
        result = self.material_analyzer.calculate_performance_score('ceramic', 30, 1000, 100)
        self.assert_in_range(
            "TC1.11: 极高温摩擦系数",
            "边界", result['friction']['friction_coefficient_wet'], 0.01, 0.2
        )

        # TC1.12: 转速扫描边界 (5-100 RPM全范围)
        sweep = self.material_analyzer.rpm_sweep_analysis(['tielimu'], 5, 100, 20, 1000, 20)
        self.assert_true(
            "TC1.12: 转速扫描返回20个点",
            "边界", len(sweep['rpm_values']) == 20
        )
        friction_values = [p['friction_coefficient'] for p in sweep['material_curves']['tielimu']]
        self.assert_true(
            "TC1.13: 转速扫描摩擦系数全在合理范围",
            "边界", all(0.01 <= f <= 0.2 for f in friction_values)
        )

        # ---------- 异常场景 ----------
        print("\n  [ERROR] 异常场景")

        # TC1.14: 无效材料ID
        self.assert_raises(
            "TC1.14: 无效材料ID抛出异常",
            "异常",
            self.material_analyzer.calculate_performance_score,
            'invalid_material', 30, 1000, 20
        )

        # TC1.15: 空材料ID
        self.assert_raises(
            "TC1.15: 空材料ID抛出异常",
            "异常",
            self.material_analyzer.calculate_performance_score,
            '', 30, 1000, 20
        )

        # TC1.16: 负转速
        self.assert_raises(
            "TC1.16: 负转速 - calculate_performance_score",
            "异常",
            self.material_analyzer.calculate_performance_score,
            'tielimu', -10, 1000, 20
        )

        # TC1.17: 零载荷
        self.assert_raises(
            "TC1.17: 零载荷 - calculate_performance_score",
            "异常",
            self.material_analyzer.calculate_performance_score,
            'tielimu', 30, 0, 20
        )

        # TC1.18: 负载荷
        self.assert_raises(
            "TC1.18: 负载荷 - calculate_performance_score",
            "异常",
            self.material_analyzer.calculate_performance_score,
            'tielimu', 30, -1000, 20
        )

        # TC1.19: 多材料对比传入空列表
        self.assert_true(
            "TC1.19: 空材料对比列表",
            "异常",
            self.material_analyzer.compare_materials([], 30, 1000, 20)['materials_analyzed'] == 0
        )

        # TC1.20: 多材料对比包含无效材料
        result = self.material_analyzer.compare_materials(
            ['tielimu', 'invalid_mat', 'yuchuangmu'], 30, 1000, 20
        )
        self.assert_true(
            "TC1.20: 混合有效/无效材料只分析有效材料",
            "异常", result['materials_analyzed'] == 2
        )

    # ============================================================
    # 测试2：跨时代对比 - 寿命验证
    # ============================================================
    def test_cross_era_life_comparison(self):
        print("\n" + "=" * 70)
        print("  测试2：跨时代对比 - 寿命验证")
        print("=" * 70)

        # ---------- 正常场景 ----------
        print("\n  [NORMAL] 正常场景")

        # TC2.1: 标准工况跨时代对比
        cross_result = self.material_analyzer.cross_era_comparison(30, 1000, 20)
        self.assert_true(
            "TC2.1: 跨时代对比包含古代和现代数据",
            "正常",
            'ancient' in cross_result and 'modern' in cross_result
        )
        self.assert_true(
            "TC2.2: 古代材料分析数为3",
            "正常", cross_result['ancient']['materials']['materials_analyzed'] == 3
        )
        self.assert_true(
            "TC2.3: 现代材料分析数为3",
            "正常", cross_result['modern']['materials']['materials_analyzed'] == 3
        )

        # TC2.4: 现代材料平均寿命优于古代（基于磨损速率推断）
        ancient_best = cross_result['ancient']['materials']['ranked_results'][0]
        modern_best = cross_result['modern']['materials']['ranked_results'][0]
        ancient_wear = ancient_best['wear']['wear_rate_um_hour']
        modern_wear = modern_best['wear']['wear_rate_um_hour']
        self.assert_true(
            "TC2.4: 现代最佳材料磨损率低于古代最佳",
            "正常", modern_wear < ancient_wear,
            f"古代: {ancient_wear:.2f}, 现代: {modern_wear:.2f}"
        )

        # TC2.5: 技术演进指标合理性
        evo = cross_result['technology_evolution']
        self.assert_in_range(
            "TC2.5: 承载能力提升百分比",
            "正常", evo['load_capacity_increase'], 0, 500
        )
        self.assert_in_range(
            "TC2.6: 耐磨性能提升百分比",
            "正常", evo['wear_improvement'], 0, 99
        )
        self.assert_in_range(
            "TC2.7: 摩擦系数降低百分比",
            "正常", evo['friction_reduction'], 0, 99
        )
        self.assert_in_range(
            "TC2.8: 温度耐受提升百分比",
            "正常", evo['temp_tolerance_increase'], 0, 500
        )

        # TC2.9: 寿命估算对比（标准工况）
        ancient_life = self.wear_analyzer.estimate_service_life(
            'tielimu', 100, 200, 30, 1000, 0, 50, 8
        )
        modern_life = self.wear_analyzer.estimate_service_life(
            'ceramic', 100, 200, 30, 1000, 0, 50, 8
        )
        self.assert_true(
            "TC2.9: 现代陶瓷寿命高于古代木材（无泥沙）",
            "正常",
            modern_life['estimated_service_life']['years'] > ancient_life['estimated_service_life']['years'],
            f"古代: {ancient_life['estimated_service_life']['years']:.1f}年, 现代: {modern_life['estimated_service_life']['years']:.1f}年"
        )

        # ---------- 边界场景 ----------
        print("\n  [BOUNDARY] 边界场景")

        # TC2.10: 极高载荷下跨时代对比
        cross_high_load = self.material_analyzer.cross_era_comparison(30, 5000, 20)
        self.assert_true(
            "TC2.10: 高载荷下跨时代对比正常",
            "边界",
            cross_high_load['ancient']['materials']['materials_analyzed'] == 3
        )

        # TC2.11: 极低载荷下跨时代对比
        cross_low_load = self.material_analyzer.cross_era_comparison(30, 200, 20)
        self.assert_true(
            "TC2.11: 低载荷下跨时代对比正常",
            "边界",
            cross_low_load['modern']['materials']['materials_analyzed'] == 3
        )

        # TC2.12: 极端温度下寿命
        life_high_temp = self.wear_analyzer.estimate_service_life(
            'ceramic', 100, 200, 100, 5000, 0, 50, 24
        )
        self.assert_true(
            "TC2.12: 高温高载荷下仍有寿命估算",
            "边界",
            life_high_temp['estimated_service_life']['years'] > 0
        )

        # TC2.13: 最大允许间隙刚好等于初始间隙
        life_zero_wear = self.wear_analyzer.estimate_service_life(
            'tielimu', 100, 100, 30, 1000, 0, 50, 8
        )
        self.assert_true(
            "TC2.13: 无可磨损量时寿命为0",
            "边界",
            life_zero_wear['estimated_service_life']['years'] == 0
        )

        # TC2.14: 最大间隙小于初始间隙
        life_negative = self.wear_analyzer.estimate_service_life(
            'tielimu', 200, 100, 30, 1000, 0, 50, 8
        )
        self.assert_true(
            "TC2.14: 负可磨损量时寿命为0",
            "边界",
            life_negative['estimated_service_life']['years'] <= 0
        )

        # TC2.15: 24小时连续运行
        life_continuous = self.wear_analyzer.estimate_service_life(
            'ptfe', 100, 200, 30, 1000, 0, 50, 24
        )
        life_8h = self.wear_analyzer.estimate_service_life(
            'ptfe', 100, 200, 30, 1000, 0, 50, 8
        )
        self.assert_true(
            "TC2.15: 24小时运行寿命是8小时的1/3",
            "边界",
            abs(life_continuous['estimated_service_life']['years'] * 3 - life_8h['estimated_service_life']['years']) < 0.1
        )

        # ---------- 异常场景 ----------
        print("\n  [ERROR] 异常场景")

        # TC2.16: 无效材料寿命估算
        self.assert_raises(
            "TC2.16: 无效材料寿命估算抛出异常",
            "异常",
            self.wear_analyzer.estimate_service_life,
            'invalid', 100, 200, 30, 1000, 0, 50, 8
        )

        # TC2.17: 负初始间隙
        self.assert_raises(
            "TC2.17: 负初始间隙抛出异常",
            "异常",
            self.wear_analyzer.estimate_service_life,
            'tielimu', -100, 200, 30, 1000, 0, 50, 8
        )

        # TC2.18: 零日运行时间
        life_zero_hours = self.wear_analyzer.estimate_service_life(
            'tielimu', 100, 200, 30, 1000, 0, 50, 0
        )
        self.assert_true(
            "TC2.18: 零运行时间寿命为无穷大",
            "异常",
            math.isinf(life_zero_hours['estimated_service_life']['years'])
        )

        # TC2.19: 多材料寿命对比包含无效材料
        life_compare = self.wear_analyzer.multi_material_life_comparison(
            ['tielimu', 'invalid', 'ceramic'], 5, 30, 1000, 100, 200
        )
        self.assert_true(
            "TC2.19: 寿命对比自动过滤无效材料",
            "异常",
            len(life_compare.get('results', [])) == 2
        )

        # ============================================================
        # 测试3：泥沙分析 - 磨损速率验证
        # ============================================================
    def test_sediment_wear_rate(self):
        print("\n" + "=" * 70)
        print("  测试3：泥沙分析 - 磨损速率验证")
        print("=" * 70)

        # ---------- 正常场景 ----------
        print("\n  [NORMAL] 正常场景")

        # TC3.1: 标准工况磨损速率
        wear_result = self.wear_analyzer.calculate_wear_rate(
            'tielimu', 30, 1000, 5.0, 50.0
        )
        self.assert_in_range(
            "TC3.1: 磨损速率为正数",
            "正常", wear_result['wear']['wear_rate_um_hour'], 0, 1e8
        )
        self.assert_in_range(
            "TC3.2: 磨粒系数在合理范围",
            "正常", wear_result['abrasive']['abrasive_factor'], 1, 100
        )

        # TC3.3: 泥沙浓度越高磨损越大
        for mat_id in ['tielimu', 'ceramic']:
            wear_low = self.wear_analyzer.calculate_wear_rate(mat_id, 30, 1000, 1.0, 50.0)
            wear_high = self.wear_analyzer.calculate_wear_rate(mat_id, 30, 1000, 20.0, 50.0)
            self.assert_true(
                f"TC3.3-{mat_id}: 高浓度磨损 > 低浓度磨损",
                "正常",
                wear_high['wear']['wear_rate_um_hour'] > wear_low['wear']['wear_rate_um_hour'],
                f"低: {wear_low['wear']['wear_rate_um_hour']:.2f}, 高: {wear_high['wear']['wear_rate_um_hour']:.2f}"
            )

        # TC3.4: 磨损模式识别
        modes = set()
        for conc in [0, 0.1, 5, 20, 100]:
            w = self.wear_analyzer.calculate_wear_rate('tielimu', 30, 1000, conc, 50.0)
            modes.add(w['abrasive']['wear_mode'])
        self.assert_true(
            "TC3.4: 不同浓度产生不同磨损模式",
            "正常", len(modes) >= 2,
            f"模式数: {len(modes)}, 模式: {modes}"
        )

        # TC3.5: 高硬度材料磨损更低
        wear_wood = self.wear_analyzer.calculate_wear_rate('tielimu', 30, 1000, 5.0, 50.0)
        wear_ceramic = self.wear_analyzer.calculate_wear_rate('ceramic', 30, 1000, 5.0, 50.0)
        self.assert_true(
            "TC3.5: 陶瓷磨损率低于木材",
            "正常",
            wear_ceramic['wear']['wear_rate_um_hour'] < wear_wood['wear']['wear_rate_um_hour'],
            f"木材: {wear_wood['wear']['wear_rate_um_hour']:.2f}, 陶瓷: {wear_ceramic['wear']['wear_rate_um_hour']:.2f}"
        )

        # TC3.6: 转速越高磨损越大
        wear_slow = self.wear_analyzer.calculate_wear_rate('tielimu', 10, 1000, 5.0, 50.0)
        wear_fast = self.wear_analyzer.calculate_wear_rate('tielimu', 100, 1000, 5.0, 50.0)
        self.assert_true(
            "TC3.6: 高转速磨损 > 低转速磨损",
            "正常",
            wear_fast['wear']['wear_rate_um_hour'] > wear_slow['wear']['wear_rate_um_hour']
        )

        # ---------- 边界场景 ----------
        print("\n  [BOUNDARY] 边界场景")

        # TC3.7: 零泥沙（纯水润滑）
        wear_clean = self.wear_analyzer.calculate_wear_rate('tielimu', 30, 1000, 0.0, 50.0)
        self.assert_true(
            "TC3.7: 零泥沙磨损模式为normal",
            "边界", wear_clean['abrasive']['wear_mode'] == 'normal'
        )
        self.assert_almost_equal(
            "TC3.8: 零泥沙磨粒系数为1",
            "边界", wear_clean['abrasive']['abrasive_factor'], 1.0, 0.001
        )

        # TC3.9: 极高泥沙浓度 (100 kg/m³)
        wear_high_conc = self.wear_analyzer.calculate_wear_rate('tielimu', 30, 1000, 100.0, 50.0)
        self.assert_in_range(
            "TC3.9: 极高浓度磨损速率为正",
            "边界", wear_high_conc['wear']['wear_rate_um_hour'], 0, 1e10
        )

        # TC3.10: 极细颗粒 (1 μm)
        wear_fine = self.wear_analyzer.calculate_wear_rate('tielimu', 30, 1000, 5.0, 1.0)
        self.assert_in_range(
            "TC3.10: 极细颗粒磨损速率合理",
            "边界", wear_fine['wear']['wear_rate_um_hour'], 0, 1e10
        )

        # TC3.11: 极粗颗粒 (1000 μm)
        wear_coarse = self.wear_analyzer.calculate_wear_rate('tielimu', 30, 1000, 5.0, 1000.0)
        self.assert_in_range(
            "TC3.11: 极粗颗粒磨损速率合理",
            "边界", wear_coarse['wear']['wear_rate_um_hour'], 0, 1e10
        )

        # TC3.12: 浓度扫描边界 (0-50 kg/m³)
        sweep = self.wear_analyzer.sediment_sweep_analysis(
            'tielimu', 30, 1000, 0, 50, 20, 50.0
        )
        self.assert_true(
            "TC3.12: 浓度扫描返回20个点",
            "边界", len(sweep['concentration_values']) == 20
        )
        wear_rates = [w['wear_rate_um_hour'] for w in sweep['wear_curve']]
        self.assert_true(
            "TC3.13: 磨损率随浓度单调递增",
            "边界",
            all(wear_rates[i] <= wear_rates[i+1] for i in range(len(wear_rates)-1)),
            f"磨损率: {[f'{w:.2f}' for w in wear_rates]}"
        )

        # TC3.14: 6种材料抗磨排名
        ranking = self.wear_analyzer.compare_sediment_wear(
            ['tielimu', 'yuchuangmu', 'xiangjiaomu', 'bronze', 'ptfe', 'ceramic'],
            30, 1000, 5.0, 50.0
        )
        self.assert_true(
            "TC3.14: 排名包含6种材料",
            "边界", ranking['materials_analyzed'] == 6
        )
        self.assert_true(
            "TC3.15: 排名按磨损率升序",
            "边界",
            ranking['ranked_results'][0]['wear']['wear_rate_um_hour'] <=
            ranking['ranked_results'][-1]['wear']['wear_rate_um_hour']
        )

        # ---------- 异常场景 ----------
        print("\n  [ERROR] 异常场景")

        # TC3.16: 负泥沙浓度
        self.assert_raises(
            "TC3.16: 负浓度抛出异常",
            "异常",
            self.wear_analyzer.calculate_wear_rate,
            'tielimu', 30, 1000, -5.0, 50.0
        )

        # TC3.17: 无效材料
        self.assert_raises(
            "TC3.17: 无效材料抛出异常",
            "异常",
            self.wear_analyzer.calculate_wear_rate,
            'invalid', 30, 1000, 5.0, 50.0
        )

        # TC3.18: 负转速
        self.assert_raises(
            "TC3.18: 负转速抛出异常",
            "异常",
            self.wear_analyzer.calculate_wear_rate,
            'tielimu', -30, 1000, 5.0, 50.0
        )

        # TC3.19: 负载荷
        self.assert_raises(
            "TC3.19: 负载荷抛出异常",
            "异常",
            self.wear_analyzer.calculate_wear_rate,
            'tielimu', 30, -1000, 5.0, 50.0
        )

        # TC3.20: 负颗粒尺寸
        self.assert_raises(
            "TC3.20: 负颗粒尺寸抛出异常",
            "异常",
            self.wear_analyzer.calculate_wear_rate,
            'tielimu', 30, 1000, 5.0, -50.0
        )

        # TC3.21: 磨粒系数计算 - 硬度比大于1.2
        factor_hard = self.wear_analyzer.calculate_abrasive_factor(5.0, 50, 50.0)  # 泥沙硬度80 > 材料硬度50
        factor_soft = self.wear_analyzer.calculate_abrasive_factor(5.0, 100, 50.0)  # 泥沙硬度80 < 材料硬度100
        self.assert_true(
            "TC3.21: 软材料磨粒系数 > 硬材料",
            "异常", factor_hard > factor_soft,
            f"软材料: {factor_hard:.2f}, 硬材料: {factor_soft:.2f}"
        )

    # ============================================================
    # 测试4：虚拟体验 - 交互测试
    # ============================================================
    def test_virtual_experience(self):
        print("\n" + "=" * 70)
        print("  测试4：虚拟体验 - 交互测试")
        print("=" * 70)

        # 直接导入虚拟体验函数
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))
        from backend.main import virtual_film_formation

        # ---------- 正常场景 ----------
        print("\n  [NORMAL] 正常场景")

        # TC4.1: 标准工况水膜形成
        import asyncio
        result = asyncio.run(virtual_film_formation(30.0, 0.3, 20.0, 'andrade'))
        self.assert_true(
            "TC4.1: 返回结果包含film字段",
            "正常", 'film' in result
        )
        self.assert_true(
            "TC4.2: 返回结果包含pressure字段",
            "正常", 'pressure' in result
        )
        self.assert_true(
            "TC4.3: 返回结果包含lubrication_regime字段",
            "正常", 'lubrication_regime' in result
        )

        # TC4.4: 水膜厚度为正
        self.assert_true(
            "TC4.4: 最小水膜厚度 > 0",
            "正常", result['film']['min_thickness_micron'] > 0
        )
        self.assert_true(
            "TC4.5: 平均水膜厚度 > 0",
            "正常", result['film']['avg_thickness_micron'] > 0
        )

        # TC4.6: 润滑状态识别
        regimes = ['full_film', 'mixed_film', 'boundary_mixed', 'boundary']
        self.assert_true(
            "TC4.6: 润滑状态为有效值",
            "正常", result['lubrication_regime']['regime'] in regimes
        )

        # TC4.7: 质量评分在0-100之间
        self.assert_in_range(
            "TC4.7: 质量评分在0-100",
            "正常", result['lubrication_regime']['quality_score'], 0, 100
        )

        # TC4.8: 不同材料选择（通过不同工况模拟）
        # 低转速 -> 边界润滑
        result_low = asyncio.run(virtual_film_formation(5.0, 0.3, 20.0, 'andrade'))
        # 高转速 -> 完全流体动压润滑
        result_high = asyncio.run(virtual_film_formation(80.0, 0.3, 20.0, 'andrade'))
        self.assert_true(
            "TC4.8: 高转速质量评分 >= 低转速",
            "正常",
            result_high['lubrication_regime']['quality_score'] >= result_low['lubrication_regime']['quality_score']
        )

        # ---------- 边界场景 ----------
        print("\n  [BOUNDARY] 边界场景")

        # TC4.9: 极低转速 (1 RPM)
        result_min_rpm = asyncio.run(virtual_film_formation(1.0, 0.3, 20.0, 'andrade'))
        self.assert_in_range(
            "TC4.9: 极低转速质量评分有效",
            "边界", result_min_rpm['lubrication_regime']['quality_score'], 0, 100
        )

        # TC4.10: 极高转速 (200 RPM)
        result_max_rpm = asyncio.run(virtual_film_formation(200.0, 0.3, 20.0, 'andrade'))
        self.assert_in_range(
            "TC4.10: 极高转速质量评分有效",
            "边界", result_max_rpm['lubrication_regime']['quality_score'], 0, 100
        )

        # TC4.11: 极小偏心率 (0.05)
        result_low_ecc = asyncio.run(virtual_film_formation(30.0, 0.05, 20.0, 'andrade'))
        self.assert_true(
            "TC4.11: 小偏心率水膜分布有效",
            "边界", len(result_low_ecc['film']['thickness_distribution_micron']) > 0
        )

        # TC4.12: 极大偏心率 (0.9)
        result_high_ecc = asyncio.run(virtual_film_formation(30.0, 0.9, 20.0, 'andrade'))
        self.assert_true(
            "TC4.12: 大偏心率水膜分布有效",
            "边界", len(result_high_ecc['film']['thickness_distribution_micron']) > 0
        )

        # TC4.13: 极低温 (5°C)
        result_cold = asyncio.run(virtual_film_formation(30.0, 0.3, 5.0, 'andrade'))
        self.assert_in_range(
            "TC4.13: 低温下质量评分有效",
            "边界", result_cold['lubrication_regime']['quality_score'], 0, 100
        )

        # TC4.14: 极高温 (40°C)
        result_hot = asyncio.run(virtual_film_formation(30.0, 0.3, 40.0, 'andrade'))
        self.assert_in_range(
            "TC4.14: 高温下质量评分有效",
            "边界", result_hot['lubrication_regime']['quality_score'], 0, 100
        )

        # TC4.15: 水膜厚度分布点数正确
        dist = result['film']['thickness_distribution_micron']
        self.assert_true(
            "TC4.15: 水膜分布包含32个点（求解器网格）",
            "边界", len(dist) == 32,
            f"实际点数: {len(dist)}"
        )

        # TC4.16: 压力分布点数匹配
        pressure_dist = result['pressure']['distribution_pa']
        self.assert_true(
            "TC4.16: 压力分布点数与水膜一致",
            "边界", len(pressure_dist) == len(dist)
        )

        # ---------- 异常场景 ----------
        print("\n  [ERROR] 异常场景")

        # TC4.17: 负转速
        self.assert_raises(
            "TC4.17: 负转速抛出异常",
            "异常",
            virtual_film_formation, -10.0, 0.3, 20.0, 'andrade'
        )

        # TC4.18: 零转速
        self.assert_raises(
            "TC4.18: 零转速抛出异常",
            "异常",
            virtual_film_formation, 0.0, 0.3, 20.0, 'andrade'
        )

        # TC4.19: 偏心率超出范围 (< 0)
        self.assert_raises(
            "TC4.19: 负偏心率抛出异常",
            "异常",
            virtual_film_formation, 30.0, -0.1, 20.0, 'andrade'
        )

        # TC4.20: 偏心率超出范围 (> 1)
        self.assert_raises(
            "TC4.20: 偏心率>1抛出异常",
            "异常",
            virtual_film_formation, 30.0, 1.5, 20.0, 'andrade'
        )

        # TC4.21: 无效粘度模型
        self.assert_raises(
            "TC4.21: 无效粘度模型抛出异常",
            "异常",
            virtual_film_formation, 30.0, 0.3, 20.0, 'invalid_model'
        )

        # TC4.22: 极高转速下仍返回有效结果
        result_extreme = asyncio.run(virtual_film_formation(500.0, 0.3, 20.0, 'andrade'))
        self.assert_true(
            "TC4.22: 极高转速（500RPM）仍有有效结果",
            "异常", result_extreme['solver']['converged'] is not None
        )

        # TC4.23: 空化面积在合理范围
        self.assert_in_range(
            "TC4.23: 空化面积在0-1之间",
            "正常", result['cavitation']['area_fraction'], 0, 1
        )

        # TC4.24: 摩擦系数为正
        self.assert_true(
            "TC4.24: 摩擦系数 > 0",
            "正常", result['friction']['friction_coefficient'] > 0
        )

    # ============================================================
    # 测试运行和汇总
    # ============================================================
    def run_all_tests(self):
        print("╔" + "=" * 68 + "╗")
        print("║  v3.0 新增功能完整测试用例 - 正常/边界/异常场景全覆盖        ║")
        print("╚" + "=" * 68 + "╝")

        try:
            self.test_material_friction_coefficient()
        except Exception as e:
            print(f"\n[ERROR] 材料对比测试执行出错: {e}")
            import traceback
            traceback.print_exc()

        try:
            self.test_cross_era_life_comparison()
        except Exception as e:
            print(f"\n[ERROR] 跨时代对比测试执行出错: {e}")
            import traceback
            traceback.print_exc()

        try:
            self.test_sediment_wear_rate()
        except Exception as e:
            print(f"\n[ERROR] 泥沙磨损测试执行出错: {e}")
            import traceback
            traceback.print_exc()

        try:
            self.test_virtual_experience()
        except Exception as e:
            print(f"\n[ERROR] 虚拟体验测试执行出错: {e}")
            import traceback
            traceback.print_exc()

        self.print_summary()

    def print_summary(self):
        print("\n" + "=" * 70)
        print("  [SUMMARY] 测试结果汇总")
        print("=" * 70)

        total = self.passed_count + self.failed_count
        pass_rate = (self.passed_count / total * 100) if total > 0 else 0

        print(f"\n  总测试数: {total}")
        print(f"  [PASS] 通过: {self.passed_count}")
        print(f"  [FAIL] 失败: {self.failed_count}")
        print(f"  [RATE] 通过率: {pass_rate:.1f}%")

        print("\n  详细结果:")
        for result in self.results:
            print(result)

        # 分类统计
        categories = {}
        for r in self.results:
            if r.category not in categories:
                categories[r.category] = {'pass': 0, 'fail': 0}
            if r.passed:
                categories[r.category]['pass'] += 1
            else:
                categories[r.category]['fail'] += 1

        print("\n  分类统计:")
        for cat, stats in categories.items():
            cat_total = stats['pass'] + stats['fail']
            cat_rate = (stats['pass'] / cat_total * 100) if cat_total > 0 else 0
            icon = {"正常": "[N]", "边界": "[B]", "异常": "[E]"}.get(cat, "[?]")
            print(f"    {icon} {cat}: {stats['pass']}/{cat_total} ({cat_rate:.1f}%)")

        print("\n" + "=" * 70)
        if self.failed_count == 0:
            print("  [OK] 所有测试通过！")
        else:
            print(f"  [WARN] 有 {self.failed_count} 个测试失败，请检查")
        print("=" * 70)

        return self.failed_count == 0


def main():
    suite = FeatureTestSuite()
    success = suite.run_all_tests()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
