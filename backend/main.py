"""
古代筒车轴承水润滑流场仿真与摩擦功耗分析系统 - FastAPI编排层
职责: 对外暴露REST+WebSocket API，内部通过消息总线协调DTU/Flow/Friction/Alarm四服务。
"""
import asyncio
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from .config import get_bearing_config, get_nested, reload_all
from .database import InfluxDBClientWrapper
from .messaging import MessageBus
from .models.bearing import (
    Alert,
    BearingData,
    BearingDataReceived,
    BearingInfo,
    HistoryQuery,
    SimulationRequest,
    SimulationResponse,
)
from .simulation import MaterialPerformanceAnalyzer, SedimentWearAnalyzer
from .services import (
    AlarmWebSocketService,
    DTUReceiver,
    FlowSimulator,
    FrictionAnalyzerService,
)

logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO'),
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
)
log = logging.getLogger(__name__)

app = FastAPI(
    title='Ancient Water Wheel Bearing Water Lubrication Simulation',
    description='宋代筒车水润滑轴承流场仿真与摩擦功耗分析系统 v3.0',
    version='3.0.0',
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)
# 前端静态资源 Gzip 压缩（阈值 512 字节，压缩级别 6）
app.add_middleware(GZipMiddleware, minimum_size=512, compresslevel=6)

# ---------- 依赖初始化 ----------
bus = MessageBus.instance()
db = InfluxDBClientWrapper()
dtu = DTUReceiver(bus=bus, db=db)
flow_sim = FlowSimulator(bus=bus)
friction_svc = FrictionAnalyzerService(bus=bus)
alarm_svc = AlarmWebSocketService(bus=bus)

# ---------- 新材料对比与磨损分析服务 ----------
materials_cfg = get_nested(get_bearing_config(), 'materials', {})
wear_cfg = get_nested(get_bearing_config(), 'wear_analysis', {})
material_analyzer = MaterialPerformanceAnalyzer(materials_cfg)
wear_analyzer = SedimentWearAnalyzer(wear_cfg, materials_cfg)

KNOWN_BEARINGS_CFG = get_nested(get_bearing_config(), 'known_bearings', [])
KNOWN_BEARINGS = {b['id']: b for b in KNOWN_BEARINGS_CFG}

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frontend')
if os.path.isdir(FRONTEND_DIR):
    app.mount('/static', StaticFiles(directory=FRONTEND_DIR), name='static')


# ---------- 首页 ----------
@app.get('/', response_class=HTMLResponse, tags=['UI'])
async def root():
    index_path = os.path.join(FRONTEND_DIR, 'index.html')
    if os.path.isfile(index_path):
        with open(index_path, 'r', encoding='utf-8') as f:
            return f.read()
    return HTMLResponse('<h1>轴承水润滑仿真系统 v3.0</h1><p>前端文件未部署。</p>')


@app.get('/api/health', tags=['System'])
async def health():
    return {
        'status': 'ok',
        'version': '3.0.0',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'message_bus': bus.mode,
        'influxdb': db.client is not None,
        'connections_ws': alarm_svc.manager.connection_count,
    }


@app.post('/api/config/reload', tags=['System'])
async def reload_config():
    reload_all()
    return {'status': 'reloaded'}


# ---------- 轴承元数据 ----------
@app.get('/api/bearings', response_model=List[BearingInfo], tags=['Bearing'])
async def list_bearings():
    out = []
    known = {b['id']: b for b in KNOWN_BEARINGS_CFG}
    for bid in dtu.list_recent_ids():
        known.setdefault(bid, {'id': bid, 'name': bid, 'location': 'unknown'})
    for bid, info in known.items():
        out.append(BearingInfo(
            id=info['id'],
            name=info.get('name', info['id']),
            location=info.get('location', ''),
            description=info.get('description', ''),
        ))
    return out


# ---------- 数据接收 (DTU) ----------
@app.post('/api/bearing/{bearing_id}/data', response_model=BearingDataReceived, tags=['DTU'])
async def receive_bearing_data(bearing_id: str, data: BearingData):
    try:
        payload = data.model_dump()
        payload.pop('bearing_id', None)
        return dtu.receive(bearing_id, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get('/api/bearing/{bearing_id}/latest', tags=['DTU'])
async def get_latest_data(bearing_id: str):
    cached = dtu.get_latest(bearing_id)
    if cached:
        return cached
    rows = db.query_bearing_data(bearing_id, limit=1)
    if not rows:
        raise HTTPException(status_code=404, detail=f'轴承 {bearing_id} 无数据')
    point = rows[0]
    return point


@app.post('/api/bearing/{bearing_id}/history', tags=['DTU'])
async def get_history(bearing_id: str, query: HistoryQuery):
    try:
        rows = db.query_bearing_data(
            bearing_id,
            start_time=query.start_time,
            end_time=query.end_time,
            limit=query.limit,
            fields=query.fields,
        )
    except Exception as e:
        log.exception('历史查询失败: %s', e)
        raise HTTPException(status_code=500, detail=str(e))
    return {'bearing_id': bearing_id, 'count': len(rows), 'data': rows}


@app.get('/api/bearing/{bearing_id}/stats', tags=['DTU'])
async def get_stats(bearing_id: str, hours: int = 24):
    rows = db.query_bearing_data(bearing_id, limit=10000)
    if not rows:
        raise HTTPException(status_code=404, detail=f'轴承 {bearing_id} 无数据')
    fields = ['rpm', 'water_pressure', 'friction_coefficient',
              'water_temperature', 'power_loss_watts']
    stats = {'bearing_id': bearing_id, 'hours': hours, 'count': len(rows)}
    for f in fields:
        vals = [r.get(f) for r in rows if isinstance(r.get(f), (int, float))]
        if not vals:
            continue
        stats[f] = {
            'min': min(vals), 'max': max(vals),
            'avg': sum(vals) / len(vals), 'last': vals[-1],
        }
    return stats


# ---------- 仿真计算 (Flow + Friction) ----------
@app.post('/api/simulation/calculate', response_model=SimulationResponse, tags=['Simulation'])
async def calculate_simulation(req: SimulationRequest):
    # 1. 直接调用流场仿真（非消息驱动，以降低延迟）
    flow = flow_sim.compute(
        rpm=req.rpm,
        eccentricity_ratio=req.eccentricity_ratio,
        temperature=req.temperature,
        viscosity_model=req.viscosity_model,
    )
    flow['bearing_id'] = req.bearing_id

    # 2. 摩擦功耗分析
    friction = friction_svc.compute_from_flow(
        flow,
        load_n=req.load_n if req.load_n else None,
        viscosity_model=req.viscosity_model,
    )
    friction['bearing_id'] = req.bearing_id

    # 3. 告警评估
    alerts = alarm_svc.evaluate(req.bearing_id or 'adhoc', flow, friction)
    alarm_svc.push_alerts(alerts)

    # 4. 发布到总线（供其他订阅者消费）
    bus.publish('flow_result', flow)
    bus.publish('friction_result', friction)

    return SimulationResponse(
        bearing_id=req.bearing_id,
        rpm=req.rpm,
        load_capacity=flow['load_capacity_n'],
        attitude_angle_rad=flow['attitude_angle_rad'],
        pressure_distribution=flow['pressure_distribution_pa'],
        film_thickness=flow['film_thickness_m'],
        max_pressure_pa=flow['max_pressure_pa'],
        min_film_thickness_m=flow['min_film_thickness_m'],
        friction_coefficient=friction['friction_coefficient'],
        friction_torque_nm=friction['friction_torque_nm'],
        power_loss_watts=friction['power_loss_watts'],
        flow_rate_m3s=friction['flow_rate_m3s'],
        cavitation_area_fraction=flow['cavitation_area_fraction'],
        vapor_fraction_max=flow['max_vapor_fraction'],
        temperature_inlet_k=friction['inlet_temperature_k'],
        temperature_outlet_k=friction['outlet_temperature_k'],
        film_rupture_risk=flow['film_rupture_risk'],
        film_status=flow['film_status'],
        power_status=friction['power_status'],
        alerts_generated=len(alerts),
        solver_converged=flow['solver_converged'],
        solver_iterations=flow['solver_iterations'],
    )


@app.get('/api/simulation/{bearing_id}/last', tags=['Simulation'])
async def get_last_simulation(bearing_id: str):
    flow = flow_sim.get_last_result(bearing_id)
    friction = friction_svc.get_last_result(bearing_id)
    if not flow and not friction:
        raise HTTPException(status_code=404, detail=f'轴承 {bearing_id} 无仿真记录')
    return {'flow': flow, 'friction': friction}


# ---------- 告警 ----------
@app.get('/api/alerts', response_model=List[Alert], tags=['Alert'])
async def list_alerts(bearing_id: Optional[str] = None, limit: int = 50):
    raw = alarm_svc.get_history(limit=limit, bearing_id=bearing_id)
    out = []
    for r in raw:
        try:
            out.append(Alert(**r))
        except Exception:
            out.append(Alert(
                bearing_id=r.get('bearing_id', ''),
                type=r.get('type', 'unknown'),
                severity=r.get('severity', 'info'),
                message=r.get('message', ''),
                value=r.get('value'),
                timestamp=r.get('timestamp') or datetime.now(timezone.utc),
            ))
    return out


# ---------- 材料性能对比 ----------
@app.get('/api/materials', tags=['Materials'])
async def list_materials(category: Optional[str] = None):
    materials = material_analyzer.list_materials(category)
    return {
        'category': category or 'all',
        'count': len(materials),
        'materials': [
            {
                'id': mid,
                'name': m['name'],
                'scientific_name': m['scientific_name'],
                'category': 'ancient' if mid in material_analyzer.ancient_wood else 'modern',
                'historical_period': m.get('historical_period', ''),
                'description': m.get('description', ''),
            }
            for mid, m in materials.items()
        ],
    }


@app.get('/api/materials/{material_id}', tags=['Materials'])
async def get_material_detail(material_id: str):
    mat = material_analyzer.get_material(material_id)
    if not mat:
        raise HTTPException(status_code=404, detail=f'材料 {material_id} 不存在')
    return mat


@app.get('/api/materials/{material_id}/performance', tags=['Materials'])
async def get_material_performance(
    material_id: str,
    rpm: float = 30.0,
    load_n: float = 1000.0,
    temperature_c: float = 20.0,
):
    try:
        result = material_analyzer.calculate_performance_score(
            material_id, rpm, load_n, temperature_c,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post('/api/materials/compare', tags=['Materials'])
async def compare_materials(payload: dict):
    material_ids = payload.get('material_ids', [])
    if not material_ids:
        raise HTTPException(status_code=400, detail='请选择至少一种材料')
    rpm = payload.get('rpm', 30.0)
    load_n = payload.get('load_n', 1000.0)
    temperature_c = payload.get('temperature_c', 20.0)
    return material_analyzer.compare_materials(material_ids, rpm, load_n, temperature_c)


@app.get('/api/materials/{material_id}/rpm_sweep', tags=['Materials'])
async def material_rpm_sweep(
    material_id: str,
    rpm_min: float = 5.0,
    rpm_max: float = 100.0,
    rpm_steps: int = 20,
    load_n: float = 1000.0,
    temperature_c: float = 20.0,
):
    try:
        return material_analyzer.rpm_sweep_analysis(
            [material_id], rpm_min, rpm_max, rpm_steps, load_n, temperature_c,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ---------- 跨时代对比 ----------
@app.get('/api/comparison/cross_era', tags=['Comparison'])
async def cross_era_comparison(
    rpm: float = 30.0,
    load_n: float = 1000.0,
    temperature_c: float = 20.0,
):
    return material_analyzer.cross_era_comparison(rpm, load_n, temperature_c)


# ---------- 泥沙磨损分析 ----------
@app.get('/api/wear/sediment/{material_id}', tags=['Wear'])
async def sediment_wear_analysis(
    material_id: str,
    rpm: float = 30.0,
    load_n: float = 1000.0,
    sediment_concentration_kgm3: float = 5.0,
    particle_size_um: float = 50.0,
):
    try:
        return wear_analyzer.calculate_wear_rate(
            material_id, rpm, load_n, sediment_concentration_kgm3, particle_size_um,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get('/api/wear/sediment_sweep/{material_id}', tags=['Wear'])
async def sediment_sweep_analysis(
    material_id: str,
    rpm: float = 30.0,
    load_n: float = 1000.0,
    conc_min: float = 0.0,
    conc_max: float = 50.0,
    conc_steps: int = 20,
    particle_size_um: float = 50.0,
):
    try:
        return wear_analyzer.sediment_sweep_analysis(
            material_id, rpm, load_n, conc_min, conc_max, conc_steps, particle_size_um,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post('/api/wear/compare_sediment', tags=['Wear'])
async def compare_sediment_wear(payload: dict):
    material_ids = payload.get('material_ids', [])
    if not material_ids:
        raise HTTPException(status_code=400, detail='请选择至少一种材料')
    rpm = payload.get('rpm', 30.0)
    load_n = payload.get('load_n', 1000.0)
    sediment_concentration = payload.get('sediment_concentration_kgm3', 5.0)
    particle_size = payload.get('particle_size_um', 50.0)
    return wear_analyzer.compare_sediment_wear(
        material_ids, rpm, load_n, sediment_concentration, particle_size,
    )


@app.get('/api/wear/service_life/{material_id}', tags=['Wear'])
async def estimate_service_life(
    material_id: str,
    initial_clearance_micron: float = 100.0,
    max_allowable_clearance_micron: float = 200.0,
    rpm: float = 30.0,
    load_n: float = 1000.0,
    sediment_concentration_kgm3: float = 0.0,
    particle_size_um: float = 50.0,
    daily_operation_hours: float = 8.0,
):
    try:
        return wear_analyzer.estimate_service_life(
            material_id, initial_clearance_micron, max_allowable_clearance_micron,
            rpm, load_n, sediment_concentration_kgm3, particle_size_um,
            daily_operation_hours,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post('/api/wear/life_comparison', tags=['Wear'])
async def multi_material_life_comparison(payload: dict):
    material_ids = payload.get('material_ids', [])
    if not material_ids:
        raise HTTPException(status_code=400, detail='请选择至少一种材料')
    sediment_concentration = payload.get('sediment_concentration_kgm3', 5.0)
    rpm = payload.get('rpm', 30.0)
    load_n = payload.get('load_n', 1000.0)
    initial_clearance = payload.get('initial_clearance_micron', 100.0)
    max_clearance = payload.get('max_allowable_clearance_micron', 200.0)
    return wear_analyzer.multi_material_life_comparison(
        material_ids, sediment_concentration, rpm, load_n,
        initial_clearance, max_clearance,
    )


# ---------- 公众虚拟体验 ----------
@app.get('/api/virtual_experience/film_formation', tags=['VirtualExperience'])
async def virtual_film_formation(
    rpm: float = 30.0,
    eccentricity_ratio: float = 0.3,
    temperature_c: float = 20.0,
    viscosity_model: str = 'andrade',
):
    if rpm <= 0:
        raise HTTPException(status_code=400, detail=f'转速必须为正数，当前值: {rpm}')
    if eccentricity_ratio < 0 or eccentricity_ratio > 1:
        raise HTTPException(status_code=400, detail=f'偏心率必须在0-1之间，当前值: {eccentricity_ratio}')
    if viscosity_model not in ['andrade', 'power_law', 'exponential']:
        raise HTTPException(status_code=400, detail=f'无效粘度模型: {viscosity_model}，可选值: andrade, power_law, exponential')

    T = temperature_c + 273.15
    flow = flow_sim.compute(
        rpm=rpm,
        eccentricity_ratio=eccentricity_ratio,
        temperature=T,
        viscosity_model=viscosity_model,
    )

    friction = friction_svc.compute_from_flow(
        flow, load_n=None, viscosity_model=viscosity_model,
    )

    film_thicknesses = flow['film_thickness_m']
    h_min = flow['min_film_thickness_m']
    h_avg = sum(film_thicknesses) / len(film_thicknesses) if film_thicknesses else 0
    pressure_dist = flow['pressure_distribution_pa']
    p_max = flow['max_pressure_pa']

    if h_min > 0 and flow.get('effective_viscosity'):
        lambda_val = h_min / (flow.get('effective_viscosity', 1e-3) * 1e6)
    else:
        lambda_val = 1.0

    if lambda_val > 3:
        regime = 'full_film'
        regime_name = '完全流体动压润滑'
        quality = 95
    elif lambda_val > 1.5:
        regime = 'mixed_film'
        regime_name = '混合润滑'
        quality = 75
    elif lambda_val > 0.5:
        regime = 'boundary_mixed'
        regime_name = '边界-混合润滑过渡'
        quality = 50
    else:
        regime = 'boundary'
        regime_name = '边界润滑'
        quality = 30

    quality = min(100, max(0, quality + flow.get('cavitation_area_fraction', 0) * -50))

    return {
        'rpm': rpm,
        'eccentricity_ratio': eccentricity_ratio,
        'temperature_c': temperature_c,
        'film': {
            'min_thickness_micron': h_min * 1e6,
            'avg_thickness_micron': h_avg * 1e6,
            'thickness_distribution_micron': [h * 1e6 for h in film_thicknesses],
            'status': flow.get('film_status', 'unknown'),
            'rupture_risk': flow.get('film_rupture_risk', 0),
        },
        'pressure': {
            'max_pressure_kpa': p_max / 1000,
            'distribution_pa': pressure_dist,
            'load_capacity_n': flow.get('load_capacity_n', 0),
        },
        'cavitation': {
            'area_fraction': flow.get('cavitation_area_fraction', 0),
            'max_vapor_fraction': flow.get('max_vapor_fraction', 0),
        },
        'friction': {
            'friction_coefficient': friction.get('friction_coefficient', 0),
            'power_loss_mw': friction.get('power_loss_watts', 0) * 1000,
        },
        'lubrication_regime': {
            'regime': regime,
            'name': regime_name,
            'quality_score': quality,
            'lambda_ratio': lambda_val,
            'description': _get_regime_description(regime),
        },
        'solver': {
            'converged': flow.get('solver_converged', False),
            'iterations': flow.get('solver_iterations', 0),
        },
    }


def _get_regime_description(regime: str) -> str:
    descriptions = {
        'full_film': '轴与轴承表面完全被水膜隔开，摩擦阻力小，磨损极低，是最理想的润滑状态。',
        'mixed_film': '部分区域形成流体膜，部分区域仍有接触，润滑效果较好，适合中等载荷工况。',
        'boundary_mixed': '处于边界润滑向混合润滑过渡阶段，水膜较薄，需注意磨损和发热。',
        'boundary': '主要依靠边界润滑，表面直接接触较多，摩擦和磨损较大，应控制载荷和转速。',
    }
    return descriptions.get(regime, '')


# ---------- WebSocket ----------
@app.websocket('/ws')
async def websocket_endpoint(websocket: WebSocket):
    client_id = str(uuid.uuid4())
    await alarm_svc.manager.connect(websocket, client_id)
    try:
        await websocket.send_json({
            'type': 'welcome', 'client_id': client_id,
            'server_time': datetime.now(timezone.utc).isoformat(),
        })
        for bid in dtu.list_recent_ids():
            cached = dtu.get_latest(bid)
            if cached:
                await websocket.send_json({'type': 'bearing_data', 'data': cached})
        for a in alarm_svc.get_history(limit=10):
            await websocket.send_json({'type': 'alert', 'data': a})

        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_json(), timeout=30)
                if data.get('type') == 'ping':
                    await websocket.send_json({'type': 'pong', 'ts': datetime.now(timezone.utc).isoformat()})
            except asyncio.TimeoutError:
                await websocket.send_json({'type': 'ping', 'ts': datetime.now(timezone.utc).isoformat()})
            except WebSocketDisconnect:
                break
    except WebSocketDisconnect:
        pass
    finally:
        alarm_svc.manager.disconnect(client_id)


@app.on_event('shutdown')
async def _on_shutdown():
    bus.close()
    db.close()
