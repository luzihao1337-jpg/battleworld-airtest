"""
日志模块
统一日志格式、分级输出、文件轮转
"""

import os
import sys
import logging
from logging.handlers import RotatingFileHandler

from core.config import Config


def setup_logging(
    level: str = None,
    log_file: str = None,
    max_bytes: int = None,
    backup_count: int = None,
    console_output: bool = None
):
    """
    初始化日志系统

    Args:
        level: 日志级别 DEBUG/INFO/WARNING/ERROR
        log_file: 日志文件路径
        max_bytes: 单个日志文件最大字节数
        backup_count: 保留的备份文件数量
        console_output: 是否输出到控制台
    """
    level = level or Config.get("logging.level", "INFO")
    log_file = log_file or Config.get("logging.file", "reports/logs/test_run.log")
    max_bytes = max_bytes or Config.get("logging.max_bytes", 10 * 1024 * 1024)
    backup_count = backup_count or Config.get("logging.backup_count", 5)
    console_output = console_output if console_output is not None else Config.get("logging.console_output", True)

    # 确保日志目录存在
    os.makedirs(os.path.dirname(log_file), exist_ok=True)

    # 创建 logger
    logger = logging.getLogger("airtest_framework")
    logger.setLevel(getattr(logging, level.upper()))
    logger.handlers = []  # 清除已有 handler

    # 格式
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # 文件 Handler（轮转）
    file_handler = RotatingFileHandler(
        log_file, maxBytes=max_bytes, backupCount=backup_count,
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # 控制台 Handler
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    return logger


def get_logger(name: str = "airtest_framework") -> logging.Logger:
    """获取 logger 实例"""
    logger = logging.getLogger(name)
    if not logger.handlers:
        setup_logging()
    return logger
