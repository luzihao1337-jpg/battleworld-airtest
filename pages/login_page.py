"""
登录页面 - Page Object 示例
"""

from core.base_page import BasePage
from core.decorators import log_action


class LoginPage(BasePage):
    """登录页面"""

    # 页面标识
    page_identifier = "login_logo.png"

    # 页面元素（图片名称）
    USERNAME_INPUT = "login_username_input.png"
    PASSWORD_INPUT = "login_password_input.png"
    LOGIN_BUTTON = "login_button.png"
    REMEMBER_ME = "login_remember_me.png"
    FORGOT_PASSWORD = "login_forgot_password.png"

    @log_action("输入用户名")
    def enter_username(self, username: str):
        """输入用户名"""
        self.input_text(self.USERNAME_INPUT, username)
        return self

    @log_action("输入密码")
    def enter_password(self, password: str):
        """输入密码"""
        self.input_text(self.PASSWORD_INPUT, password)
        return self

    @log_action("点击登录按钮")
    def click_login(self):
        """点击登录按钮"""
        self.click(self.LOGIN_BUTTON)
        return self

    @log_action("勾选记住我")
    def check_remember_me(self):
        """勾选记住我"""
        self.click_if_exists(self.REMEMBER_ME)
        return self

    def login(self, username: str, password: str, remember: bool = False):
        """
        完整的登录流程

        Args:
            username: 用户名
            password: 密码
            remember: 是否记住密码
        """
        self.enter_username(username)
        self.enter_password(password)

        if remember:
            self.check_remember_me()

        self.click_login()
        return self
