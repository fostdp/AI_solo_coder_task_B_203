"""泥沙磨损分析模块
功能：
1. 泥沙含量对轴承磨损的影响分析
2. 基于Archard磨损方程的磨粒磨损计算
3. 不同泥沙浓度下的磨损速率预测
4. 磨损寿命估算
"""

import math
from typing import Dict, List, Optional, Tuple


class SedimentWearAnalyzer:
    def __init__(self, wear_config: Dict, materials_config: Dict):
        self.wear_cfg = wear_config
        self.materials = materials_config
        self.all_materials = {
            **materials_config.get('ancient_wood', {}),
            **materials_config.get('modern', {}),
        }
        sediment_cfg = wear_config.get('sediment', {})
        self.sediment_density = sediment_cfg.get('particle_density_kgm3', 2650)
        self.sediment_hardness = sediment_cfg.get('hardness_hb', 80)
        self.abrasive_factor_min = sediment_cfg.get('abrasive_factor_min', 1.0)
        self.abrasive_factor_max = sediment_cfg.get('abrasive_factor_max', 25.0)
        self.critical_concentration = sediment_cfg.get('critical_concentration_kgm3', 5.0)
        self.wear_thresholds = sediment_cfg.get('wear_mode_thresholds', {
            'mild': 0.5, 'moderate': 2.0, 'severe': 10.0, 'catastrophic': 50.0
        })

        self.calibration_factor = wear_config.get('calibration_factor', 1.0)
        self.calibration_exponent = sediment_cfg.get('calibration_exponent', 0.62)
        self.size_factor_exponent = sediment_cfg.get('size_factor_exponent', 0.38)
        self.hardness_ratio_exponent = sediment_cfg.get('hardness_ratio_exponent', 0.55)

        self.wear_modes = sediment_cfg.get('wear_modes', {})
        self.particle_size_effect = sediment_cfg.get('particle_size_effect', {
            'threshold_micron': 50.0,
            'below_threshold_exponent': 0.8,
            'above_threshold_exponent': 0.3
        })
        self.erosion_mechanism = sediment_cfg.get('erosion_mechanism', {
            'critical_impact_velocity_ms': 5.0,
            'ductile_erosion_exponent': 2.3,
            'brittle_erosion_exponent': 2.6,
            'transition_hardness_hb': 400
        })

    def _get_material(self, material_id: str) -> Dict:
        mat = self.all_materials.get(material_id)
        if not mat:
            raise ValueError(f'未知材料: {material_id}')
        return mat

    def _determine_wear_mode(self, concentration: float) -> Tuple[str, Dict]:
        modes = self.wear_modes
        if concentration <= 0:
            return 'normal', modes.get('normal', {})
        if concentration < modes.get('micro_abrasion', {}).get('threshold_concentration_kgm3', 0.1):
            return 'normal', modes.get('normal', {})
        elif concentration < modes.get('three_body_abrasion', {}).get('threshold_concentration_kgm3', 2.0):
            return 'micro_abrasion', modes.get('micro_abrasion', {})
        elif concentration < modes.get('impact_abrasion', {}).get('threshold_concentration_kgm3', 10.0):
            return 'three_body_abrasion', modes.get('three_body_abrasion', {})
        else:
            return 'impact_abrasion', modes.get('impact_abrasion', {})

    def _calculate_particle_size_factor(self, particle_size_um: float) -> float:
        size_cfg = self.particle_size_effect
        threshold = size_cfg.get('threshold_micron', 50.0)
        if particle_size_um <= threshold:
            exponent = size_cfg.get('below_threshold_exponent', 0.8)
            return (particle_size_um / threshold) ** exponent
        else:
            exponent = size_cfg.get('above_threshold_exponent', 0.3)
            return 1.0 + ((particle_size_um - threshold) / (1000.0 - threshold)) * exponent

    def _calculate_erosion_factor(self, rpm: float, material_hardness: float) -> float:
        R = 0.05
        omega = rpm * 2 * math.pi / 60.0
        v_impact = omega * R

        erosion_cfg = self.erosion_mechanism
        v_critical = erosion_cfg.get('critical_impact_velocity_ms', 5.0)
        transition_hardness = erosion_cfg.get('transition_hardness_hb', 400)

        if v_impact < v_critical:
            return 1.0

        if material_hardness >= transition_hardness:
            exponent = erosion_cfg.get('brittle_erosion_exponent', 2.6)
        else:
            exponent = erosion_cfg.get('ductile_erosion_exponent', 2.3)

        velocity_ratio = v_impact / v_critical
        return 1.0 + 0.5 * (velocity_ratio - 1.0) ** exponent

    def calculate_abrasive_factor(
        self,
        sediment_concentration_kgm3: float,
        material_hardness_hb: float,
        particle_size_um: float = 50.0,
        rpm: float = 30.0,
    ) -> float:
        if sediment_concentration_kgm3 <= 0:
            return 1.0

        hardness_ratio = self.sediment_hardness / max(material_hardness_hb, 1)
        hardness_factor = max(1.0, hardness_ratio) ** self.hardness_ratio_exponent

        conc_normalized = sediment_concentration_kgm3 / self.critical_concentration
        conc_factor = min(conc_normalized, 10.0) ** self.calibration_exponent

        size_factor = self._calculate_particle_size_factor(particle_size_um)

        erosion_factor = self._calculate_erosion_factor(rpm, material_hardness_hb)

        mode_key, mode_cfg = self._determine_wear_mode(sediment_concentration_kgm3)
        mode_multiplier = mode_cfg.get('wear_rate_multiplier', 1.0)

        base_factor = self.abrasive_factor_min + (self.abrasive_factor_max - self.abrasive_factor_min) * \
            min(conc_normalized / 5.0, 1.0) * hardness_factor

        final_factor = base_factor * conc_factor * size_factor * erosion_factor * mode_multiplier * \
            self.calibration_factor

        return max(self.abrasive_factor_min, min(final_factor, self.abrasive_factor_max))

    def calculate_wear_rate(
        self,
        material_id: str,
        rpm: float = 30.0,
        load_n: float = 1000.0,
        sediment_concentration_kgm3: float = 0.0,
        particle_size_um: float = 50.0,
        sliding_distance_m: float = 1.0,
    ) -> Dict:
        mat = self._get_material(material_id)

        if rpm <= 0:
            raise ValueError(f'转速必须为正数，当前值: {rpm}')
        if load_n <= 0:
            raise ValueError(f'载荷必须为正数，当前值: {load_n}')
        if sediment_concentration_kgm3 < 0:
            raise ValueError(f'泥沙浓度不能为负数，当前值: {sediment_concentration_kgm3}')
        if particle_size_um <= 0:
            raise ValueError(f'颗粒尺寸必须为正数，当前值: {particle_size_um}')
        if sliding_distance_m <= 0:
            raise ValueError(f'滑动距离必须为正数，当前值: {sliding_distance_m}')

        R = 0.05
        omega = rpm * 2 * math.pi / 60.0
        v_slide = omega * R

        K_base = mat.get('wear_coefficient', 1e-8)
        hardness_hb = mat.get('hardness_hb', 50)

        wear_mode_key, mode_cfg = self._determine_wear_mode(sediment_concentration_kgm3)
        wear_mode_name = mode_cfg.get('name', wear_mode_key)

        if sediment_concentration_kgm3 <= 0:
            wear_volume = K_base * load_n * sliding_distance_m
            abrasive_factor = 1.0
        else:
            abrasive_factor = self.calculate_abrasive_factor(
                sediment_concentration_kgm3,
                hardness_hb,
                particle_size_um,
                rpm,
            )
            K_total = K_base * abrasive_factor
            wear_volume = K_total * load_n * sliding_distance_m

        wear_rate_per_hour = wear_volume * 3600 / sliding_distance_m * v_slide * 1e6

        if wear_rate_per_hour < self.wear_thresholds.get('mild', 0.5):
            severity_mode = 'mild'
        elif wear_rate_per_hour < self.wear_thresholds.get('moderate', 2.0):
            severity_mode = 'moderate'
        elif wear_rate_per_hour < self.wear_thresholds.get('severe', 10.0):
            severity_mode = 'severe'
        else:
            severity_mode = 'catastrophic'

        wear_depth_m = wear_volume / (2 * math.pi * R * 0.2)
        wear_depth_um = wear_depth_m * 1e6

        wear_rate_um_per_hour = wear_depth_um * v_slide / sliding_distance_m * 3600

        hardness_ratio = self.sediment_hardness / max(hardness_hb, 1)
        baseline_wear = self.calculate_abrasive_factor(
            self.wear_cfg.get('reference_conditions', {}).get('sediment_concentration_kgm3', 5.0),
            hardness_hb,
            self.wear_cfg.get('reference_conditions', {}).get('particle_size_um', 50.0),
            self.wear_cfg.get('reference_conditions', {}).get('rpm', 30),
        ) if sediment_concentration_kgm3 > 0 else 1.0

        baseline_ratio = abrasive_factor / baseline_wear if baseline_wear > 0 else 1.0

        return {
            'material_id': material_id,
            'material_name': mat['name'],
            'material_hardness_hb': hardness_hb,
            'operating_conditions': {
                'rpm': rpm,
                'load_n': load_n,
                'sliding_speed_ms': v_slide,
                'sediment_concentration_kgm3': sediment_concentration_kgm3,
                'particle_size_um': particle_size_um,
            },
            'wear': {
                'wear_volume_m3': wear_volume,
                'wear_depth_um': wear_depth_um,
                'wear_rate_um_hour': wear_rate_um_per_hour,
                'wear_volume_rate_m3_s': wear_volume * v_slide / sliding_distance_m,
                'calibration_applied': True,
                'calibration_factor': self.calibration_factor,
            },
            'abrasive': {
                'abrasive_factor': abrasive_factor,
                'sediment_hardness_hb': self.sediment_hardness,
                'hardness_ratio': hardness_ratio,
                'wear_mode': wear_mode_name,
                'wear_mode_key': wear_mode_key,
                'severity_mode': severity_mode,
                'size_factor': self._calculate_particle_size_factor(particle_size_um),
                'erosion_factor': self._calculate_erosion_factor(rpm, hardness_hb),
                'wear_rate_multiplier': mode_cfg.get('wear_rate_multiplier', 1.0),
            },
            'baseline_comparison': {
                'reference_concentration_kgm3': self.wear_cfg.get('reference_conditions', {}).get('sediment_concentration_kgm3', 5.0),
                'baseline_abrasive_factor': baseline_wear,
                'wear_increase_ratio': baseline_ratio,
            },
        }

    def sediment_sweep_analysis(
        self,
        material_id: str,
        rpm: float = 30.0,
        load_n: float = 1000.0,
        conc_min: float = 0.0,
        conc_max: float = 50.0,
        conc_steps: int = 20,
        particle_size_um: float = 50.0,
    ) -> Dict:
        concentrations = [
            conc_min + (conc_max - conc_min) * i / max(conc_steps - 1, 1)
            for i in range(conc_steps)
        ]

        results = []
        for conc in concentrations:
            wear = self.calculate_wear_rate(
                material_id, rpm, load_n, conc, particle_size_um,
            )
            results.append({
                'sediment_concentration_kgm3': conc,
                'wear_rate_um_hour': wear['wear']['wear_rate_um_hour'],
                'abrasive_factor': wear['abrasive']['abrasive_factor'],
                'wear_mode': wear['abrasive']['wear_mode'],
                'wear_increase_ratio': wear['baseline_comparison']['wear_increase_ratio'],
            })

        return {
            'material_id': material_id,
            'material_name': self._get_material(material_id)['name'],
            'operating_conditions': {
                'rpm': rpm,
                'load_n': load_n,
                'particle_size_um': particle_size_um,
            },
            'concentration_range': {'min': conc_min, 'max': conc_max, 'steps': conc_steps},
            'concentration_values': concentrations,
            'wear_curve': results,
            'critical_concentration': self.critical_concentration,
            'wear_thresholds': self.wear_thresholds,
        }

    def compare_sediment_wear(
        self,
        material_ids: List[str],
        rpm: float = 30.0,
        load_n: float = 1000.0,
        sediment_concentration_kgm3: float = 5.0,
        particle_size_um: float = 50.0,
    ) -> Dict:
        results = []
        for mid in material_ids:
            try:
                wear = self.calculate_wear_rate(
                    mid, rpm, load_n, sediment_concentration_kgm3, particle_size_um,
                )
                results.append(wear)
            except ValueError:
                continue

        results.sort(key=lambda x: x['wear']['wear_rate_um_hour'])

        best = results[0] if results else None
        worst = results[-1] if results else None

        return {
            'operating_conditions': {
                'rpm': rpm,
                'load_n': load_n,
                'sediment_concentration_kgm3': sediment_concentration_kgm3,
                'particle_size_um': particle_size_um,
            },
            'materials_analyzed': len(results),
            'ranked_results': results,
            'best_material': {
                'material_id': best['material_id'],
                'name': best['material_name'],
                'wear_rate_um_hour': best['wear']['wear_rate_um_hour'],
            } if best else None,
            'worst_material': {
                'material_id': worst['material_id'],
                'name': worst['material_name'],
                'wear_rate_um_hour': worst['wear']['wear_rate_um_hour'],
            } if worst else None,
            'wear_rate_ratio_best_to_worst': (
                best['wear']['wear_rate_um_hour'] / worst['wear']['wear_rate_um_hour']
                if best and worst and worst['wear']['wear_rate_um_hour'] > 0 else 0
            ),
        }

    def estimate_service_life(
        self,
        material_id: str,
        initial_clearance_micron: float = 100.0,
        max_allowable_clearance_micron: float = 200.0,
        rpm: float = 30.0,
        load_n: float = 1000.0,
        sediment_concentration_kgm3: float = 0.0,
        particle_size_um: float = 50.0,
        daily_operation_hours: float = 8.0,
    ) -> Dict:
        if initial_clearance_micron < 0:
            raise ValueError(f'初始间隙不能为负数，当前值: {initial_clearance_micron}')
        if max_allowable_clearance_micron < 0:
            raise ValueError(f'最大允许间隙不能为负数，当前值: {max_allowable_clearance_micron}')
        if daily_operation_hours < 0:
            raise ValueError(f'日运行时间不能为负数，当前值: {daily_operation_hours}')

        wear = self.calculate_wear_rate(
            material_id, rpm, load_n, sediment_concentration_kgm3, particle_size_um,
        )

        wear_rate = wear['wear']['wear_rate_um_hour']

        allowable_wear_um = max_allowable_clearance_micron - initial_clearance_micron
        total_wear_um = max(0, allowable_wear_um)

        if wear_rate <= 0 or total_wear_um <= 0:
            life_hours = float('inf') if wear_rate <= 0 and total_wear_um > 0 else 0.0
            life_days = float('inf') if wear_rate <= 0 and total_wear_um > 0 else 0.0
            life_years = float('inf') if wear_rate <= 0 and total_wear_um > 0 else 0.0
        elif daily_operation_hours <= 0:
            life_hours = total_wear_um / wear_rate
            life_days = float('inf')
            life_years = float('inf')
        else:
            life_hours = total_wear_um / wear_rate
            life_days = life_hours / daily_operation_hours
            life_years = life_days / 365.0

        return {
            'material_id': material_id,
            'material_name': wear['material_name'],
            'initial_clearance_micron': initial_clearance_micron,
            'max_allowable_clearance_micron': max_allowable_clearance_micron,
            'allowable_wear_micron': allowable_wear_um,
            'operating_conditions': {
                'rpm': rpm,
                'load_n': load_n,
                'sediment_concentration_kgm3': sediment_concentration_kgm3,
                'particle_size_um': particle_size_um,
                'daily_operation_hours': daily_operation_hours,
            },
            'wear_rate_um_hour': wear_rate,
            'wear_mode': wear['abrasive']['wear_mode'],
            'estimated_service_life': {
                'hours': life_hours,
                'days': life_days,
                'years': life_years,
            },
            'recommendation': self._get_life_recommendation(life_years, wear['abrasive']['wear_mode']),
        }

    def _get_life_recommendation(self, life_years: float, wear_mode: str) -> List[str]:
        recs = []
        if life_years < 1:
            recs.append('磨损严重，建议频繁检修或更换轴承材料')
        elif life_years < 5:
            recs.append('磨损较快，建议定期检查和维护')
        elif life_years < 10:
            recs.append('磨损适中，年度检修即可')
        else:
            recs.append('磨损缓慢，使用寿命长')

        if 'abrasion' in wear_mode and wear_mode != 'mild_abrasion':
            recs.append('泥沙磨损显著，建议增加过滤装置')
            recs.append('考虑使用硬度更高的轴承材料')
        if wear_mode == 'severe_abrasion' or wear_mode == 'catastrophic_abrasion':
            recs.append('警告：严重磨粒磨损，轴承寿命将大幅缩短')
            recs.append('建议安装旋流沉淀或过滤设备净化水质')

        return recs

    def multi_material_life_comparison(
        self,
        material_ids: List[str],
        sediment_concentration_kgm3: float = 5.0,
        rpm: float = 30.0,
        load_n: float = 1000.0,
        initial_clearance_micron: float = 100.0,
        max_allowable_clearance_micron: float = 200.0,
    ) -> Dict:
        results = []
        for mid in material_ids:
            try:
                life = self.estimate_service_life(
                    mid, initial_clearance_micron, max_allowable_clearance_micron,
                    rpm, load_n, sediment_concentration_kgm3,
                )
                results.append(life)
            except ValueError:
                continue

        results.sort(key=lambda x: x['estimated_service_life']['years'], reverse=True)

        return {
            'operating_conditions': {
                'rpm': rpm,
                'load_n': load_n,
                'sediment_concentration_kgm3': sediment_concentration_kgm3,
                'initial_clearance_micron': initial_clearance_micron,
                'max_allowable_clearance_micron': max_allowable_clearance_micron,
            },
            'ranked_results': results,
            'best_life_material': {
                'material_id': results[0]['material_id'],
                'name': results[0]['material_name'],
                'life_years': results[0]['estimated_service_life']['years'],
            } if results else None,
        }


__all__ = ['SedimentWearAnalyzer']
