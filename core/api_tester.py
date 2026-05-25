"""
API 接口测试模块
支持 YAML/JSON 格式的接口用例定义，一键执行，自动生成报告
基于 requests + pytest，兼容 RESTful / GraphQL
"""

import json
import time
import yaml
import requests
from typing import Dict, List, Any
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class APIResult:
    """单个接口测试结果"""
    name: str
    status: str = "pending"  # passed / failed / skipped
    duration: float = 0.0
    url: str = ""
    method: str = "GET"
    status_code: int = 0
    request_body: Any = None
    response_body: Any = None
    message: str = ""
    assertions: List[Dict] = field(default_factory=list)


class APITester:
    """
    API 接口测试执行器

    用例格式示例 (YAML):
        - name: 登录接口
          url: https://api.example.com/login
          method: POST
          headers:
            Content-Type: application/json
          body:
            username: test
            password: 123456
          assertions:
            - type: status_code
              expected: 200
            - type: json_path
              path: $.code
              expected: 0
            - type: json_path
              path: $.data.token
              expected_is_not_null: true
    """

    def __init__(self, base_url: str = None, timeout: int = 30):
        self.base_url = base_url or ""
        self.timeout = timeout
        self.session = requests.Session()
        self.results: List[APIResult] = []

    def load_cases(self, path: str) -> List[Dict]:
        """从 YAML/JSON 文件加载测试用例"""
        with open(path, "r", encoding="utf-8") as f:
            if path.endswith(".json"):
                return json.load(f)
            else:
                return yaml.safe_load(f) or []

    def run_case(self, case: Dict) -> APIResult:
        """执行单个接口用例"""
        name = case.get("name", "未命名接口")
        url = case.get("url", "")
        if self.base_url and not url.startswith("http"):
            url = self.base_url.rstrip("/") + "/" + url.lstrip("/")

        method = case.get("method", "GET").upper()
        headers = case.get("headers", {})
        body = case.get("body")
        assertions = case.get("assertions", [])

        result = APIResult(
            name=name,
            url=url,
            method=method,
            assertions=assertions,
        )

        try:
            start = time.time()
            kwargs = {
                "url": url,
                "headers": headers,
                "timeout": self.timeout,
            }
            if body is not None:
                kwargs["json"] = body

            resp = self.session.request(method, **kwargs)
            result.duration = round(time.time() - start, 3)
            result.status_code = resp.status_code
            result.request_body = body

            # 尝试解析响应
            try:
                result.response_body = resp.json()
            except Exception:
                result.response_body = resp.text

            # 断言检查
            failed_assertions = []
            for a in assertions:
                ok, msg = self._check_assertion(resp, a)
                if not ok:
                    failed_assertions.append(msg)

            if failed_assertions:
                result.status = "failed"
                result.message = "; ".join(failed_assertions)
            else:
                result.status = "passed"
                result.message = f"状态码 {resp.status_code}，断言通过"

        except requests.exceptions.RequestException as e:
            result.status = "failed"
            result.message = f"请求异常: {str(e)}"
            result.duration = round(time.time() - start, 3) if 'start' in dir() else 0

        self.results.append(result)
        return result

    def _check_assertion(self, resp, a: Dict) -> (bool, str):
        """检查单个断言"""
        a_type = a.get("type", "status_code")

        if a_type == "status_code":
            expected = a.get("expected")
            if resp.status_code != expected:
                return False, f"状态码期望 {expected}，实际 {resp.status_code}"
            return True, ""

        if a_type == "json_path":
            try:
                data = resp.json()
                path = a.get("path", "")
                # 简单路径解析: $.data.token
                keys = path.strip("$").strip(".").split(".")
                val = data
                for k in keys:
                    if isinstance(val, dict):
                        val = val.get(k)
                    elif isinstance(val, list) and k.isdigit():
                        val = val[int(k)]
                    else:
                        val = None
                        break

                if "expected" in a:
                    if val != a["expected"]:
                        return False, f"{path} 期望 {a['expected']}，实际 {val}"
                if a.get("expected_is_not_null"):
                    if val is None or val == "":
                        return False, f"{path} 值为空"
                if a.get("expected_contains"):
                    s = str(val)
                    if a["expected_contains"] not in s:
                        return False, f"{path} 不包含 {a['expected_contains']}"

                return True, ""
            except Exception as e:
                return False, f"JSON 解析/断言失败: {str(e)}"

        if a_type == "response_contains":
            text = resp.text
            expected = a.get("expected", "")
            if expected not in text:
                return False, f"响应中不包含 '{expected}'"
            return True, ""

        return True, ""

    def run_cases(self, cases: List[Dict]) -> List[APIResult]:
        """批量执行用例"""
        self.results = []
        for case in cases:
            self.run_case(case)
        return self.results

    def run_file(self, path: str) -> List[APIResult]:
        """从文件加载并执行"""
        cases = self.load_cases(path)
        return self.run_cases(cases)

    def generate_report_data(self) -> Dict:
        """生成前端报告所需的数据"""
        total = len(self.results)
        passed = sum(1 for r in self.results if r.status == "passed")
        failed = sum(1 for r in self.results if r.status == "failed")
        duration = sum(r.duration for r in self.results)

        rows = []
        for r in self.results:
            rows.append({
                "name": r.name,
                "status": r.status,
                "method": r.method,
                "url": r.url,
                "status_code": r.status_code,
                "duration": r.duration,
                "message": r.message,
                "request": r.request_body,
                "response": r.response_body,
            })

        return {
            "type": "api",
            "total": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": f"{(passed / total * 100):.1f}%" if total else "0%",
            "duration": round(duration, 2),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "rows": rows,
        }
