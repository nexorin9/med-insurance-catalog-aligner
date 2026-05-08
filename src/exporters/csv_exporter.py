"""CSV 导出器"""
import csv
import os
import sys
from typing import List

# 添加项目根目录到 sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from models import MappingResult


class CsvExporter:
    """CSV 格式导出器"""

    def __init__(self, output_path: str):
        self.output_path = output_path

    def export(self, results: List[MappingResult]) -> int:
        """
        导出对齐结果到 CSV 文件

        Args:
            results: 对齐结果列表

        Returns:
            导出记录数
        """
        with open(self.output_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)

            # 写入表头
            writer.writerow([
                'HIS编码', 'HIS名称', 'HIS规格', 'HIS生产企业',
                '医保编码', '医保名称', '医保规格',
                '置信度', '置信等级',
                '名称相似度', '规格相似度', '企业相似度',
                '是否人工纠正', '纠正后医保编码'
            ])

            # 写入数据
            for r in results:
                writer.writerow([
                    r.his_drug.code,
                    r.his_drug.name,
                    r.his_drug.spec,
                    r.his_drug.manufacturer,
                    r.medicare_drug.code if r.medicare_drug else '',
                    r.medicare_drug.name if r.medicare_drug else '',
                    r.medicare_drug.spec if r.medicare_drug else '',
                    f'{r.confidence:.4f}',
                    r.confidence_level,
                    f'{r.name_similarity:.2f}',
                    f'{r.spec_similarity:.2f}',
                    f'{r.manufacturer_similarity:.2f}',
                    '是' if r.is_manual_corrected else '否',
                    r.corrected_medicare_code or ''
                ])

        return len(results)


def export_to_csv(results: List[MappingResult], output_path: str) -> int:
    """便捷函数：导出到 CSV"""
    exporter = CsvExporter(output_path)
    return exporter.export(results)
