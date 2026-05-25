"""
配置管理模块
支持 YAML/JSON 配置文件，提供统一的配置读取接口
"""

import os
import yaml
import json
from typing import Any, Dict, Optional


class Config:
    """配置管理器，支持多环境覆盖"""

    _instance = None
    _config = None

    def __new__(cls, config_path: str = None):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_config(config_path)
        return cls._instance

    def _load_config(self, config_path: str = None):
        """加载配置文件"""
        if config_path is None:
            # 默认查找 config/settings.yaml
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            config_path = os.path.join(base_dir, "config", "settings.yaml")

        if not os.path.exists(config_path):
            raise FileNotFoundError(f"配置文件不存在: {config_path}")

        with open(config_path, "r", encoding="utf-8") as f:
            if config_path.endswith(".yaml") or config_path.endswith(".yml"):
                self._config = yaml.safe_load(f)
            elif config_path.endswith(".json"):
                self._config = json.load(f)
            else:
                raise ValueError("配置文件必须是 .yaml/.yml 或 .json 格式")

    @classmethod
    def get(cls, key: str, default: Any = None) -> Any:
        """
        获取配置项，支持点号路径，如 "devices.android.0.serial"
        """
        if cls._instance is None:
            cls()

        keys = key.split(".")
        value = cls._instance._config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k, default)
            elif isinstance(value, list) and k.isdigit():
                idx = int(k)
                value = value[idx] if idx < len(value) else default
            else:
                return default

            if value is None:
                return default

        return value

    @classmethod
    def get_env(cls) -> str:
        """获取当前环境"""
        return cls.get("env", "test")

    @classmethod
    def get_timeout(cls, level: str = "medium") -> int:
        """获取超时时间"""
        return cls.get(f"timeouts.{level}", 10)

    @classmethod
    def get_threshold(cls) -> float:
        """获取默认图像识别阈值"""
        return cls.get("image_matching.default_threshold", 0.7)

    @classmethod
    def get_devices(cls) -> Dict[str, list]:
        """获取设备配置"""
        return cls.get("devices", {})

    @classmethod
    def reload(cls, config_path: str = None):
        """重新加载配置"""
        cls._instance = None
        cls(config_path)


# 便捷函数
def get_config(key: str, default: Any = None) -> Any:
    return Config.get(key, default)
