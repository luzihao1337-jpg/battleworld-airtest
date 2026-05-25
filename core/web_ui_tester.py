"""
Web UI 测试模块
基于 Selenium + Playwright（可选），支持 Chrome/Firefox/Edge 浏览器自动化
与 Airtest Web 并行提供更强力的 Web 端测试能力
"""

import time
import json
import yaml
from typing import Dict, List, Any
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class WebUIResult:
    """单个 Web UI 测试结果"""
    name: str
    status: str = "pending"  # passed / failed / skipped
    duration: float = 0.0
    url: str = ""
    steps: int = 0
    failed_step: str = ""
    message: str = ""
    logs: List[str] = field(default_factory=list)


class WebUITester:
    """
    Web UI 测试执行器 (基于 Selenium)

    用例格式示例 (YAML):
        - name: 登录流程
          url: https://example.com
          browser: chrome
          steps:
            - action: input
              selector: '#username'
              value: test_user
            - action: input
              selector: '#password'
              value: test_pass
            - action: click
              selector: '#login-btn'
            - action: assert_text
              selector: '.welcome-msg'
              expected: 欢迎回来
            - action: screenshot
              path: login_success.png

    支持的 action:
        open         打开 URL
        input        输入文本 (selector + value)
        click        点击元素 (selector)
        assert_text  断言文本 (selector + expected)
        assert_exist 断言元素存在 (selector)
        screenshot   截图 (path)
        sleep        等待秒数 (seconds)
        back         返回上一页
        refresh      刷新页面
    """

    def __init__(self, headless: bool = True, timeout: int = 30):
        self.headless = headless
        self.timeout = timeout
        self.driver = None
        self.results: List[WebUIResult] = []

    def load_cases(self, path: str) -> List[Dict]:
        """从 YAML/JSON 文件加载测试用例"""
        with open(path, "r", encoding="utf-8") as f:
            if path.endswith(".json"):
                return json.load(f)
            else:
                return yaml.safe_load(f) or []

    def _get_driver(self, browser: str = "chrome"):
        """获取浏览器驱动"""
        from selenium import webdriver
        from selenium.webdriver.chrome.service import Service as ChromeService
        from selenium.webdriver.firefox.service import Service as FirefoxService
        from selenium.webdriver.edge.service import Service as EdgeService
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        if browser == "chrome":
            options = webdriver.ChromeOptions()
            if self.headless:
                options.add_argument("--headless")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--window-size=1920,1080")
            try:
                return webdriver.Chrome(options=options)
            except Exception:
                # 尝试自动下载驱动
                from selenium.webdriver.chrome.service import Service
                from webdriver_manager.chrome import ChromeDriverManager
                return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

        elif browser == "firefox":
            options = webdriver.FirefoxOptions()
            if self.headless:
                options.add_argument("--headless")
            try:
                return webdriver.Firefox(options=options)
            except Exception:
                from selenium.webdriver.firefox.service import Service
                from webdriver_manager.firefox import GeckoDriverManager
                return webdriver.Firefox(service=Service(GeckoDriverManager().install()), options=options)

        elif browser == "edge":
            options = webdriver.EdgeOptions()
            if self.headless:
                options.add_argument("--headless")
            try:
                return webdriver.Edge(options=options)
            except Exception:
                from selenium.webdriver.edge.service import Service
                from webdriver_manager.microsoft import EdgeChromiumDriverManager
                return webdriver.Edge(service=Service(EdgeChromiumDriverManager().install()), options=options)

        else:
            raise ValueError(f"不支持的浏览器: {browser}")

    def _execute_step(self, step: Dict) -> (bool, str):
        """执行单步操作，返回 (是否成功, 消息)"""
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        action = step.get("action", "")
        selector = step.get("selector", "")
        value = step.get("value", "")
        expected = step.get("expected", "")
        seconds = step.get("seconds", 1)
        path = step.get("path", "")

        by = By.CSS_SELECTOR
        if selector.startswith("//"):
            by = By.XPATH
        elif selector.startswith("#") and " " not in selector:
            by = By.ID
            selector = selector.lstrip("#")

        def find():
            return WebDriverWait(self.driver, self.timeout).until(
                EC.presence_of_element_located((by, selector))
            )

        try:
            if action == "open":
                self.driver.get(value or step.get("url", ""))
                return True, f"打开 {value}"

            elif action == "input":
                el = find()
                el.clear()
                el.send_keys(value)
                return True, f"输入 '{value}' 到 {selector}"

            elif action == "click":
                el = find()
                WebDriverWait(self.driver, self.timeout).until(
                    EC.element_to_be_clickable((by, selector))
                )
                el.click()
                return True, f"点击 {selector}"

            elif action == "assert_text":
                el = find()
                actual = el.text
                if expected not in actual:
                    return False, f"文本断言失败: 期望包含 '{expected}'，实际 '{actual}'"
                return True, f"文本断言通过: '{actual}'"

            elif action == "assert_exist":
                find()
                return True, f"元素 {selector} 存在"

            elif action == "screenshot":
                self.driver.save_screenshot(path or "screenshot.png")
                return True, f"截图保存到 {path}"

            elif action == "sleep":
                time.sleep(seconds)
                return True, f"等待 {seconds}s"

            elif action == "back":
                self.driver.back()
                return True, "返回上一页"

            elif action == "refresh":
                self.driver.refresh()
                return True, "刷新页面"

            else:
                return False, f"未知 action: {action}"

        except Exception as e:
            return False, f"步骤失败: {str(e)}"

    def run_case(self, case: Dict) -> WebUIResult:
        """执行单个 Web UI 用例"""
        name = case.get("name", "未命名用例")
        url = case.get("url", "")
        browser = case.get("browser", "chrome")
        steps = case.get("steps", [])

        result = WebUIResult(name=name, url=url, steps=len(steps))
        start = time.time()
        logs = []

        try:
            self.driver = self._get_driver(browser)
            if url:
                self.driver.get(url)
                logs.append(f"打开 {url}")

            for i, step in enumerate(steps, 1):
                ok, msg = self._execute_step(step)
                logs.append(f"步骤 {i}: {msg}")
                if not ok:
                    result.status = "failed"
                    result.failed_step = f"步骤 {i}: {step.get('action', '?')}"
                    result.message = msg
                    break
            else:
                result.status = "passed"
                result.message = f"{len(steps)} 个步骤全部通过"

        except Exception as e:
            result.status = "failed"
            result.message = f"用例异常: {str(e)}"
            logs.append(str(e))

        finally:
            if self.driver:
                try:
                    self.driver.quit()
                except Exception:
                    pass
                self.driver = None

        result.duration = round(time.time() - start, 2)
        result.logs = logs
        self.results.append(result)
        return result

    def run_cases(self, cases: List[Dict]) -> List[WebUIResult]:
        """批量执行用例"""
        self.results = []
        for case in cases:
            self.run_case(case)
        return self.results

    def run_file(self, path: str) -> List[WebUIResult]:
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
                "url": r.url,
                "steps": r.steps,
                "duration": r.duration,
                "message": r.message,
                "failed_step": r.failed_step,
                "logs": r.logs,
            })

        return {
            "type": "web_ui",
            "total": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": f"{(passed / total * 100):.1f}%" if total else "0%",
            "duration": round(duration, 2),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "rows": rows,
        }
