import os
import subprocess
import sys


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_step(description: str, cmd):
    print(f"\n=== {description} ===")
    if isinstance(cmd, list):
        result = subprocess.run(cmd, cwd=BASE_DIR)
    else:
        result = subprocess.run(cmd, shell=True, cwd=BASE_DIR)
    if result.returncode != 0:
        print(f"Step failed: {description}")
        sys.exit(result.returncode)


def main():
    run_step("Generate synthetic raw data", [sys.executable, "python/generate_data.py"])
    run_step("Clean data", [sys.executable, "python/clean_data.py"])
    run_step("Validate data", [sys.executable, "python/validate_data.py"])
    run_step("Feature engineering & churn segmentation", [sys.executable, "python/feature_engineering.py"])
    run_step("Export dashboard-ready datasets", [sys.executable, "python/export_dashboard_data.py"])
    run_step("Run hypothesis tests on churn drivers", [sys.executable, "python/hypothesis_testing.py"])

    print("\nPipeline complete.")


if __name__ == "__main__":
    main()

