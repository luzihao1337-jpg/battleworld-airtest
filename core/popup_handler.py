"""
弹窗拦截处理器
自动检测并处理常见的弹窗、广告、权限请求等干扰元素
"""

import os
import time
from typing import List, Optional
from airtest.core.api import exists, touch, snapshot, log

from .config import Config


class PopupHandler:
    """
    弹窗处理器
    维护一个弹窗模板库，定期扫描并自动处理
    """

    def __init__(self, templates_dir: str = None, auto_close: bool = None):
        self.templates_dir = templates_dir or Config.get("popup.templates_dir", "images/popups")
        self.auto_close = auto_close if auto_close is not None else Config.get("popup.auto_close", True)
        self.check_interval = Config.get("popup.check_interval", 2)
        self._templates = []
        self._last_check_time = 0
        self._load_templates()

    def _load_templates(self):
        """加载弹窗模板图片"""
        if not os.path.exists(self.templates_dir):
            os.makedirs(self.templates_dir, exist_ok=True)
            return

        from airtest.core.api import Template
        for filename in os.listdir(self.templates_dir):
            if filename.lower().endswith((".png", ".jpg", ".jpeg")):
                path = os.path.join(self.templates_dir, filename)
                # 弹窗通常需要较宽松的匹配阈值
                self._templates.append(Template(path, threshold=0.6))

    def add_template(self, image_path: str, threshold: float = 0.6):
        """动态添加弹窗模板"""
        from airtest.core.api import Template
        self._templates.append(Template(image_path, threshold=threshold))

    def check_and_handle(self) -> bool:
        """
        检查并处理弹窗

        Returns:
            是否发现并处理了弹窗
        """
        # 控制检查频率
        current_time = time.time()
        if current_time - self._last_check_time < self.check_interval:
            return False
        self._last_check_time = current_time

        if not self._templates:
            return False

        handled = False
        for template in self._templates:
            if exists(template):
                log(f"[Popup] 检测到弹窗: {template.filename}")
                if self.auto_close:
                    try:
                        touch(template)
                        log(f"[Popup] 已自动关闭弹窗: {template.filename}")
                        handled = True
                        # 关闭弹窗后等一小会儿，避免连续点击
                        time.sleep(0.5)
                    except Exception as e:
                        log(f"[Popup] 关闭弹窗失败: {e}")
                break  # 一次只处理一个弹窗，避免误操作

        return handled

    def wait_for_clear(self, timeout: float = 10):
        """
        等待所有弹窗被清除
        适用于关键操作前确保界面干净
        """
        start = time.time()
        while time.time() - start < timeout:
            if not self.check_and_handle():
                # 没有弹窗了，再确认一次
                time.sleep(0.5)
                if not self._has_any_popup():
                    return True
            time.sleep(self.check_interval)
        log("[Popup] 等待弹窗清除超时")
        return False

    def _has_any_popup(self) -> bool:
        """检查是否还有弹窗存在"""
        for template in self._templates:
            if exists(template):
                return True
        return False

    def register_common_popups(self, popup_list: List[dict]):
        """
        批量注册常见弹窗

        Args:
            popup_list: 列表项为 dict，包含 image_path 和可选的 threshold
                例如: [{"image_path": "images/popups/upgrade.png", "threshold": 0.6}]
        """
        for popup in popup_list:
            self.add_template(
                popup["image_path"],
                popup.get("threshold", 0.6)
            )


# 预置的常见弹窗类型（作为参考，实际需要提供对应的截图）
COMMON_POPUPS = [
    {"name": "系统更新", "desc": "系统版本更新提示"},
    {"name": "权限请求", "desc": "存储/相机/定位等权限弹窗"},
    {"name": "活动公告", "desc": "游戏/应用活动弹窗"},
    {"name": "签到奖励", "desc": "每日签到弹窗"},
    {"name": "网络错误", "desc": "网络连接失败提示"},
    {"name": "评分邀请", "desc": "应用商店评分弹窗"},
    {"name": "推送通知", "desc": "开启推送通知请求"},
]
