"""材料水润滑性能对比分析模块
功能：
1. 不同木材（铁力木、愈疮木、橡胶木）的水润滑性能对比
2. 古代vs现代轴承材料跨时代对比
3. 综合性能评分与排序
"""

import math
from typing import Dict, List, Optional, Tuple


class MaterialPerformanceAnalyzer:
    def __init__(self, materials_config: Dict):
        self.materials = materials_config
        self.ancient_wood = materials_config.get('ancient_wood', {})
        self.modern = materials_config.get('modern', {})
        self.all_materials = {**self.ancient_wood, **self.modern}

    def get_material(self, material_id: str) -> Optional[Dict]:
        return self.all_materials.get(material_id)

    def list_materials(self, category: Optional[str] = None) -> Dict[str, Dict]:
        if category == 'ancient':
            return self.ancient_wood
        elif category == 'modern':
            return self.modern
        return self.all_materials

    def calculate_performance_score(
        self,
        material_id: str,
        rpm: float = 30.0,
        load_n: float = 1000.0,
        temperature_c: float = 20.0,
    ) -> Dict:
        if not material_id:
            raise ValueError('材料ID不能为空')
        mat = self.get_material(material_id)
        if not mat:
            raise ValueError(f'未知材料: {material_id}')
        if rpm <= 0:
            raise ValueError(f'转速必须为正数，当前值: {rpm}')
        if load_n <= 0:
            raise ValueError(f'载荷必须为正数，当前值: {load_n}')

        R = 0.05
        L = 0.2
        A_contact = 2 * math.pi * R * L
        p_mean = load_n / A_contact
        p_mpa = p_mean / 1e6

        omega = rpm * 2 * math.pi / 60.0
        v_slide = omega * R

        f_wet = mat['friction_coefficient_wet']
        wear_coeff = mat['wear_coefficient']

        pressure_margin = max(0, mat['max_allowable_pressure_mpa'] - p_mpa) / mat['max_allowable_pressure_mpa']

        temp_margin = max(0, mat['max_allowable_temp_c'] - temperature_c) / mat['max_allowable_temp_c']

        pv_value = p_mpa * v_slide

        wear_rate = wear_coeff * load_n * v_slide
        wear_rate_um_per_hour = wear_rate * 3600 * 1e6

        efficiency_score = 1.0 / (f_wet + 0.01) * 0.1
        efficiency_score = min(efficiency_score, 1.0)

        load_capacity_score = min(1.0, p_mpa / mat['max_allowable_pressure_mpa'] * 2)

        wear_resistance_score = 1.0 / (wear_rate_um_per_hour / 10 + 0.1) * 0.1
        wear_resistance_score = min(wear_resistance_score, 1.0)

        thermal_score = (temp_margin + 0.5) * 0.7 + (1.0 / (mat['thermal_conductivity_wmk'] + 1) * 0.3)
        thermal_score = min(thermal_score, 1.0)

        overall_score = (
            efficiency_score * 0.30
            + load_capacity_score * 0.25
            + wear_resistance_score * 0.25
            + thermal_score * 0.20
        ) * 100

        return {
            'material_id': material_id,
            'material_name': mat['name'],
            'scientific_name': mat['scientific_name'],
            'category': 'ancient' if material_id in self.ancient_wood else 'modern',
            'operating_conditions': {
                'rpm': rpm,
                'load_n': load_n,
                'temperature_c': temperature_c,
                'pv_value_mpa_ms': pv_value,
                'mean_pressure_mpa': p_mpa,
                'sliding_speed_ms': v_slide,
            },
            'friction': {
                'friction_coefficient_wet': f_wet,
                'friction_coefficient_dry': mat['friction_coefficient_dry'],
                'friction_reduction_ratio': (mat['friction_coefficient_dry'] - f_wet) / mat['friction_coefficient_dry'],
            },
            'wear': {
                'wear_coefficient': wear_coeff,
                'wear_rate_um_hour': wear_rate_um_per_hour,
                'estimated_life_hours_100um': 100.0 / wear_rate_um_per_hour if wear_rate_um_per_hour > 0 else float('inf'),
            },
            'pressure': {
                'mean_pressure_mpa': p_mpa,
                'max_allowable_pressure_mpa': mat['max_allowable_pressure_mpa'],
                'pressure_utilization_ratio': p_mpa / mat['max_allowable_pressure_mpa'],
                'pressure_safety_margin': pressure_margin,
            },
            'thermal': {
                'operating_temp_c': temperature_c,
                'max_allowable_temp_c': mat['max_allowable_temp_c'],
                'thermal_conductivity_wmk': mat['thermal_conductivity_wmk'],
                'temp_safety_margin': temp_margin,
            },
            'scores': {
                'efficiency_score': efficiency_score * 100,
                'load_capacity_score': load_capacity_score * 100,
                'wear_resistance_score': wear_resistance_score * 100,
                'thermal_performance_score': thermal_score * 100,
                'overall_score': overall_score,
            },
            'lubrication_mechanism': mat['lubrication_mechanism'],
            'historical_period': mat['historical_period'],
            'description': mat['description'],
        }

    def compare_materials(
        self,
        material_ids: List[str],
        rpm: float = 30.0,
        load_n: float = 1000.0,
        temperature_c: float = 20.0,
    ) -> Dict:
        results = []
        for mid in material_ids:
            try:
                perf = self.calculate_performance_score(mid, rpm, load_n, temperature_c)
                results.append(perf)
            except ValueError:
                continue

        results.sort(key=lambda x: x['scores']['overall_score'], reverse=True)

        best = results[0] if results else None
        reference = results[-1] if results else None

        comparisons = []
        if best and len(results) > 1:
            for r in results:
                comparisons.append({
                    'material_id': r['material_id'],
                    'material_name': r['material_name'],
                    'overall_score': r['scores']['overall_score'],
                    'vs_best_percent': r['scores']['overall_score'] / best['scores']['overall_score'] * 100,
                    'vs_worst_percent': r['scores']['overall_score'] / reference['scores']['overall_score'] * 100 if reference else 0,
                })

        return {
            'operating_conditions': {
                'rpm': rpm,
                'load_n': load_n,
                'temperature_c': temperature_c,
            },
            'materials_analyzed': len(results),
            'ranked_results': results,
            'comparison_summary': comparisons,
            'best_material': {
                'material_id': best['material_id'],
                'name': best['material_name'],
                'overall_score': best['scores']['overall_score'],
            } if best else None,
        }

    def cross_era_comparison(
        self,
        rpm: float = 30.0,
        load_n: float = 1000.0,
        temperature_c: float = 20.0,
    ) -> Dict:
        ancient_ids = list(self.ancient_wood.keys())
        modern_ids = list(self.modern.keys())

        ancient_comparison = self.compare_materials(ancient_ids, rpm, load_n, temperature_c)
        modern_comparison = self.compare_materials(modern_ids, rpm, load_n, temperature_c)

        ancient_best = ancient_comparison['best_material']
        modern_best = modern_comparison['best_material']

        ancient_avg_score = sum(
            r['scores']['overall_score'] for r in ancient_comparison['ranked_results']
        ) / len(ancient_comparison['ranked_results']) if ancient_comparison['ranked_results'] else 0

        modern_avg_score = sum(
            r['scores']['overall_score'] for r in modern_comparison['ranked_results']
        ) / len(modern_comparison['ranked_results']) if modern_comparison['ranked_results'] else 0

        best_ancient_perf = ancient_comparison['ranked_results'][0] if ancient_comparison['ranked_results'] else None
        best_modern_perf = modern_comparison['ranked_results'][0] if modern_comparison['ranked_results'] else None

        tech_evolution = {}
        if best_ancient_perf and best_modern_perf:
            tech_evolution = {
                'friction_reduction': (
                    best_ancient_perf['friction']['friction_coefficient_wet']
                    - best_modern_perf['friction']['friction_coefficient_wet']
                ) / best_ancient_perf['friction']['friction_coefficient_wet'] * 100,
                'wear_improvement': (
                    best_ancient_perf['wear']['wear_rate_um_hour']
                    - best_modern_perf['wear']['wear_rate_um_hour']
                ) / best_ancient_perf['wear']['wear_rate_um_hour'] * 100,
                'load_capacity_increase': (
                    best_modern_perf['pressure']['max_allowable_pressure_mpa']
                    - best_ancient_perf['pressure']['max_allowable_pressure_mpa']
                ) / best_ancient_perf['pressure']['max_allowable_pressure_mpa'] * 100,
                'temp_tolerance_increase': (
                    best_modern_perf['thermal']['max_allowable_temp_c']
                    - best_ancient_perf['thermal']['max_allowable_temp_c']
                ) / best_ancient_perf['thermal']['max_allowable_temp_c'] * 100,
                'overall_score_improvement': (
                    modern_best['overall_score'] - ancient_best['overall_score']
                ) / ancient_best['overall_score'] * 100 if ancient_best['overall_score'] > 0 else 0,
            }

        return {
            'operating_conditions': {
                'rpm': rpm,
                'load_n': load_n,
                'temperature_c': temperature_c,
            },
            'ancient': {
                'materials': ancient_comparison,
                'average_score': ancient_avg_score,
                'best_material': ancient_best,
                'era_features': [
                    '天然材料，就地取材',
                    '边界润滑为主，辅以流体动压',
                    '自润滑树脂（部分木材）',
                    '加工工艺简单',
                    '耐水湿性能好',
                    '承载能力有限',
                ],
            },
            'modern': {
                'materials': modern_comparison,
                'average_score': modern_avg_score,
                'best_material': modern_best,
                'era_features': [
                    '工程合金/聚合物/陶瓷',
                    '完整流体动压润滑',
                    '精密加工，表面光洁度高',
                    '承载能力大幅提升',
                    '可适应高速高温工况',
                    '使用寿命长',
                ],
            },
            'technology_evolution': tech_evolution,
        }

    def rpm_sweep_analysis(
        self,
        material_ids: List[str],
        rpm_min: float = 5.0,
        rpm_max: float = 100.0,
        rpm_steps: int = 20,
        load_n: float = 1000.0,
        temperature_c: float = 20.0,
    ) -> Dict:
        rpm_values = [
            rpm_min + (rpm_max - rpm_min) * i / max(rpm_steps - 1, 1)
            for i in range(rpm_steps)
        ]

        results = {mid: [] for mid in material_ids}

        for rpm in rpm_values:
            for mid in material_ids:
                try:
                    perf = self.calculate_performance_score(mid, rpm, load_n, temperature_c)
                    results[mid].append({
                        'rpm': rpm,
                        'friction_coefficient': perf['friction']['friction_coefficient_wet'],
                        'wear_rate_um_hour': perf['wear']['wear_rate_um_hour'],
                        'pv_value': perf['operating_conditions']['pv_value_mpa_ms'],
                        'overall_score': perf['scores']['overall_score'],
                    })
                except ValueError:
                    continue

        return {
            'rpm_range': {'min': rpm_min, 'max': rpm_max, 'steps': rpm_steps},
            'load_n': load_n,
            'temperature_c': temperature_c,
            'rpm_values': rpm_values,
            'material_curves': results,
        }


__all__ = ['MaterialPerformanceAnalyzer']
