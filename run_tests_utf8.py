import sys
import io
import os

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from test_v3_complete import FeatureTestSuite

if __name__ == '__main__':
    suite = FeatureTestSuite()
    success = suite.run_all_tests()
    sys.exit(0 if success else 1)
