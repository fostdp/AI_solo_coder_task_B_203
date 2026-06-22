import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

log_file = open('debug_import.log', 'w')

def log(msg):
    print(msg, flush=True)
    log_file.write(msg + '\n')
    log_file.flush()

log('Step 1: Starting import test')

try:
    log('Step 2: Importing config...')
    from backend.config import get_bearing_config, get_nested
    log('Step 2: OK - config imported')
except Exception as e:
    log(f'Step 2: FAILED - {e}')
    import traceback
    log(traceback.format_exc())
    sys.exit(1)

try:
    log('Step 3: Importing database...')
    from backend.database import InfluxDBClientWrapper
    log('Step 3: OK - database imported')
except Exception as e:
    log(f'Step 3: FAILED - {e}')
    import traceback
    log(traceback.format_exc())
    sys.exit(1)

try:
    log('Step 4: Importing messaging...')
    from backend.messaging import MessageBus
    log('Step 4: OK - messaging imported')
except Exception as e:
    log(f'Step 4: FAILED - {e}')
    import traceback
    log(traceback.format_exc())
    sys.exit(1)

try:
    log('Step 5: Importing simulation modules...')
    from backend.simulation import MaterialPerformanceAnalyzer, SedimentWearAnalyzer
    log('Step 5: OK - simulation modules imported')
except Exception as e:
    log(f'Step 5: FAILED - {e}')
    import traceback
    log(traceback.format_exc())
    sys.exit(1)

try:
    log('Step 6: Importing services...')
    from backend.services import (
        AlarmWebSocketService,
        DTUReceiver,
        FlowSimulator,
        FrictionAnalyzerService,
    )
    log('Step 6: OK - services imported')
except Exception as e:
    log(f'Step 6: FAILED - {e}')
    import traceback
    log(traceback.format_exc())
    sys.exit(1)

try:
    log('Step 7: Importing main app...')
    from backend.main import app
    log('Step 7: OK - main app imported')
    log(f'App title: {app.title}')
    log(f'Number of routes: {len(app.routes)}')
    
    material_routes = [r.path for r in app.routes if hasattr(r, 'path') and '/api/materials' in r.path]
    wear_routes = [r.path for r in app.routes if hasattr(r, 'path') and '/api/wear' in r.path]
    cross_routes = [r.path for r in app.routes if hasattr(r, 'path') and '/api/comparison' in r.path]
    exp_routes = [r.path for r in app.routes if hasattr(r, 'path') and '/api/virtual_experience' in r.path]
    
    log(f'Material routes: {len(material_routes)}')
    log(f'Wear routes: {len(wear_routes)}')
    log(f'Cross-era routes: {len(cross_routes)}')
    log(f'Virtual experience routes: {len(exp_routes)}')
    log(f'Total new routes: {len(material_routes) + len(wear_routes) + len(cross_routes) + len(exp_routes)}')
    
except Exception as e:
    log(f'Step 7: FAILED - {e}')
    import traceback
    log(traceback.format_exc())
    sys.exit(1)

log('All imports successful!')
log_file.close()
