"""配置管理模块 - 支持 YAML 配置文件加载和命令行参数合并"""
import os
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

import yaml


@dataclass
class DatabaseConfig:
    """数据库配置"""
    path: str = "./data/aligner.db"


@dataclass
class AlignmentConfig:
    """对齐引擎配置"""
    name_threshold: int = 60
    spec_threshold: int = 50
    confidence_threshold: float = 0.5


@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"


@dataclass
class OutputConfig:
    """输出配置"""
    default_format: str = "table"
    show_progress: bool = True


@dataclass
class ApiConfig:
    """API 服务配置"""
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = False


@dataclass
class Config:
    """全局配置"""
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    alignment: AlignmentConfig = field(default_factory=AlignmentConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    api: ApiConfig = field(default_factory=ApiConfig)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Config':
        """从字典创建配置对象"""
        config = cls()
        if 'database' in data:
            config.database = DatabaseConfig(**data['database'])
        if 'alignment' in data:
            config.alignment = AlignmentConfig(**data['alignment'])
        if 'logging' in data:
            config.logging = LoggingConfig(**data['logging'])
        if 'output' in data:
            config.output = OutputConfig(**data['output'])
        if 'api' in data:
            config.api = ApiConfig(**data['api'])
        return config


def load_config(config_path: Optional[str] = None) -> Config:
    """
    加载配置文件

    Args:
        config_path: 配置文件路径，默认为 ./config.yaml

    Returns:
        Config 配置对象
    """
    default_path = os.path.join(os.path.dirname(__file__), '..', 'config.yaml')
    config_path = config_path or os.environ.get('CONFIG_PATH', default_path)

    if not os.path.exists(config_path):
        # 返回默认配置
        return Config()

    with open(config_path, encoding='utf-8') as f:
        data = yaml.safe_load(f)

    return Config.from_dict(data or {})


def merge_config_with_args(config: Config, args: Dict[str, Any]) -> Config:
    """
    将命令行参数合并到配置对象

    Args:
        config: 基础配置对象
        args: 命令行参数字典

    Returns:
        合并后的配置对象
    """
    # 如果有 name_threshold 参数
    if 'name_threshold' in args and args['name_threshold'] is not None:
        config.alignment.name_threshold = args['name_threshold']

    # 如果有 spec_threshold 参数
    if 'spec_threshold' in args and args['spec_threshold'] is not None:
        config.alignment.spec_threshold = args['spec_threshold']

    # 如果有 confidence_threshold 参数
    if 'confidence_threshold' in args and args['confidence_threshold'] is not None:
        config.alignment.confidence_threshold = args['confidence_threshold']

    # 如果有 log_level 参数
    if 'log_level' in args and args['log_level'] is not None:
        config.logging.level = args['log_level']

    return config


# 全局配置实例（延迟加载）
_config_instance: Optional[Config] = None


def get_config(config_path: Optional[str] = None) -> Config:
    """
    获取全局配置实例（单例模式）

    Args:
        config_path: 配置文件路径

    Returns:
        Config 配置对象
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = load_config(config_path)
    return _config_instance


def reset_config():
    """重置全局配置实例（用于测试）"""
    global _config_instance
    _config_instance = None


if __name__ == '__main__':
    # 测试配置加载
    config = load_config()
    print("当前配置:")
    print(f"  数据库路径: {config.database.path}")
    print(f"  名称阈值: {config.alignment.name_threshold}")
    print(f"  规格阈值: {config.alignment.spec_threshold}")
    print(f"  置信度阈值: {config.alignment.confidence_threshold}")
    print(f"  日志级别: {config.logging.level}")
    print(f"  输出格式: {config.output.default_format}")
