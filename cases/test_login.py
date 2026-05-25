"""
登录功能测试用例示例
演示如何使用 PO 模式 + 框架特性编写用例
"""

import sys
import os

# 将框架加入路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from airtest.core.api import *
from core.platform_adapter import PlatformAdapter
from core.popup_handler import PopupHandler
from core.decorators import screenshot_on_failure, log_action
from pages.login_page import LoginPage
from pages.home_page import HomePage
from utils.report_generator import ReportGenerator, TestResult


# 初始化报告
report = ReportGenerator()
popup_handler = PopupHandler()


def setup():
    """测试前置：连接设备、启动应用"""
    auto_setup(__file__)

    # 连接设备（自动根据配置）
    adapter = PlatformAdapter()
    adapter.connect()

    # 启动应用（替换为实际包名）
    # adapter.start_application("com.example.app")

    # 清除可能的弹窗
    popup_handler.wait_for_clear(timeout=5)

    report.start_run()


def teardown():
    """测试后置：生成报告"""
    report.end_run()
    report_path = report.generate()
    print(f"[Report] 报告已生成: {report_path}")


@screenshot_on_failure
def test_login_success():
    """测试：正常登录"""
    start_time = time.time()

    try:
        # 使用 PO 模式
        login_page = LoginPage()
        login_page.login(username="test_user", password="test_pass")

        # 验证登录成功（跳转到首页）
        home_page = HomePage()
        assert home_page.is_logged_in(), "登录后未跳转到首页"

        duration = time.time() - start_time
        report.add_result(TestResult(
            name="test_login_success",
            status="passed",
            duration=duration,
            message="登录成功"
        ))

    except Exception as e:
        duration = time.time() - start_time
        report.add_result(TestResult(
            name="test_login_success",
            status="failed",
            duration=duration,
            message=str(e)
        ))
        raise


@screenshot_on_failure
def test_login_wrong_password():
    """测试：密码错误"""
    start_time = time.time()

    try:
        login_page = LoginPage()
        login_page.login(username="test_user", password="wrong_pass")

        # 验证错误提示出现
        assert login_page.is_present("login_error_tip.png"), "未显示密码错误提示"

        duration = time.time() - start_time
        report.add_result(TestResult(
            name="test_login_wrong_password",
            status="passed",
            duration=duration,
            message="正确提示密码错误"
        ))

    except Exception as e:
        duration = time.time() - start_time
        report.add_result(TestResult(
            name="test_login_wrong_password",
            status="failed",
            duration=duration,
            message=str(e)
        ))
        raise


@screenshot_on_failure
def test_login_empty_fields():
    """测试：空用户名/密码"""
    start_time = time.time()

    try:
        login_page = LoginPage()
        login_page.click_login()  # 直接点击登录，不输入

        # 验证提示
        assert login_page.is_present("login_empty_tip.png"), "未显示空字段提示"

        duration = time.time() - start_time
        report.add_result(TestResult(
            name="test_login_empty_fields",
            status="passed",
            duration=duration,
            message="正确提示字段为空"
        ))

    except Exception as e:
        duration = time.time() - start_time
        report.add_result(TestResult(
            name="test_login_empty_fields",
            status="failed",
            duration=duration,
            message=str(e)
        ))
        raise


if __name__ == "__main__":
    setup()
    try:
        test_login_success()
        test_login_wrong_password()
        test_login_empty_fields()
    finally:
        teardown()
