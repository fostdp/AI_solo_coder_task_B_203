import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

output_file = open('test_results_full.txt', 'w', encoding='utf-8')
old_stdout = sys.stdout
old_stderr = sys.stderr
sys.stdout = output_file
sys.stderr = output_file

from test_v3_complete import FeatureTestSuite

if __name__ == '__main__':
    try:
        suite = FeatureTestSuite()
        success = suite.run_all_tests()
        output_file.close()
        sys.stdout = old_stdout
        sys.stderr = old_stderr
        print(f"测试完成，退出码: {0 if success else 1}")
        print(f"结果已写入 test_results_full.txt")
        sys.exit(0 if success else 1)
    except Exception as e:
        output_file.write(f"\nFatal error: {e}\n")
        import traceback
        output_file.write(traceback.format_exc())
        output_file.close()
        sys.stdout = old_stdout
        sys.stderr = old_stderr
        print(f"测试失败: {e}")
        sys.exit(1)
