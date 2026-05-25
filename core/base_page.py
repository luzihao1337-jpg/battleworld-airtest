"""
PO（Page Object）模式基类
所有页面类都应继承此类，统一封装常用操作
"""

import os
import time
from typing import Optional, Tuple, Union
from airtest.core.api import (
    touch, wait, exists, assert_exists, assert_not_exists,
    swipe, text, keyevent, snapshot, sleep, Template
)

from .config import Config
from .decorators import retry, screenshot_on_failure, log_action


class BasePage:
    """
    页面基类
    封装了图像识别、点击、滑动、输入等常用操作，并整合了优化策略
    """

    # 页面标识图片，用于确认当前页面
    page_identifier = None

    # 平台类型: android / windows / web
    platform = "android"

    # 图片资源目录
    image_dir = "images"

    def __init__(self, platform: str = None, image_dir: str = None):
        if platform:
            self.platform = platform
        if image_dir:
            self.image_dir = image_dir

        self.threshold = Config.get_threshold()
        self.timeout_short = Config.get_timeout("short")
        self.timeout_medium = Config.get_timeout("medium")
        self.timeout_long = Config.get_timeout("long")
        self.poll_interval = Config.get("timeouts.poll_interval", 0.5)

    def _get_template(self, image_name: str, **kwargs) -> Template:
        """
        构造 Template 对象，自动应用配置中的优化参数

        Args:
            image_name: 图片文件名，如 "login_btn.png"
            **kwargs: 额外的 Template 参数，会覆盖默认配置
        """
        # 自动拼接完整路径
        if not os.path.isabs(image_name):
            image_path = os.path.join(self.image_dir, self.platform, image_name)
            if not os.path.exists(image_path):
                # 尝试在通用目录查找
                image_path = os.path.join(self.image_dir, image_name)
        else:
            image_path = image_name

        # 构建参数
        template_kwargs = {
            "threshold": self.threshold,
        }

        # 如果配置启用了 record_pos，可以尝试使用（需要预先记录位置）
        if Config.get("image_matching.record_pos_enabled", True):
            # 这里可以从某个位置映射文件读取，简化起见暂不实现
            pass

        # 分辨率适配
        target_size = Config.get("image_matching.target_size")
        if target_size:
            template_kwargs["target_size"] = tuple(target_size)

        # 用户传入的参数优先级最高
        template_kwargs.update(kwargs)

        return Template(image_path, **template_kwargs)

    @log_action()
    @retry()
    def click(self, image_name: str, timeout: int = None, **kwargs) -> bool:
        """
        点击元素（图像识别方式）

        Args:
            image_name: 图片名称
            timeout: 等待超时时间
            **kwargs: 额外的 Template 参数
        """
        template = self._get_template(image_name, **kwargs)
        timeout = timeout or self.timeout_medium

        pos = wait(template, timeout=timeout, interval=self.poll_interval)
        if pos:
            touch(pos)
            return True
        return False

    @log_action()
    def click_if_exists(self, image_name: str, **kwargs) -> bool:
        """
        如果元素存在则点击，不存在也不报错
        """
        template = self._get_template(image_name, **kwargs)
        if exists(template):
            touch(template)
            return True
        return False

    @log_action()
    @retry()
    def input_text(self, image_name: str, content: str, timeout: int = None, **kwargs) -> bool:
        """
        点击输入框并输入文字
        """
        if self.click(image_name, timeout=timeout, **kwargs):
            text(content)
            return True
        return False

    @log_action()
    def wait_for(self, image_name: str, timeout: int = None, **kwargs) -> Optional[Tuple]:
        """
        等待元素出现

        Returns:
            元素坐标或 None
        """
        template = self._get_template(image_name, **kwargs)
        timeout = timeout or self.timeout_medium
        return wait(template, timeout=timeout, interval=self.poll_interval)

    def is_present(self, image_name: str, **kwargs) -> bool:
        """
        判断元素是否存在
        """
        template = self._get_template(image_name, **kwargs)
        return exists(template)

    @log_action()
    def swipe_to(self, start_image: str, end_image: str, duration: float = 0.5, **kwargs) -> bool:
        """
        从元素A滑动到元素B
        """
        start_tpl = self._get_template(start_image, **kwargs)
        end_tpl = self._get_template(end_image, **kwargs)

        start_pos = wait(start_tpl, timeout=self.timeout_medium)
        end_pos = wait(end_tpl, timeout=self.timeout_medium)

        if start_pos and end_pos:
            swipe(start_pos, end_pos, duration=duration)
            return True
        return False

    @log_action()
    def swipe_direction(self, direction: str = "up", duration: float = 0.5):
        """
        按方向滑动（基于屏幕中心）

        Args:
            direction: up/down/left/right
        """
        # 这里简化实现，实际应获取屏幕尺寸计算坐标
        # 使用 Airtest 内置的 swipe 配合向量
        vectors = {
            "up": (0, -500),
            "down": (0, 500),
            "left": (-500, 0),
            "right": (500, 0),
        }
        vector = vectors.get(direction, (0, -500))
        # 从屏幕中心滑动
        from airtest.core.api import device
        d = device()
        w, h = d.get_current_resolution()
        start = (w // 2, h // 2)
        end = (start[0] + vector[0], start[1] + vector[1])
        swipe(start, end, duration=duration)

    def assert_visible(self, image_name: str, msg: str = None, **kwargs):
        """
        断言元素可见
        """
        template = self._get_template(image_name, **kwargs)
        assert_exists(template, msg or f"期望看到元素: {image_name}")

    def assert_not_visible(self, image_name: str, msg: str = None, **kwargs):
        """
        断言元素不可见
        """
        template = self._get_template(image_name, **kwargs)
        assert_not_exists(template, msg or f"期望看不到元素: {image_name}")

    def take_screenshot(self, filename: str = None) -> str:
        """
        截图

        Returns:
            截图文件路径
        """
        if filename is None:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"reports/screenshots/screenshot_{timestamp}.png"

        os.makedirs(os.path.dirname(filename), exist_ok=True)
        snapshot(filename=filename)
        return filename

    def sleep(self, seconds: float):
        """
        休眠（推荐使用 wait 替代）
        """
        sleep(seconds)

    def press_key(self, key: str):
        """
        按键（Android keyevent）
        """
        keyevent(key)

    def on_page(self) -> bool:
        """
        检查当前是否在页面上（通过 page_identifier 判断）
        """
        if self.page_identifier:
            return self.is_present(self.page_identifier)
        return True

    def wait_for_page(self, timeout: int = None):
        """
        等待页面加载完成
        """
        if self.page_identifier:
            self.wait_for(self.page_identifier, timeout=timeout or self.timeout_long)

    def __enter__(self):
        """支持 with 语句"""
        self.wait_for_page()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出时自动截图（如果发生异常）"""
        if exc_type:
            self.take_screenshot()
        return False
