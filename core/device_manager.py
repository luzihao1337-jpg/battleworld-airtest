"""
设备管理器
支持多设备连接、设备池管理、动态调度
"""

import time
from typing import List, Dict, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

from .config import Config
from .platform_adapter import PlatformAdapter


class DeviceInfo:
    """设备信息封装"""

    def __init__(self, serial: str, platform: str, status: str = "idle", config: dict = None):
        self.serial = serial
        self.platform = platform
        self.status = status  # idle / busy / offline / error
        self.config = config or {}
        self.adapter = None
        self.last_used = None

    def __repr__(self):
        return f"Device({self.serial}, {self.platform}, {self.status})"


class DeviceManager:
    """
    设备管理器（单例）
    维护设备池，支持动态分配和回收
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._devices = {}  # serial -> DeviceInfo
            cls._instance._initialized = False
        return cls._instance

    def initialize(self):
        """从配置初始化设备池"""
        if self._initialized:
            return

        devices_config = Config.get_devices()

        # Android 设备
        for idx, dev_cfg in enumerate(devices_config.get("android", [])):
            serial = dev_cfg.get("serial", f"android_{idx}")
            info = DeviceInfo(serial, "android", config=dev_cfg)
            self._devices[serial] = info

        # Windows 设备
        for idx, dev_cfg in enumerate(devices_config.get("windows", [])):
            name = dev_cfg.get("title") or dev_cfg.get("process") or f"windows_{idx}"
            info = DeviceInfo(name, "windows", config=dev_cfg)
            self._devices[name] = info

        # Web 设备
        for idx, dev_cfg in enumerate(devices_config.get("web", [])):
            name = f"web_{dev_cfg.get('browser', 'chrome')}_{idx}"
            info = DeviceInfo(name, "web", config=dev_cfg)
            self._devices[name] = info

        self._initialized = True
        print(f"[DeviceManager] 已初始化 {len(self._devices)} 个设备")

    def get_device(self, serial: str = None, platform: str = None, timeout: float = 30) -> Optional[DeviceInfo]:
        """
        获取可用设备

        Args:
            serial: 指定设备序列号，为空则自动分配
            platform: 指定平台类型过滤
            timeout: 等待超时时间

        Returns:
            DeviceInfo 或 None
        """
        if not self._initialized:
            self.initialize()

        start_time = time.time()

        while time.time() - start_time < timeout:
            if serial:
                # 指定设备
                dev = self._devices.get(serial)
                if dev and dev.status == "idle":
                    dev.status = "busy"
                    dev.last_used = time.time()
                    return dev
            else:
                # 自动分配空闲设备
                for dev in self._devices.values():
                    if dev.status == "idle":
                        if platform is None or dev.platform == platform:
                            dev.status = "busy"
                            dev.last_used = time.time()
                            return dev

            time.sleep(1)

        print(f"[DeviceManager] 获取设备超时，当前设备状态:")
        self.print_status()
        return None

    def release_device(self, serial: str):
        """释放设备回池中"""
        dev = self._devices.get(serial)
        if dev:
            dev.status = "idle"
            dev.last_used = time.time()
            print(f"[DeviceManager] 设备已释放: {serial}")

    def mark_offline(self, serial: str):
        """标记设备离线"""
        dev = self._devices.get(serial)
        if dev:
            dev.status = "offline"
            print(f"[DeviceManager] 设备已标记离线: {serial}")

    def print_status(self):
        """打印设备状态"""
        print("-" * 50)
        print(f"{'设备':<20} {'平台':<10} {'状态':<10}")
        print("-" * 50)
        for dev in self._devices.values():
            print(f"{dev.serial:<20} {dev.platform:<10} {dev.status:<10}")
        print("-" * 50)

    def get_all_devices(self) -> List[DeviceInfo]:
        """获取所有设备"""
        return list(self._devices.values())

    def get_idle_count(self) -> int:
        """获取空闲设备数量"""
        return sum(1 for dev in self._devices.values() if dev.status == "idle")

    def run_on_all_devices(self, test_func, max_workers: int = None):
        """
        在所有空闲设备上并行执行测试

        Args:
            test_func: 测试函数，接收 DeviceInfo 参数
            max_workers: 最大并发数
        """
        if not self._initialized:
            self.initialize()

        idle_devices = [dev for dev in self._devices.values() if dev.status == "idle"]

        if not idle_devices:
            print("[DeviceManager] 没有可用设备")
            return

        max_workers = max_workers or len(idle_devices)

        results = {}
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {}
            for dev in idle_devices:
                dev.status = "busy"
                future = executor.submit(self._wrap_test, test_func, dev)
                futures[future] = dev.serial

            for future in as_completed(futures):
                serial = futures[future]
                try:
                    results[serial] = future.result()
                except Exception as e:
                    results[serial] = f"Error: {e}"

        return results

    def _wrap_test(self, test_func, dev: DeviceInfo):
        """包装测试函数，自动处理设备连接和释放"""
        try:
            adapter = PlatformAdapter(dev.platform)
            if adapter.connect(dev.config):
                dev.adapter = adapter
                result = test_func(dev)
                adapter.disconnect()
                return result
            else:
                return "Connect failed"
        finally:
            self.release_device(dev.serial)


# 便捷函数
def get_device_manager() -> DeviceManager:
    return DeviceManager()
