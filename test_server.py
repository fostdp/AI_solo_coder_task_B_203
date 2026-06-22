import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print('Testing import...', flush=True)
try:
    from backend.main import app
    print('Import OK', flush=True)
    print('App title:', app.title, flush=True)
    print('Number of routes:', len(app.routes), flush=True)
    
    import uvicorn
    print('Starting server on port 8000...', flush=True)
    uvicorn.run(app, host='0.0.0.0', port=8000)
except Exception as e:
    print('Error:', e, flush=True)
    import traceback
    traceback.print_exc()
    sys.exit(1)
