"""
Pytest 配置文件
让 pytest 可以识别 Airtest++ 的用例结构
"""

import pytest
import sys
import os

# 将框架加入路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.config import Config
from utils.logger import setup_logging


def pytest_configure(config):
    """pytest 初始化配置"""
    setup_logging()
    print("[pytest] Airtest++ 测试框架已加载")


def pytest_runtest_setup(item):
    """每个用例执行前的设置"""
    pass


def pytest_runtest_teardown(item, nextitem):
    """每个用例执行后的清理"""
    pass


@pytest.fixture(scope="session")
def platform_adapter():
    """提供 PlatformAdapter 实例"""
    from core.platform_adapter import PlatformAdapter
    adapter = PlatformAdapter()
    adapter.connect()
    yield adapter
    adapter.disconnect()


@pytest.fixture(scope="session")
def device_manager():
    """提供 DeviceManager 实例"""
    from core.device_manager import DeviceManager
    dm = DeviceManager()
    dm.initialize()
    yield dm


@pytest.fixture(scope="function")
def popup_handler():
    """提供 PopupHandler 实例"""
    from core.popup_handler import PopupHandler
    return PopupHandler()
