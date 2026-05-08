"""差异报告生成器 - 生成对齐差异报告，标记高/中/低置信度条目分布"""
import os
import sys
from typing import Any, Dict, List

# 添加项目根目录到 sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from .models import MappingResult


class DifferenceReporter:
    """差异报告生成器"""

    def __init__(self):
        """初始化报告生成器"""
        pass

    def generate_report(self, results: List[MappingResult], verbose: bool = False) -> str:
        """
        生成对齐差异报告

        Args:
            results: 对齐结果列表
            verbose: 是否显示详细信息

        Returns:
            报告字符串
        """
        if not results:
            return "无对齐结果"

        # 统计各项数据
        total = len(results)
        high = len([r for r in results if r.confidence_level == '高'])
        medium = len([r for r in results if r.confidence_level == '中'])
        low = len([r for r in results if r.confidence_level == '低'])
        unmatched = len([r for r in results if r.medicare_drug is None])

        # 计算各类型占比
        high_ratio = (high / total * 100) if total > 0 else 0
        medium_ratio = (medium / total * 100) if total > 0 else 0
        low_ratio = (low / total * 100) if total > 0 else 0
        unmatched_ratio = (unmatched / total * 100) if total > 0 else 0

        report_lines = []
        report_lines.append("=" * 60)
        report_lines.append("医保目录对码差异报告")
        report_lines.append("=" * 60)
        report_lines.append(f"总条目数: {total}")
        report_lines.append(f"  高置信度 (≥0.80): {high} ({high_ratio:.1f}%)")
        report_lines.append(f"  中置信度 (0.50-0.79): {medium} ({medium_ratio:.1f}%)")
        report_lines.append(f"  低置信度 (<0.50): {low} ({low_ratio:.1f}%)")
        report_lines.append(f"  未匹配: {unmatched} ({unmatched_ratio:.1f}%)")
        report_lines.append("")

        # 匹配率统计
        matched = total - unmatched
        match_ratio = (matched / total * 100) if total > 0 else 0
        report_lines.append(f"匹配率: {matched}/{total} ({match_ratio:.1f}%)")
        report_lines.append("")

        if verbose:
            # 显示低置信度和未匹配的详细条目
            report_lines.append("-" * 60)
            report_lines.append("低置信度条目 (需要人工确认):")
            report_lines.append("-" * 60)

            low_results = [r for r in results if r.confidence_level == '低']
            for i, r in enumerate(low_results[:20], 1):  # 最多显示20条
                his_name = r.his_drug.name if r.his_drug else "未知"
                medicare_name = r.medicare_drug.name if r.medicare_drug else "无匹配"
                report_lines.append(
                    f"  {i}. HIS: {his_name} -> 医保: {medicare_name} "
                    f"[置信度: {r.confidence:.2f}]"
                )

            if len(low_results) > 20:
                report_lines.append(f"  ... 还有 {len(low_results) - 20} 条低置信度条目")

            report_lines.append("")
            report_lines.append("-" * 60)
            report_lines.append("未匹配条目:")
            report_lines.append("-" * 60)

            unmatched_results = [r for r in results if r.medicare_drug is None]
            for i, r in enumerate(unmatched_results[:20], 1):
                his_name = r.his_drug.name if r.his_drug else "未知"
                report_lines.append(f"  {i}. HIS: {his_name}")

            if len(unmatched_results) > 20:
                report_lines.append(f"  ... 还有 {len(unmatched_results) - 20} 条未匹配条目")

        report_lines.append("")
        report_lines.append("=" * 60)
        report_lines.append("报告生成时间: " + self._get_timestamp())

        return "\n".join(report_lines)

    def get_stats(self, results: List[MappingResult]) -> Dict[str, Any]:
        """
        获取统计信息字典

        Args:
            results: 对齐结果列表

        Returns:
            统计信息字典
        """
        total = len(results)
        if total == 0:
            return {
                'total': 0,
                'high': 0,
                'medium': 0,
                'low': 0,
                'unmatched': 0,
                'high_ratio': 0,
                'medium_ratio': 0,
                'low_ratio': 0,
                'unmatched_ratio': 0,
                'match_ratio': 0
            }

        high = len([r for r in results if r.confidence_level == '高'])
        medium = len([r for r in results if r.confidence_level == '中'])
        low = len([r for r in results if r.confidence_level == '低'])
        unmatched = len([r for r in results if r.medicare_drug is None])
        matched = total - unmatched

        return {
            'total': total,
            'high': high,
            'medium': medium,
            'low': low,
            'unmatched': unmatched,
            'high_ratio': round(high / total * 100, 2),
            'medium_ratio': round(medium / total * 100, 2),
            'low_ratio': round(low / total * 100, 2),
            'unmatched_ratio': round(unmatched / total * 100, 2),
            'match_ratio': round(matched / total * 100, 2)
        }

    def _get_timestamp(self) -> str:
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def export_to_dict(self, results: List[MappingResult]) -> Dict[str, Any]:
        """
        导出为字典格式（便于 JSON 输出）

        Args:
            results: 对齐结果列表

        Returns:
            包含统计信息和详细条目的字典
        """
        stats = self.get_stats(results)

        # 按置信度等级分组
        high_results = []
        medium_results = []
        low_results = []
        unmatched_results = []

        for r in results:
            item = {
                'his_code': r.his_drug.code if r.his_drug else None,
                'his_name': r.his_drug.name if r.his_drug else None,
                'medicare_code': r.medicare_drug.code if r.medicare_drug else None,
                'medicare_name': r.medicare_drug.name if r.medicare_drug else None,
                'confidence': r.confidence,
                'confidence_level': r.confidence_level,
                'match_reasons': r.match_reasons
            }

            if r.confidence_level == '高':
                high_results.append(item)
            elif r.confidence_level == '中':
                medium_results.append(item)
            elif r.confidence_level == '低':
                low_results.append(item)
            else:
                unmatched_results.append(item)

        return {
            'stats': stats,
            'high_confidence': high_results,
            'medium_confidence': medium_results,
            'low_confidence': low_results,
            'unmatched': unmatched_results,
            'generated_at': self._get_timestamp()
        }


def create_reporter() -> DifferenceReporter:
    """便捷函数：创建报告生成器"""
    return DifferenceReporter()


if __name__ == '__main__':
    # 测试报告生成器
    from models import HisDrug, MappingResult, MedicareDrug

    # 创建测试数据
    his_drugs = [
        HisDrug(code='D001', name='阿莫西林胶囊', spec='0.25g*12粒', manufacturer='扬子江药业'),
        HisDrug(code='D002', name='布洛芬片', spec='0.2g*20片', manufacturer='拜耳医药'),
        HisDrug(code='D003', name='头孢克肟颗粒', spec='50mg*6袋', manufacturer='石药集团'),
    ]

    medicare_drugs = [
        MedicareDrug(code='M001', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂', manufacturer='扬子江药业'),
        MedicareDrug(code='M002', name='阿莫西林分散片', spec='0.25g*6片', dosage_form='片剂', manufacturer='石药集团'),
        MedicareDrug(code='M003', name='布洛芬缓释胶囊', spec='0.3g*20粒', dosage_form='胶囊剂', manufacturer='中美史克'),
    ]

    # 创建测试结果
    results = [
        MappingResult(his_drug=his_drugs[0], medicare_drug=medicare_drugs[0],
                      confidence=0.92, confidence_level='高', match_reasons=['名称相同', '规格相似']),
        MappingResult(his_drug=his_drugs[1], medicare_drug=medicare_drugs[2],
                      confidence=0.65, confidence_level='中', match_reasons=['名称相似']),
        MappingResult(his_drug=his_drugs[2], medicare_drug=None,
                      confidence=0.30, confidence_level='低', match_reasons=[]),
    ]

    # 生成报告
    reporter = create_reporter()
    print(reporter.generate_report(results, verbose=True))
