"""日志配置模块"""
import logging
import sys
from typing import Optional

# 默认日志格式
DEFAULT_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
DEFAULT_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

# 日志级别映射
LOG_LEVELS = {
    'DEBUG': logging.DEBUG,
    'INFO': logging.INFO,
    'WARNING': logging.WARNING,
    'ERROR': logging.ERROR,
    'CRITICAL': logging.CRITICAL,
}


def setup_logging(
    level: str = 'INFO',
    log_format: Optional[str] = None,
    date_format: Optional[str] = None,
    output_stream: Optional[object] = None
) -> logging.Logger:
    """配置日志系统

    Args:
        level: 日志级别，可选值：DEBUG, INFO, WARNING, ERROR, CRITICAL
        log_format: 日志格式字符串，默认使用 DEFAULT_FORMAT
        date_format: 日期格式字符串，默认使用 DEFAULT_DATE_FORMAT
        output_stream: 输出流，默认为 sys.stderr

    Returns:
        配置好的根 logger
    """
    if level.upper() not in LOG_LEVELS:
        raise ValueError(f"无效的日志级别: {level}，可选值: {list(LOG_LEVELS.keys())}")

    numeric_level = LOG_LEVELS[level.upper()]

    # 如果未指定输出流，使用 stderr
    if output_stream is None:
        output_stream = sys.stderr

    # 配置根 logger
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # 清除已有的 handler
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # 创建 console handler
    console_handler = logging.StreamHandler(output_stream)
    console_handler.setLevel(numeric_level)

    # 设置格式
    if log_format is None:
        log_format = DEFAULT_FORMAT
    if date_format is None:
        date_format = DEFAULT_DATE_FORMAT

    formatter = logging.Formatter(log_format, datefmt=date_format)
    console_handler.setFormatter(formatter)

    # 添加 handler
    root_logger.addHandler(console_handler)

    return root_logger


def get_logger(name: str) -> logging.Logger:
    """获取指定名称的 logger

    Args:
        name: logger 名称，通常使用 __name__

    Returns:
        Logger 实例
    """
    return logging.getLogger(name)


class LoggerContext:
    """日志上下文管理器，用于临时改变日志级别"""

    def __init__(self, logger: logging.Logger, level: str):
        self.logger = logger
        self.new_level = LOG_LEVELS.get(level.upper(), logging.INFO)
        self.old_level = None

    def __enter__(self):
        self.old_level = self.logger.level
        self.logger.setLevel(self.new_level)
        return self.logger

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.logger.setLevel(self.old_level)
        return False


def configure_from_dict(config: dict) -> logging.Logger:
    """从配置字典配置日志

    Args:
        config: 配置字典，支持键：level, format, date_format

    Returns:
        配置好的根 logger
    """
    level = config.get('level', 'INFO')
    log_format = config.get('format')
    date_format = config.get('date_format')

    return setup_logging(level, log_format, date_format)
