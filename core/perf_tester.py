"""
性能/压力测试模块
集成 Locust 压测引擎，支持配置并发用户数、持续时间和接口压测场景
自动采集 TPS、响应时间、错误率、P50/P90/P99 等关键性能指标
"""

import os
import json
import time
import yaml
import threading
from typing import Dict, List, Any
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class PerfResult:
    """单个压测场景结果"""
    name: str
    status: str = "pending"
    duration: float = 0.0
    total_requests: int = 0
    failed_requests: int = 0
    tps: float = 0.0
    avg_response: float = 0.0
    min_response: float = 0.0
    max_response: float = 0.0
    p50: float = 0.0
    p90: float = 0.0
    p99: float = 0.0
    error_rate: float = 0.0
    message: str = ""
    details: List[Dict] = field(default_factory=list)


class PerfTester:
    """
    性能测试执行器

    用例格式示例 (YAML):
        - name: 登录接口压测
          url: https://api.example.com/login
          method: POST
          headers:
            Content-Type: application/json
          body:
            username: test
            password: 123456
          concurrent: 10
          duration: 30
          ramp_up: 5

    说明:
        concurrent: 并发用户数
        duration:   压测持续时间(秒)
        ramp_up:    用户启动时间(秒)
    """

    def __init__(self, base_url: str = None, timeout: int = 30):
        self.base_url = base_url or ""
        self.timeout = timeout
        self.results: List[PerfResult] = []

    def load_cases(self, path: str) -> List[Dict]:
        """从 YAML/JSON 文件加载压测场景"""
        with open(path, "r", encoding="utf-8") as f:
            if path.endswith(".json"):
                return json.load(f)
            else:
                return yaml.safe_load(f) or []

    def _run_locust_simulation(self, case: Dict, result: PerfResult) -> None:
        """
        使用 requests 模拟 locust 风格的并发压测
        不强制依赖 locust 库，降低安装门槛
        """
        import requests

        url = case.get("url", "")
        if self.base_url and not url.startswith("http"):
            url = self.base_url.rstrip("/") + "/" + url.lstrip("/")

        method = case.get("method", "GET").upper()
        headers = case.get("headers", {})
        body = case.get("body")
        concurrent = case.get("concurrent", 10)
        duration = case.get("duration", 30)
        ramp_up = case.get("ramp_up", 5)

        responses = []
        errors = []
        lock = threading.Lock()
        stop_event = threading.Event()

        def worker(worker_id):
            # ramp up 延迟
            if ramp_up > 0 and concurrent > 1:
                time.sleep((worker_id / concurrent) * ramp_up)

            session = requests.Session()
            while not stop_event.is_set():
                try:
                    kwargs = {"url": url, "headers": headers, "timeout": self.timeout}
                    if body is not None:
                        kwargs["json"] = body
                    start = time.time()
                    resp = session.request(method, **kwargs)
                    elapsed = time.time() - start
                    with lock:
                        responses.append({
                            "status_code": resp.status_code,
                            "elapsed": elapsed,
                            "success": resp.status_code < 400,
                        })
                except Exception as e:
                    with lock:
                        errors.append(str(e))

        threads = []
        start_time = time.time()
        for i in range(concurrent):
            t = threading.Thread(target=worker, args=(i,))
            t.daemon = True
            t.start()
            threads.append(t)

        # 运行指定时长
        time.sleep(duration)
        stop_event.set()
        for t in threads:
            t.join(timeout=5)

        total = len(responses) + len(errors)
        success_count = sum(1 for r in responses if r["success"])
        failed_count = total - success_count
        elapsed_times = [r["elapsed"] for r in responses]

        result.duration = duration
        result.total_requests = total
        result.failed_requests = failed_count
        result.error_rate = round((failed_count / total * 100), 2) if total else 0.0

        if elapsed_times:
            elapsed_times.sort()
            result.tps = round(len(responses) / duration, 2)
            result.avg_response = round(sum(elapsed_times) / len(elapsed_times) * 1000, 2)
            result.min_response = round(min(elapsed_times) * 1000, 2)
            result.max_response = round(max(elapsed_times) * 1000, 2)
            result.p50 = round(elapsed_times[int(len(elapsed_times) * 0.5)] * 1000, 2)
            result.p90 = round(elapsed_times[min(int(len(elapsed_times) * 0.9), len(elapsed_times) - 1)] * 1000, 2)
            result.p99 = round(elapsed_times[min(int(len(elapsed_times) * 0.99), len(elapsed_times) - 1)] * 1000, 2)

        if result.error_rate > 10:
            result.status = "failed"
            result.message = f"错误率 {result.error_rate}% 超过阈值 10%"
        elif result.avg_response > 2000:
            result.status = "warning"
            result.message = f"平均响应时间 {result.avg_response}ms 偏高"
        else:
            result.status = "passed"
            result.message = f"压测完成，{concurrent} 并发 {duration}s，TPS={result.tps}"

    def run_case(self, case: Dict) -> PerfResult:
        """执行单个压测场景"""
        name = case.get("name", "未命名压测")
        result = PerfResult(name=name)

        try:
            self._run_locust_simulation(case, result)
        except Exception as e:
            result.status = "failed"
            result.message = f"压测异常: {str(e)}"

        self.results.append(result)
        return result

    def run_cases(self, cases: List[Dict]) -> List[PerfResult]:
        """批量执行压测场景"""
        self.results = []
        for case in cases:
            self.run_case(case)
        return self.results

    def run_file(self, path: str) -> List[PerfResult]:
        """从文件加载并执行"""
        cases = self.load_cases(path)
        return self.run_cases(cases)

    def generate_report_data(self) -> Dict:
        """生成前端报告所需的数据"""
        total = len(self.results)
        passed = sum(1 for r in self.results if r.status == "passed")
        failed = sum(1 for r in self.results if r.status == "failed")
        warning = sum(1 for r in self.results if r.status == "warning")
        duration = sum(r.duration for r in self.results)

        rows = []
        for r in self.results:
            rows.append({
                "name": r.name,
                "status": r.status,
                "duration": r.duration,
                "total_requests": r.total_requests,
                "tps": r.tps,
                "avg_response": r.avg_response,
                "p90": r.p90,
                "p99": r.p99,
                "error_rate": r.error_rate,
                "message": r.message,
            })

        return {
            "type": "perf",
            "total": total,
            "passed": passed,
            "failed": failed,
            "warning": warning,
            "pass_rate": f"{(passed / total * 100):.1f}%" if total else "0%",
            "duration": round(duration, 2),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "rows": rows,
        }
