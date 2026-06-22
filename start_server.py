import os
import sys

os.environ['PYTHONPATH'] = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn

if __name__ == '__main__':
    try:
        from backend.main import app
        print("App loaded successfully")
        uvicorn.run(app, host='0.0.0.0', port=8000)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
