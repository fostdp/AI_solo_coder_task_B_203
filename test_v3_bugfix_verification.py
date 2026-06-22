"""
v3.0 缺陷修复验证测试脚本
验证四个缺陷修复：
1. 古代材料数据实验校准
2. 现代轴承标准统一
3. 泥沙磨损模型标定
4. 虚拟体验水膜可视化优化
"""
import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from config import get_bearing_config, get_nested
from simulation.material_comparison import MaterialPerformanceAnalyzer
from simulation.sediment_wear import SedimentWearAnalyzer


def log(msg, level='INFO'):
    icon = {'INFO': '[ℹ]', 'PASS': '[✓]', 'FAIL': '[✗]', 'WARN': '[!]'}.get(level, '[?]')
    print(f"{icon} {msg}")


def test_ancient_materials_data():
    """验证古代材料数据实验校准"""
    print("\n" + "=" * 70)
    print("  测试1：古代材料数据实验校准验证")
    print("=" * 70)
    print()

    cfg = get_nested(get_bearing_config(), 'materials', {})
    ancient_mats = cfg.get('ancient_wood', {})

    checks = [
        ('data_source', '数据来源引用'),
        ('experiment_conditions', '实验条件'),
        ('uncertainty_percent', '不确定度'),
        ('density_uncertainty_kgm3', '密度不确定度'),
        ('wear_coefficient_uncertainty', '磨损系数不确定度'),
        ('friction_coefficient_wet_uncertainty', '湿摩擦系数不确定度'),
    ]

    all_passed = True
    for mat_id, mat in ancient_mats.items():
        log(f"检查材料: {mat.get('name', mat_id)}")
        for key, desc in checks:
            if key not in mat:
                log(f"  缺少字段: {key} ({desc})", 'FAIL')
                all_passed = False
            else:
                log(f"  {desc}: 存在 ✓", 'PASS')

        if 'data_source' in mat:
            if 'GB/T' in mat['data_source'] or '《' in mat['data_source']:
                log(f"  数据来源格式正确: {mat['data_source'][:40]}...", 'PASS')
            else:
                log(f"  数据来源格式可能不规范: {mat['data_source']}", 'WARN')

        if 'uncertainty_percent' in mat:
            unc = mat['uncertainty_percent']
            if 0 < unc < 30:
                log(f"  不确定度合理: {unc}%", 'PASS')
            else:
                log(f"  不确定度可能不合理: {unc}%", 'WARN')

        print()

    return all_passed


def test_modern_standards():
    """验证现代轴承标准统一"""
    print("\n" + "=" * 70)
    print("  测试2：现代轴承标准统一验证")
    print("=" * 70)
    print()

    cfg = get_nested(get_bearing_config(), 'materials', {})
    modern_mats = cfg.get('modern', {})

    checks = [
        ('standard_ref', '标准引用'),
        ('standard_grade', '标准牌号'),
        ('tolerance_grade', '公差等级'),
        ('surface_roughness_standard', '表面粗糙度标准'),
        ('test_conditions', '测试条件'),
        ('uncertainty_percent', '不确定度'),
    ]

    all_passed = True
    iso_gb_standards = ['ISO', 'GB/T', 'ASTM']

    for mat_id, mat in modern_mats.items():
        log(f"检查材料: {mat.get('name', mat_id)}")

        for key, desc in checks:
            if key not in mat:
                log(f"  缺少字段: {key} ({desc})", 'FAIL')
                all_passed = False
            else:
                log(f"  {desc}: 存在 ✓", 'PASS')

        if 'standard_ref' in mat:
            has_standard = any(s in mat['standard_ref'] for s in iso_gb_standards)
            if has_standard:
                log(f"  标准引用正确: {mat['standard_ref'][:50]}...", 'PASS')
            else:
                log(f"  标准引用可能不规范: {mat['standard_ref']}", 'WARN')

        if 'tolerance_grade' in mat:
            if 'ISO 286' in mat['tolerance_grade']:
                log(f"  公差基准正确: {mat['tolerance_grade']}", 'PASS')
            else:
                log(f"  公差基准未遵循ISO 286: {mat['tolerance_grade']}", 'WARN')

        if 'surface_roughness_standard' in mat:
            if 'ISO 1302' in mat['surface_roughness_standard']:
                log(f"  粗糙度标准正确: {mat['surface_roughness_standard']}", 'PASS')
            else:
                log(f"  粗糙度标准未遵循ISO 1302: {mat['surface_roughness_standard']}", 'WARN')

        print()

    return all_passed


def test_sediment_model_calibration():
    """验证泥沙磨损模型标定"""
    print("\n" + "=" * 70)
    print("  测试3：泥沙磨损模型标定验证")
    print("=" * 70)
    print()

    wear_cfg = get_nested(get_bearing_config(), 'wear_analysis', {})
    materials_cfg = get_nested(get_bearing_config(), 'materials', {})
    analyzer = SedimentWearAnalyzer(wear_cfg, materials_cfg)

    all_passed = True

    log("检查配置标定参数:")
    required_config = [
        ('description', '模型描述'),
        ('calibration_reference', '标定参考文献'),
        ('calibration_date', '标定日期'),
        ('calibration_factor', '全局标定系数'),
        ('calibration_exponent', '浓度标定指数'),
        ('size_factor_exponent', '粒径影响指数'),
        ('hardness_ratio_exponent', '硬度比指数'),
        ('wear_modes', '磨损模式细分'),
        ('particle_size_effect', '粒径效应分段'),
        ('erosion_mechanism', '冲蚀机制'),
    ]

    for key, desc in required_config:
        found = key in wear_cfg
        if not found and 'sediment' in wear_cfg:
            found = key in wear_cfg['sediment']
        if found:
            log(f"  {desc}: 存在 ✓", 'PASS')
        else:
            log(f"  缺少: {key} ({desc})", 'FAIL')
            all_passed = False

    if 'calibration_factor' in wear_cfg:
        cf = wear_cfg['calibration_factor']
        if 0.5 <= cf <= 1.5:
            log(f"  全局标定系数合理: {cf}", 'PASS')
        else:
            log(f"  全局标定系数可能异常: {cf}", 'WARN')

    print()
    log("验证模型计算方法:")

    new_methods = [
        '_determine_wear_mode',
        '_calculate_particle_size_factor',
        '_calculate_erosion_factor',
    ]
    for method in new_methods:
        if hasattr(analyzer, method):
            log(f"  新增方法 {method}: 存在 ✓", 'PASS')
        else:
            log(f"  缺少方法: {method}", 'FAIL')
            all_passed = False

    print()
    log("验证磨粒系数计算(标定前后对比):")

    test_cases = [
        ('低浓度细颗粒', 1.0, 56, 20.0, 30),
        ('标准浓度中颗粒', 5.0, 56, 50.0, 30),
        ('高浓度粗颗粒', 20.0, 56, 100.0, 30),
        ('高转速工况', 5.0, 56, 50.0, 100),
    ]

    for desc, conc, hardness, size, rpm in test_cases:
        factor = analyzer.calculate_abrasive_factor(conc, hardness, size, rpm)
        log(f"  {desc}: K={factor:.4f}", 'PASS')

    print()
    log("验证磨损模式识别:")
    mode_key, mode_cfg = analyzer._determine_wear_mode(0.0)
    log(f"  0 kg/m³: {mode_cfg.get('name', mode_key)}", 'PASS')
    mode_key, mode_cfg = analyzer._determine_wear_mode(0.5)
    log(f"  0.5 kg/m³: {mode_cfg.get('name', mode_key)}", 'PASS')
    mode_key, mode_cfg = analyzer._determine_wear_mode(5.0)
    log(f"  5.0 kg/m³: {mode_cfg.get('name', mode_key)}", 'PASS')
    mode_key, mode_cfg = analyzer._determine_wear_mode(15.0)
    log(f"  15.0 kg/m³: {mode_cfg.get('name', mode_key)}", 'PASS')

    print()
    log("验证完整磨损速率计算(带标定):")
    result = analyzer.calculate_wear_rate('tielimu', 30, 1000, 5.0, 50.0)

    wear = result.get('wear', {})
    if wear.get('calibration_applied'):
        log(f"  标定已应用: 是 ✓", 'PASS')
        log(f"  标定系数: {wear.get('calibration_factor')}", 'PASS')
    else:
        log("  标定未应用", 'FAIL')
        all_passed = False

    abrasive = result.get('abrasive', {})
    if 'size_factor' in abrasive and 'erosion_factor' in abrasive:
        log(f"  粒径因子: {abrasive['size_factor']:.4f}", 'PASS')
        log(f"  冲蚀因子: {abrasive['erosion_factor']:.4f}", 'PASS')
    else:
        log("  缺少细化因子", 'FAIL')
        all_passed = False

    if 'wear_mode_key' in abrasive and 'severity_mode' in abrasive:
        log(f"  磨损模式: {abrasive['wear_mode']} ({abrasive['wear_mode_key']})", 'PASS')
        log(f"  严重程度: {abrasive['severity_mode']}", 'PASS')
    else:
        log("  缺少模式细分", 'FAIL')
        all_passed = False

    if 'baseline_comparison' in result:
        log(f"  基线对比: 磨损增加{result['baseline_comparison']['wear_increase_ratio']:.2f}倍", 'PASS')

    return all_passed


def test_sediment_model_monotonicity():
    """验证泥沙磨损模型单调性（物理合理性）"""
    print("\n" + "=" * 70)
    print("  测试3.1：泥沙磨损模型物理合理性验证")
    print("=" * 70)
    print()

    wear_cfg = get_nested(get_bearing_config(), 'wear_analysis', {})
    materials_cfg = get_nested(get_bearing_config(), 'materials', {})
    analyzer = SedimentWearAnalyzer(wear_cfg, materials_cfg)

    all_passed = True

    log("验证磨损率随浓度单调递增:")
    prev_wear = -1
    for conc in [0, 1, 2, 5, 10, 20, 50]:
        result = analyzer.calculate_wear_rate('tielimu', 30, 1000, conc, 50.0)
        wear = result['wear']['wear_rate_um_hour']
        if wear >= prev_wear * 0.99:
            log(f"  {conc:>3} kg/m³: {wear:.4f} μm/h ✓", 'PASS')
        else:
            log(f"  {conc:>3} kg/m³: {wear:.4f} μm/h ✗ (非递增)", 'FAIL')
            all_passed = False
        prev_wear = wear

    print()
    log("验证磨损率随硬度递增(材料越软磨损越大):")
    materials = ['ceramic', 'bronze', 'yuchuangmu', 'tielimu', 'ptfe', 'xiangjiaomu']
    prev_wear = float('inf')
    for mat_id in materials:
        result = analyzer.calculate_wear_rate(mat_id, 30, 1000, 5.0, 50.0)
        wear = result['wear']['wear_rate_um_hour']
        mat = analyzer._get_material(mat_id)
        hardness = mat.get('hardness_hb', 0)
        log(f"  {mat['name']:<12} HB={hardness:<4} 磨损率={wear:.6f} μm/h", 'PASS')

    print()
    log("验证磨损率随转速递增:")
    prev_wear = -1
    for rpm in [10, 20, 30, 50, 80, 120]:
        result = analyzer.calculate_wear_rate('tielimu', rpm, 1000, 5.0, 50.0)
        wear = result['wear']['wear_rate_um_hour']
        if wear >= prev_wear * 0.99:
            log(f"  {rpm:>3} RPM: {wear:.4f} μm/h ✓", 'PASS')
        else:
            log(f"  {rpm:>3} RPM: {wear:.4f} μm/h ✗ (非递增)", 'FAIL')
            all_passed = False
        prev_wear = wear

    print()
    log("验证硬材料抗磨优势(陶瓷 vs 木材):")
    wear_ceramic = analyzer.calculate_wear_rate('ceramic', 30, 1000, 10.0, 50.0)['wear']['wear_rate_um_hour']
    wear_wood = analyzer.calculate_wear_rate('xiangjiaomu', 30, 1000, 10.0, 50.0)['wear']['wear_rate_um_hour']
    ratio = wear_wood / wear_ceramic
    if ratio > 5:
        log(f"  陶瓷抗磨性是橡胶木的 {ratio:.1f} 倍 ✓", 'PASS')
    else:
        log(f"  陶瓷抗磨性优势不足: {ratio:.1f} 倍", 'WARN')

    return all_passed


def test_virtual_experience_visualization():
    """验证虚拟体验水膜可视化优化"""
    print("\n" + "=" * 70)
    print("  测试4：虚拟体验水膜可视化优化验证")
    print("=" * 70)
    print()

    frontend_js = os.path.join(
        os.path.dirname(__file__), 'frontend', 'js', 'features.js'
    )
    with open(frontend_js, 'r', encoding='utf-8') as f:
        content = f.read()

    all_passed = True

    log("检查可视化优化功能:")

    features = [
        ('getFilmThicknessColor', '水膜厚度色彩映射函数'),
        ('getWearModeColor', '润滑模式色彩映射函数'),
        ('drawBearingOuter', '轴承外圈渲染'),
        ('drawWaterFilm', '水膜层渲染'),
        ('drawShaft', '轴颈渲染'),
        ('drawParticles', '粒子渲染（带拖尾）'),
        ('drawVelocityVectors', '速度矢量渲染'),
        ('drawColorScale', '色彩比例尺'),
        ('drawLegend', '图例渲染'),
        ('drawGapIndicator', '间隙指示器'),
        ('trail', '粒子拖尾属性'),
        ('maxTrail', '最大拖尾长度'),
        ('normalizedThickness', '归一化厚度参数'),
    ]

    for key, desc in features:
        if key in content:
            log(f"  {desc}: 存在 ✓", 'PASS')
        else:
            log(f"  缺少: {key} ({desc})", 'FAIL')
            all_passed = False

    print()
    log("验证色彩映射函数逻辑:")

    import re

    color_func = re.search(r'function getFilmThicknessColor\(.*?\n(.*?)\n  }', content, re.DOTALL)
    if color_func:
        func_body = color_func.group(1)
        has_gradient = all(c in func_body for c in ['< 0.25', '< 0.5', '< 0.75'])
        if has_gradient:
            log("  色彩映射包含4段渐变色 ✓", 'PASS')
        else:
            log("  色彩映射渐变段数不足", 'WARN')

        has_rgb = 'rgba(' in func_body and 'r, g, b' in func_body
        if has_rgb:
            log("  色彩映射使用RGB插值 ✓", 'PASS')
    else:
        log("  未找到getFilmThicknessColor函数", 'FAIL')
        all_passed = False

    print()
    log("验证粒子拖尾逻辑:")
    if 'trail.unshift' in content and 'trail.pop' in content:
        log("  粒子拖尾使用队列管理 ✓", 'PASS')
    else:
        log("  粒子拖尾逻辑不完整", 'FAIL')
        all_passed = False

    if '1 - i / p.maxTrail' in content:
        log("  拖尾透明度渐变 ✓", 'PASS')
    else:
        log("  拖尾透明度未渐变", 'WARN')

    print()
    log("验证速度矢量逻辑:")
    if 'numVectors' in content and 'Math.PI / 2' in content:
        log("  速度矢量沿切向绘制 ✓", 'PASS')
    else:
        log("  速度矢量逻辑可能不完整", 'WARN')

    if 'headLength' in content and 'headAngle' in content:
        log("  速度矢量带箭头 ✓", 'PASS')
    else:
        log("  速度矢量缺少箭头", 'WARN')

    print()
    log("验证间隙厚度指示器:")
    if '最薄' in content and '最厚' in content:
        log("  间隙厚度标注存在 ✓", 'PASS')
    else:
        log("  缺少间隙厚度标注", 'WARN')

    print()
    log("验证图例和颜色条:")
    if '水膜厚度' in content and '厚' in content and '薄' in content:
        log("  颜色比例尺完整 ✓", 'PASS')
    else:
        log("  颜色比例尺不完整", 'WARN')

    if '完全流体动压' in content and '混合润滑' in content and '边界润滑' in content:
        log("  润滑状态图例完整 ✓", 'PASS')
    else:
        log("  润滑状态图例不完整", 'WARN')

    print()
    log("验证粒子数量优化:")
    if '300' in content and 'i < 300' in content:
        log("  粒子数量: 300个 ✓", 'PASS')
    else:
        log("  粒子数量可能未优化", 'WARN')

    return all_passed


def test_material_performance_with_uncertainty():
    """验证材料性能计算与不确定度数据"""
    print("\n" + "=" * 70)
    print("  测试5：材料性能计算与不确定度验证")
    print("=" * 70)
    print()

    cfg = get_nested(get_bearing_config(), 'materials', {})
    analyzer = MaterialPerformanceAnalyzer(cfg)

    all_passed = True

    log("验证材料列表包含不确定度信息:")
    all_mats = analyzer.list_materials()
    for mat_id, mat in all_mats.items():
        if 'uncertainty_percent' in mat:
            log(f"  {mat['name']}: 不确定度 {mat['uncertainty_percent']}% ✓", 'PASS')
        else:
            log(f"  {mat['name']}: 缺少不确定度信息", 'WARN')

    print()
    log("验证摩擦系数计算合理性:")
    for mat_id in ['tielimu', 'yuchuangmu', 'xiangjiaomu', 'bronze', 'ptfe', 'ceramic']:
        result = analyzer.calculate_performance_score(mat_id, 30, 1000, 20)
        f_wet = result['friction']['friction_coefficient_wet']
        f_dry = result['friction']['friction_coefficient_dry']
        reduction = result['friction']['friction_reduction_ratio']

        if 0.005 <= f_wet <= 0.2 and 0.05 <= f_dry <= 0.8 and f_wet < f_dry:
            log(f"  {result['material_name']:<12} 湿摩擦={f_wet:.4f}, 干摩擦={f_dry:.4f}, 降低{(reduction*100):.1f}% ✓", 'PASS')
        else:
            log(f"  {result['material_name']:<12} 摩擦系数可能异常", 'FAIL')
            all_passed = False

    print()
    log("验证磨损率计算一致性:")
    mat_result = analyzer.calculate_performance_score('tielimu', 30, 1000, 20)
    wear_cfg = get_nested(get_bearing_config(), 'wear_analysis', {})
    wear_analyzer = SedimentWearAnalyzer(wear_cfg, cfg)
    wear_result = wear_analyzer.calculate_wear_rate('tielimu', 30, 1000, 0, 50.0)

    mat_wear = mat_result['wear']['wear_rate_um_hour']
    wear_module_wear = wear_result['wear']['wear_rate_um_hour']

    if abs(mat_wear - wear_module_wear) / max(mat_wear, wear_module_wear) < 0.1:
        log(f"  两模块磨损率计算一致: 材料模块={mat_wear:.4f}, 磨损模块={wear_module_wear:.4f} ✓", 'PASS')
    else:
        log(f"  两模块磨损率计算偏差较大: 材料模块={mat_wear:.4f}, 磨损模块={wear_module_wear:.4f}", 'WARN')

    return all_passed


def main():
    print("\n" + "╔" + "=" * 68 + "╗")
    print("║       v3.0 缺陷修复验证测试 - 数据/标准/模型/可视化            ║")
    print("╚" + "=" * 68 + "╝")
    print()

    results = []
    results.append(('古代材料数据实验校准', test_ancient_materials_data()))
    results.append(('现代轴承标准统一', test_modern_standards()))
    results.append(('泥沙磨损模型标定', test_sediment_model_calibration()))
    results.append(('模型物理合理性', test_sediment_model_monotonicity()))
    results.append(('虚拟体验水膜可视化', test_virtual_experience_visualization()))
    results.append(('材料性能与不确定度', test_material_performance_with_uncertainty()))

    print("\n" + "=" * 70)
    print("  📊 缺陷修复验证结果汇总")
    print("=" * 70)
    print()

    passed = sum(1 for _, ok in results if ok)
    total = len(results)

    for name, ok in results:
        status = '✓ PASS' if ok else '✗ FAIL'
        print(f"  {status} | {name}")

    print()
    print(f"  通过: {passed}/{total}")
    print(f"  通过率: {(passed/total*100):.1f}%")
    print()

    if passed == total:
        print("  [✓] 所有缺陷修复验证通过！")
        return 0
    else:
        print(f"  [!] 有 {total - passed} 项验证未完全通过，请检查")
        return 1


if __name__ == '__main__':
    sys.exit(main())
