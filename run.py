"""
Airtest++ 智能测试平台 - 启动入口
支持五种测试类型：airtest / api / perf / web_ui / cli_game
"""

import os
import sys
import json
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.config import Config
from core.api_tester import APITester
from core.perf_tester import PerfTester
from core.web_ui_tester import WebUITester
from core.cli_game_tester import CLIGameTester
from core.ai_helper import ai_generate_report
from utils.report_generator import ReportGenerator, TestResult
from utils.logger import setup_logging


def run_airtest_case(case_path: str, report: ReportGenerator = None):
    """执行 Airtest 用例"""
    print(f"[Airtest] 执行: {case_path}")
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("case", case_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        if hasattr(module, 'setup'):
            module.setup()

        start = __import__('time').time()
        for attr in dir(module):
            if attr.startswith('test_'):
                func = getattr(module, attr)
                if callable(func):
                    func()

        duration = __import__('time').time() - start
        if report:
            report.add_result(TestResult(name=os.path.basename(case_path), status="passed", duration=duration))
        return {"name": os.path.basename(case_path), "status": "passed", "duration": duration}

    except Exception as e:
        if report:
            report.add_result(TestResult(name=os.path.basename(case_path), status="failed", message=str(e)))
        return {"name": os.path.basename(case_path), "status": "failed", "message": str(e), "duration": 0}
    finally:
        if 'module' in dir() and hasattr(module, 'teardown'):
            try:
                module.teardown()
            except Exception:
                pass


def run_api_cases(case_path: str, report: ReportGenerator = None):
    """执行 API 接口测试"""
    print(f"[API] 执行: {case_path}")
    tester = APITester()
    results = tester.run_file(case_path)

    data = tester.generate_report_data()
    flat_results = []
    for r in results:
        flat_results.append({
            "name": r.name,
            "status": r.status,
            "duration": r.duration,
            "message": f"[{r.status_code}] {r.message}"
        })
        if report:
            report.add_result(TestResult(name=r.name, status=r.status, duration=r.duration, message=r.message))

    return flat_results


def run_perf_cases(case_path: str, report: ReportGenerator = None):
    """执行性能压测"""
    print(f"[Perf] 执行: {case_path}")
    tester = PerfTester()
    results = tester.run_file(case_path)

    flat_results = []
    for r in results:
        flat_results.append({
            "name": r.name,
            "status": r.status,
            "duration": r.duration,
            "message": f"TPS={r.tps} | P99={r.p99}ms | 错误率={r.error_rate}%"
        })
        if report:
            report.add_result(TestResult(name=r.name, status=r.status, duration=r.duration, message=r.message))

    return flat_results


def run_web_ui_cases(case_path: str, report: ReportGenerator = None):
    """执行 Web UI 测试"""
    print(f"[WebUI] 执行: {case_path}")
    tester = WebUITester()
    results = tester.run_file(case_path)

    flat_results = []
    for r in results:
        flat_results.append({
            "name": r.name,
            "status": r.status,
            "duration": r.duration,
            "message": f"{r.steps} steps | {r.message}"
        })
        if report:
            report.add_result(TestResult(name=r.name, status=r.status, duration=r.duration, message=r.message))

    return flat_results


def run_cli_game_cases(case_path: str, report: ReportGenerator = None):
    """执行 CLI 游戏测试（TCP + JSON 协议）"""
    print(f"[CLIGame] 执行: {case_path}")
    tester = CLIGameTester()
    results = tester.run_file(case_path)

    flat_results = []
    for r in results:
        flat_results.append({
            "name": r.name,
            "status": r.status,
            "duration": r.duration,
            "message": f"{r.steps_executed}/{r.total_steps} steps | {r.message}"
        })
        if report:
            report.add_result(TestResult(name=r.name, status=r.status, duration=r.duration, message=r.message))

    return flat_results


def run_by_type(test_type: str, case_path: str = None, batch: bool = False):
    """根据类型执行测试"""
    report = ReportGenerator()
    report.start_run()
    setup_logging()

    all_results = []

    if batch:
        # 批量执行某类型目录下的所有用例
        type_dir = os.path.join("cases", test_type)
        if not os.path.exists(type_dir):
            print(f"[Error] 目录不存在: {type_dir}")
            return
        files = [f for f in os.listdir(type_dir) if f.endswith((".yaml", ".yml", ".json"))]
        for f in sorted(files):
            path = os.path.join(type_dir, f)
            if test_type == "api":
                all_results.extend(run_api_cases(path, report))
            elif test_type == "perf":
                all_results.extend(run_perf_cases(path, report))
            elif test_type == "web_ui":
                all_results.extend(run_web_ui_cases(path, report))
            elif test_type == "cli_game":
                all_results.extend(run_cli_game_cases(path, report))
    else:
        if not case_path:
            print("[Error] 请指定用例文件路径")
            return
        if test_type == "airtest":
            all_results.append(run_airtest_case(case_path, report))
        elif test_type == "api":
            all_results.extend(run_api_cases(case_path, report))
        elif test_type == "perf":
            all_results.extend(run_perf_cases(case_path, report))
        elif test_type == "web_ui":
            all_results.extend(run_web_ui_cases(case_path, report))
        elif test_type == "cli_game":
            all_results.extend(run_cli_game_cases(case_path, report))

    report.end_run()
    report_path = report.generate()
    print(f"\n[Report] HTML 报告已生成: {report_path}")

    # AI 分析报告
    try:
        ai_report = ai_generate_report(all_results)
        ai_path = os.path.join("reports", f"ai_report_{__import__('datetime').datetime.now().strftime('%Y%m%d_%H%M%S')}.md")
        with open(ai_path, "w", encoding="utf-8") as f:
            f.write(ai_report)
        print(f"[AI] 分析报告已生成: {ai_path}")
    except Exception as e:
        print(f"[AI] 报告生成失败: {e}")

    return all_results


def main():
    parser = argparse.ArgumentParser(description="Airtest++ 智能测试平台")
    parser.add_argument("--type", choices=["airtest", "api", "perf", "web_ui", "cli_game"], default="airtest",
                        help="测试类型 (默认: airtest)")
    parser.add_argument("--case", "-c", help="单个用例文件路径")
    parser.add_argument("--batch", "-b", action="store_true", help="批量执行 cases/<type>/ 目录")
    parser.add_argument("--parallel", "-p", action="store_true", help="多设备并行 (仅 Airtest)")
    parser.add_argument("--config", help="指定配置文件路径")

    args = parser.parse_args()

    if args.config:
        Config.reload(args.config)

    if args.parallel and args.type == "airtest":
        from core.device_manager import DeviceManager
        dm = DeviceManager()
        dm.initialize()
        for dev in dm.devices:
            print(f"[Parallel] 设备: {dev}")
        return

    if args.batch or args.case:
        run_by_type(args.type, args.case, args.batch)
    else:
        print("""
Airtest++ 智能测试平台

用法示例:
  python run.py --type airtest --case cases/test_login.py
  python run.py --type api --case cases/api/demo_api_cases.yaml
  python run.py --type perf --batch
  python run.py --type web_ui --case cases/web_ui/demo_web_ui_cases.yaml
  python run.py --type cli_game --case cases/cli_game/demo_cli_game_cases.yaml

或直接用浏览器打开 ui/dashboard.html 使用可视化控制台
""")


if __name__ == "__main__":
    main()
