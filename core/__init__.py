from .config import Config
from .ai_helper import ai_chat, ai_generate_report, ai_diagnose_error
from .api_tester import APITester, APIResult
from .perf_tester import PerfTester, PerfResult
from .web_ui_tester import WebUITester, WebUIResult
from .cli_game_tester import CLIGameTester, CLIGameResult

# 可选导入：Airtest 相关模块在未安装 airtest 时会失败
# CLI/API/Perf/WebUI/CLIGame 测试不依赖这些模块
try:
    from .base_page import BasePage
    from .decorators import retry, screenshot_on_failure, log_action
    from .platform_adapter import PlatformAdapter
    from .popup_handler import PopupHandler
    from .device_manager import DeviceManager
except Exception:
    BasePage = None
    retry = screenshot_on_failure = log_action = None
    PlatformAdapter = None
    PopupHandler = None
    DeviceManager = None

__all__ = [
    'BasePage',
    'retry',
    'screenshot_on_failure',
    'log_action',
    'PlatformAdapter',
    'PopupHandler',
    'DeviceManager',
    'Config',
    'ai_chat',
    'ai_generate_report',
    'ai_diagnose_error',
    'APITester',
    'APIResult',
    'PerfTester',
    'PerfResult',
    'WebUITester',
    'WebUIResult',
    'CLIGameTester',
    'CLIGameResult',
]
