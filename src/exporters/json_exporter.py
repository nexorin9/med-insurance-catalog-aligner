"""JSON 导出器"""
import json
import os
import sys
from typing import List

# 添加项目根目录到 sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from models import MappingResult


class JsonExporter:
    """JSON 格式导出器"""

    def __init__(self, output_path: str, indent: int = 2):
        self.output_path = output_path
        self.indent = indent

    def export(self, results: List[MappingResult], stats: dict = None) -> int:
        """
        导出对齐结果到 JSON 文件

        Args:
            results: 对齐结果列表
            stats: 统计信息（可选）

        Returns:
            导出记录数
        """
        output = {
            'results': [r.to_dict() for r in results],
            'count': len(results)
        }

        if stats:
            output['stats'] = stats

        with open(self.output_path, 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=self.indent)

        return len(results)


def export_to_json(results: List[MappingResult], output_path: str, stats: dict = None) -> int:
    """便捷函数：导出到 JSON"""
    exporter = JsonExporter(output_path)
    return exporter.export(results, stats)
