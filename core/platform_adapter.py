"""
平台抽象层
统一封装 Android / Windows / Web 三端的操作差异
让上层用例代码一套逻辑适配多平台
"""

import os
from typing import Optional, Tuple
from airtest.core.api import (
    auto_setup, connect_device, device as current_device,
    start_app, stop_app, clear_app, install, uninstall,
    G
)

from .config import Config


class PlatformAdapter:
    """
    平台适配器
    自动根据配置初始化对应平台的设备连接
    """

    PLATFORM_ANDROID = "android"
    PLATFORM_WINDOWS = "windows"
    PLATFORM_WEB = "web"

    def __init__(self, platform: str = None):
        self.platform = platform or Config.get("platform", self.PLATFORM_ANDROID)
        self.device = None
        self._connected = False

    def connect(self, device_config: dict = None) -> bool:
        """
        连接设备

        Args:
            device_config: 设备配置字典，为空则从配置文件读取第一个可用设备
        """
        if self._connected:
            return True

        if self.platform == self.PLATFORM_ANDROID:
            return self._connect_android(device_config)
        elif self.platform == self.PLATFORM_WINDOWS:
            return self._connect_windows(device_config)
        elif self.platform == self.PLATFORM_WEB:
            return self._connect_web(device_config)
        else:
            raise ValueError(f"不支持的平台: {self.platform}")

    def _connect_android(self, device_config: dict = None) -> bool:
        """连接 Android 设备"""
        if device_config is None:
            devices = Config.get_devices().get("android", [])
            if not devices:
                raise RuntimeError("配置中未找到 Android 设备")
            device_config = devices[0]

        serial = device_config.get("serial", "auto")
        ip = device_config.get("ip", "")

        if ip:
            # 无线连接
            uri = f"android:///{ip}?touch_method=adb"
        elif serial and serial != "auto":
            uri = f"android:///{serial}?touch_method=adb"
        else:
            # 自动连接第一个可用设备
            uri = "android:///"

        try:
            self.device = connect_device(uri)
            self._connected = True
            print(f"[Platform] Android 设备已连接: {serial or ip or 'auto'}")
            return True
        except Exception as e:
            print(f"[Platform] Android 连接失败: {e}")
            return False

    def _connect_windows(self, device_config: dict = None) -> bool:
        """连接 Windows 应用"""
        if device_config is None:
            devices = Config.get_devices().get("windows", [])
            if not devices:
                raise RuntimeError("配置中未找到 Windows 设备")
            device_config = devices[0]

        title = device_config.get("title", "")
        process = device_config.get("process", "")

        if title:
            uri = f"windows:///?title_re={title}"
        elif process:
            uri = f"windows:///?process_re={process}"
        else:
            uri = "windows:///"

        try:
            self.device = connect_device(uri)
            self._connected = True
            print(f"[Platform] Windows 应用已连接: {title or process or 'default'}")
            return True
        except Exception as e:
            print(f"[Platform] Windows 连接失败: {e}")
            return False

    def _connect_web(self, device_config: dict = None) -> bool:
        """连接 Web 浏览器"""
        if device_config is None:
            devices = Config.get_devices().get("web", [])
            if not devices:
                raise RuntimeError("配置中未找到 Web 设备")
            device_config = devices[0]

        browser = device_config.get("browser", "chrome")
        url = device_config.get("url", "")

        # 这里使用 Selenium WebDriver 初始化
        # 为了简化，这里只给出框架，实际需要根据 browser 类型创建对应 driver
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options

            options = Options()
            if device_config.get("headless", False):
                options.add_argument("--headless")

            if browser == "chrome":
                self.device = webdriver.Chrome(options=options)
            elif browser == "firefox":
                self.device = webdriver.Firefox()
            elif browser == "edge":
                self.device = webdriver.Edge()
            else:
                raise ValueError(f"不支持的浏览器: {browser}")

            if url:
                self.device.get(url)

            self._connected = True
            print(f"[Platform] Web 浏览器已启动: {browser}")
            return True
        except ImportError:
            print("[Platform] 未安装 selenium，请执行: pip install selenium")
            return False
        except Exception as e:
            print(f"[Platform] Web 连接失败: {e}")
            return False

    def disconnect(self):
        """断开设备连接"""
        if self.device:
            if self.platform == self.PLATFORM_WEB:
                try:
                    self.device.quit()
                except:
                    pass
            self.device = None
            self._connected = False
            print(f"[Platform] {self.platform} 已断开")

    def start_application(self, package: str = None):
        """启动应用"""
        if self.platform == self.PLATFORM_ANDROID:
            if not package:
                raise ValueError("Android 启动应用需要提供 package 名")
            start_app(package)
        elif self.platform == self.PLATFORM_WINDOWS:
            # Windows 下使用 os.startfile 或 subprocess
            if package:
                os.startfile(package)
        elif self.platform == self.PLATFORM_WEB:
            if package and hasattr(self.device, 'get'):
                self.device.get(package)

    def stop_application(self, package: str = None):
        """停止应用"""
        if self.platform == self.PLATFORM_ANDROID:
            if package:
                stop_app(package)
        elif self.platform == self.PLATFORM_WEB:
            # Web 下关闭当前标签或浏览器
            pass

    def clear_application(self, package: str = None):
        """清除应用数据"""
        if self.platform == self.PLATFORM_ANDROID:
            if package:
                clear_app(package)

    def get_screen_size(self) -> Tuple[int, int]:
        """获取屏幕尺寸"""
        if self.platform == self.PLATFORM_ANDROID:
            d = current_device()
            return d.get_current_resolution()
        elif self.platform == self.PLATFORM_WEB:
            size = self.device.get_window_size()
            return (size["width"], size["height"])
        else:
            # Windows 下获取窗口大小
            return (1920, 1080)  # 默认值

    def is_connected(self) -> bool:
        return self._connected

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()
        return False
