"""
首页 - Page Object 示例
"""

from core.base_page import BasePage
from core.decorators import log_action


class HomePage(BasePage):
    """首页"""

    page_identifier = "home_banner.png"

    # 导航元素
    NAV_PROFILE = "nav_profile.png"
    NAV_SETTINGS = "nav_settings.png"
    NAV_MESSAGE = "nav_message.png"
    NAV_HOME = "nav_home.png"

    # 功能入口
    BTN_SEARCH = "home_search_btn.png"
    BTN_NOTIFICATION = "home_notification_btn.png"

    @log_action("点击个人中心")
    def go_to_profile(self):
        """进入个人中心"""
        self.click(self.NAV_PROFILE)
        return self

    @log_action("点击设置")
    def go_to_settings(self):
        """进入设置页面"""
        self.click(self.NAV_SETTINGS)
        return self

    @log_action("点击消息")
    def go_to_messages(self):
        """进入消息页面"""
        self.click(self.NAV_MESSAGE)
        return self

    @log_action("返回首页")
    def go_to_home(self):
        """点击首页导航"""
        self.click(self.NAV_HOME)
        return self

    @log_action("点击搜索")
    def click_search(self):
        """点击搜索按钮"""
        self.click(self.BTN_SEARCH)
        return self

    def is_logged_in(self) -> bool:
        """判断是否已登录（通过首页特征元素）"""
        return self.is_present(self.NAV_PROFILE)
