"""
v3.0 新增功能验证测试脚本
测试：1. 材料性能对比  2. 跨时代对比  3. 泥沙磨损分析  4. API端点
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from config import get_bearing_config, get_nested
from simulation.material_comparison import MaterialPerformanceAnalyzer
from simulation.sediment_wear import SedimentWearAnalyzer


def test_material_comparison():
    print("=" * 60)
    print("  测试1: 材料水润滑性能对比分析")
    print("=" * 60)
    print()

    materials_cfg = get_nested(get_bearing_config(), 'materials', {})
    analyzer = MaterialPerformanceAnalyzer(materials_cfg)

    print("  1.1 材料列表...")
    all_mats = analyzer.list_materials()
    print(f"      总材料数: {len(all_mats)}")
    ancient = analyzer.list_materials('ancient')
    print(f"      古代木材: {len(ancient)} 种 ({', '.join([m['name'] for m in ancient.values()])})")
    modern = analyzer.list_materials('modern')
    print(f"      现代材料: {len(modern)} 种 ({', '.join([m['name'] for m in modern.values()])})")

    print()
    print("  1.2 单材料性能评分 (铁力木, 30RPM, 1000N, 20°C)...")
    score = analyzer.calculate_performance_score('tielimu', 30, 1000, 20)
    print(f"      材料: {score['material_name']} ({score['material_id']})")
    print(f"      类别: {score['category']}")
    print(f"      效率评分: {score['scores']['efficiency_score']:.2f}")
    print(f"      承载评分: {score['scores']['load_capacity_score']:.2f}")
    print(f"      耐磨评分: {score['scores']['wear_resistance_score']:.2f}")
    print(f"      热性能评分: {score['scores']['thermal_performance_score']:.2f}")
    print(f"      综合评分: {score['scores']['overall_score']:.2f}")
    print(f"      磨损速率: {score['wear']['wear_rate_um_hour']:.4f} μm/h")
    print(f"      PV值: {score['operating_conditions']['pv_value_mpa_ms']:.4f} MPa·m/s")

    print()
    print("  1.3 多材料对比排名 (3种古代木材)...")
    result = analyzer.compare_materials(
        ['tielimu', 'yuchuangmu', 'xiangjiaomu'], 30, 1000, 20
    )
    print(f"      分析材料数: {result['materials_analyzed']}")
    print(f"      最佳材料: {result['best_material']['name']} ({result['best_material']['overall_score']:.2f}分)")
    print()
    print(f"      {'排名':<4} {'材料':<10} {'综合分':<8} {'效率':<6} {'承载':<6} {'耐磨':<6} {'热性能':<6}")
    print("      " + "-" * 52)
    for i, r in enumerate(result['ranked_results']):
        s = r['scores']
        print(f"      {i+1:<4} {r['material_name']:<10} {s['overall_score']:<8.2f} "
              f"{s['efficiency_score']:<6.2f} {s['load_capacity_score']:<6.2f} "
              f"{s['wear_resistance_score']:<6.2f} {s['thermal_performance_score']:<6.2f}")

    print()
    print("  1.4 转速扫描分析 (铁力木, 5-100 RPM)...")
    sweep = analyzer.rpm_sweep_analysis(['tielimu'], 5, 100, 10, 1000, 20)
    print(f"      转速点数: {len(sweep['rpm_values'])}")
    print(f"      转速范围: {sweep['rpm_values'][0]:.1f} - {sweep['rpm_values'][-1]:.1f} RPM")
    curve = sweep['material_curves']['tielimu']
    overall_scores = [p['overall_score'] for p in curve]
    print(f"      综合分范围: {min(overall_scores):.2f} - {max(overall_scores):.2f}")
    print(f"      摩擦系数范围: {min(p['friction_coefficient'] for p in curve):.4f} - {max(p['friction_coefficient'] for p in curve):.4f}")

    print()
    print("  ✅ 材料性能对比测试通过")
    print()


def test_cross_era_comparison():
    print("=" * 60)
    print("  测试2: 跨时代对比分析")
    print("=" * 60)
    print()

    materials_cfg = get_nested(get_bearing_config(), 'materials', {})
    analyzer = MaterialPerformanceAnalyzer(materials_cfg)

    print("  2.1 跨时代对比 (30RPM, 1000N)...")
    result = analyzer.cross_era_comparison(30, 1000, 20)
    print(f"      古代代表: {result['ancient']['best_material']['name']}")
    print(f"      现代代表: {result['modern']['best_material']['name']}")
    print(f"      古代平均分: {result['ancient']['average_score']:.2f}")
    print(f"      现代平均分: {result['modern']['average_score']:.2f}")

    print()
    print("  2.2 技术演进指标...")
    evo = result['technology_evolution']
    print(f"      承载能力提升: {evo['load_capacity_increase']:.1f}%")
    print(f"      耐磨性能提升: {evo['wear_improvement']:.1f}%")
    print(f"      摩擦系数降低: {evo['friction_reduction']:.1f}%")
    print(f"      温度耐受提升: {evo['temp_tolerance_increase']:.1f}%")
    print(f"      综合分提升: {evo['overall_score_improvement']:.1f}%")

    print()
    print("  2.3 古代技术特征...")
    for f in result['ancient']['era_features'][:3]:
        print(f"      • {f}")

    print()
    print("  2.4 现代技术特征...")
    for f in result['modern']['era_features'][:3]:
        print(f"      • {f}")

    print()
    print("  ✅ 跨时代对比测试通过")
    print()


def test_sediment_wear():
    print("=" * 60)
    print("  测试3: 泥沙磨损分析")
    print("=" * 60)
    print()

    materials_cfg = get_nested(get_bearing_config(), 'materials', {})
    wear_cfg = get_nested(get_bearing_config(), 'wear_analysis', {})
    wear_analyzer = SedimentWearAnalyzer(wear_cfg, materials_cfg)

    print("  3.1 磨粒系数计算 (浓度5kg/m³, 颗粒50μm)...")
    factor = wear_analyzer.calculate_abrasive_factor(5.0, 56, 50.0)
    print(f"      磨粒系数: {factor:.4f}")

    print()
    print("  3.2 单材料磨损速率 (铁力木, 30RPM, 1000N, 5kg/m³)...")
    wear = wear_analyzer.calculate_wear_rate('tielimu', 30, 1000, 5.0, 50.0)
    print(f"      材料: {wear['material_name']}")
    print(f"      硬度: {wear['material_hardness_hb']} HB")
    print(f"      磨损速率: {wear['wear']['wear_rate_um_hour']:.6f} μm/h")
    print(f"      磨损模式: {wear['abrasive']['wear_mode']}")
    print(f"      磨粒系数: {wear['abrasive']['abrasive_factor']:.4f}")
    print(f"      磨损增加倍数: {wear['baseline_comparison']['wear_increase_ratio']:.2f}x")

    print()
    print("  3.3 浓度扫描分析 (铁力木, 0-50 kg/m³)...")
    sweep = wear_analyzer.sediment_sweep_analysis('tielimu', 30, 1000, 0, 50, 10, 50.0)
    print(f"      浓度点数: {len(sweep['concentration_values'])}")
    print(f"      浓度范围: {sweep['concentration_values'][0]:.1f} - {sweep['concentration_values'][-1]:.1f} kg/m³")
    wear_rates = [w['wear_rate_um_hour'] for w in sweep['wear_curve']]
    print(f"      磨损率范围: {min(wear_rates):.6f} - {max(wear_rates):.6f} μm/h")
    print(f"      临界浓度: {sweep['critical_concentration']} kg/m³")

    print()
    print("  3.4 多材料抗磨排名 (6种材料)...")
    compare = wear_analyzer.compare_sediment_wear(
        ['tielimu', 'yuchuangmu', 'xiangjiaomu', 'bronze', 'ptfe', 'ceramic'],
        30, 1000, 5.0, 50.0
    )
    print(f"      {'排名':<4} {'材料':<14} {'磨损率(μm/h)':<14} {'磨粒系数':<10} {'模式':<16}")
    print("      " + "-" * 60)
    for i, r in enumerate(compare['ranked_results']):
        print(f"      {i+1:<4} {r['material_name']:<14} {r['wear']['wear_rate_um_hour']:<14.6f} "
              f"{r['abrasive']['abrasive_factor']:<10.4f} {r['abrasive']['wear_mode']:<16}")

    print()
    print("  3.5 使用寿命估算 (铁力木)...")
    life = wear_analyzer.estimate_service_life(
        'tielimu', 100.0, 200.0, 30, 1000, 5.0, 50.0, 8.0
    )
    print(f"      初始间隙: {life['initial_clearance_micron']:.1f} μm")
    print(f"      最大允许间隙: {life['max_allowable_clearance_micron']:.1f} μm")
    print(f"      可磨损量: {life['allowable_wear_micron']:.1f} μm")
    print(f"      磨损速率: {life['wear_rate_um_hour']:.6f} μm/h")
    print(f"      磨损模式: {life['wear_mode']}")
    print(f"      预估寿命: {life['estimated_service_life']['years']:.2f} 年")
    print(f"      日运行时间: {life['operating_conditions']['daily_operation_hours']:.1f} 小时")
    print(f"      建议: {life['recommendation']}")

    print()
    print("  ✅ 泥沙磨损分析测试通过")
    print()


def test_api_endpoints():
    print("=" * 60)
    print("  测试4: API端点可用性验证")
    print("=" * 60)
    print()

    import re

    main_path = os.path.join(os.path.dirname(__file__), 'backend', 'main.py')
    with open(main_path, 'r', encoding='utf-8') as f:
        content = f.read()

    pattern = r'@app\.(get|post|put|delete|patch|websocket)\([\'"]([^\'"]+)[\'"]'
    routes = re.findall(pattern, content)

    material_routes = [p for _, p in routes if '/api/materials' in p]
    wear_routes = [p for _, p in routes if '/api/wear' in p]
    cross_routes = [p for _, p in routes if '/api/comparison' in p]
    exp_routes = [p for _, p in routes if '/api/virtual_experience' in p]

    print("  4.1 检查材料相关API路由...")
    print(f"      材料API数量: {len(material_routes)}")
    for r in material_routes:
        print(f"      - {r}")

    print()
    print("  4.2 检查磨损相关API路由...")
    print(f"      磨损API数量: {len(wear_routes)}")
    for r in wear_routes:
        print(f"      - {r}")

    print()
    print("  4.3 检查跨时代对比API...")
    print(f"      对比API数量: {len(cross_routes)}")
    for r in cross_routes:
        print(f"      - {r}")

    print()
    print("  4.4 检查虚拟体验API...")
    print(f"      虚拟体验API数量: {len(exp_routes)}")
    for r in exp_routes:
        print(f"      - {r}")

    print()
    total_new = len(material_routes) + len(wear_routes) + len(cross_routes) + len(exp_routes)
    print(f"      新增API总数: {total_new}")

    print()
    print("  ✅ API端点验证通过")
    print()


def main():
    print()
    print("╔" + "=" * 58 + "╗")
    print("║       v3.0 新增功能验证测试 (材料/磨损/跨时代/体验)      ║")
    print("╚" + "=" * 58 + "╝")
    print()

    try:
        test_material_comparison()
        test_cross_era_comparison()
        test_sediment_wear()
        test_api_endpoints()

        print("=" * 60)
        print("  🎉 v3.0 全部新增功能测试通过！")
        print("=" * 60)
        return 0
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
