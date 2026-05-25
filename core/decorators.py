"""
装饰器模块
提供重试、失败截图、日志记录等通用装饰器
"""

import time
import functools
import traceback
from typing import Callable, Optional
from airtest.core.api import snapshot, log


class RetryException(Exception):
    """重试异常基类"""
    pass


def retry(max_attempts: int = None, interval: float = None, backoff: float = None,
          exceptions: tuple = (Exception,), on_retry: Callable = None):
    """
    重试装饰器

    Args:
        max_attempts: 最大重试次数，默认从配置读取
        interval: 重试间隔（秒），默认从配置读取
        backoff: 退避倍数，默认从配置读取
        exceptions: 需要重试的异常类型
        on_retry: 每次重试时的回调函数，接收 (attempt, exception) 参数

    Example:
        @retry(max_attempts=3, interval=1)
        def click_button():
            touch(Template("button.png"))
    """
    # 延迟导入以避免循环依赖
    from .config import Config

    if max_attempts is None:
        max_attempts = Config.get("retry.max_attempts", 3)
    if interval is None:
        interval = Config.get("retry.interval", 1)
    if backoff is None:
        backoff = Config.get("retry.backoff", 2)

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            current_interval = interval
            last_exception = None

            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt == max_attempts:
                        break

                    if on_retry:
                        on_retry(attempt, e)

                    log(f"[Retry] {func.__name__} 第 {attempt}/{max_attempts} 次尝试失败: {e}，{current_interval}秒后重试...")
                    time.sleep(current_interval)
                    current_interval *= backoff

            raise RetryException(
                f"{func.__name__} 在 {max_attempts} 次尝试后仍然失败: {last_exception}"
            ) from last_exception

        return wrapper
    return decorator


def screenshot_on_failure(func: Callable) -> Callable:
    """
    失败自动截图装饰器
    当函数抛出异常时自动截图并保存

    Example:
        @screenshot_on_failure
        def test_login():
            touch(Template("login_btn.png"))
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            # 截图保存
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"reports/screenshots/error_{func.__name__}_{timestamp}.png"
            try:
                snapshot(filename=filename)
                log(f"[Screenshot] 失败截图已保存: {filename}")
            except:
                pass
            raise
    return wrapper


def log_action(description: str = None):
    """
    操作日志装饰器
    自动记录函数开始、结束和耗时

    Args:
        description: 操作描述，默认使用函数名

    Example:
        @log_action("点击登录按钮")
        def click_login():
            touch(Template("login.png"))
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            desc = description or func.__name__
            start_time = time.time()
            log(f"[Action] 开始: {desc}")

            try:
                result = func(*args, **kwargs)
                elapsed = time.time() - start_time
                log(f"[Action] 完成: {desc} (耗时: {elapsed:.2f}s)")
                return result
            except Exception as e:
                elapsed = time.time() - start_time
                log(f"[Action] 失败: {desc} (耗时: {elapsed:.2f}s, 错误: {e})")
                raise

        return wrapper
    return decorator


def popup_safe(popup_handler=None):
    """
    弹窗安全装饰器
    执行操作前后检查并处理弹窗

    Example:
        @popup_safe()
        def navigate_to_home():
            touch(Template("home.png"))
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 操作前检查弹窗
            if popup_handler:
                popup_handler.check_and_handle()

            try:
                return func(*args, **kwargs)
            finally:
                # 操作后检查弹窗
                if popup_handler:
                    popup_handler.check_and_handle()
        return wrapper
    return decorator
