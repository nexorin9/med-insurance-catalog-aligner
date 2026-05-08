"""对齐引擎主流程 - 串联加载器、标准化器、匹配器、计算器"""
import os
import sys
from typing import Callable, List, Optional

# 添加项目根目录到 sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from tqdm import tqdm

from src.loaders import HisDrugLoader, MedicareDrugLoader
from src.matcher import DrugMatcher
from src.models import HisDrug, MappingResult, MedicareDrug
from src.scorer import ConfidenceScorer


class AlignmentEngine:
    """对齐引擎 - 串联整个对齐流程"""

    def __init__(self,
                 name_threshold: int = 60,
                 spec_threshold: int = 50,
                 confidence_threshold: float = 0.0):
        """
        初始化对齐引擎

        Args:
            name_threshold: 名称相似度阈值
            spec_threshold: 规格相似度阈值
            confidence_threshold: 置信度阈值，低于此值的结果会被过滤
        """
        self.name_threshold = name_threshold
        self.spec_threshold = spec_threshold
        self.confidence_threshold = confidence_threshold

        # 初始化各组件
        self.matcher = DrugMatcher(name_threshold, spec_threshold)
        self.scorer = ConfidenceScorer()

    def load_his_drugs(self, file_path: str) -> List[HisDrug]:
        """加载 HIS 药品数据"""
        loader = HisDrugLoader(file_path)
        return loader.load()

    def load_medicare_drugs(self, file_path: str) -> List[MedicareDrug]:
        """加载医保目录数据"""
        loader = MedicareDrugLoader(file_path)
        return loader.load()

    def align_single(self, his_drug: HisDrug, medicare_drugs: List[MedicareDrug]) -> MappingResult:
        """
        对齐单个 HIS 药品

        Args:
            his_drug: HIS 药品
            medicare_drugs: 医保药品列表

        Returns:
            对齐结果
        """
        return self.matcher.multi_level_match(his_drug, medicare_drugs)

    def align_all(self, his_drugs: List[HisDrug], medicare_drugs: List[MedicareDrug],
                  progress_callback: Optional[Callable[[int, int], None]] = None,
                  show_progress: bool = False) -> List[MappingResult]:
        """
        批量对齐所有 HIS 药品

        Args:
            his_drugs: HIS 药品列表
            medicare_drugs: 医保药品列表
            progress_callback: 进度回调函数 (current, total)
            show_progress: 是否显示进度条

        Returns:
            对齐结果列表
        """
        results = []
        total = len(his_drugs)

        # 创建进度迭代器
        if show_progress:
            iterator = tqdm(his_drugs, desc="对齐药品", unit="条")
        else:
            iterator = his_drugs

        for i, his_drug in enumerate(iterator):
            result = self.align_single(his_drug, medicare_drugs)

            # 按置信度过滤
            if result.confidence >= self.confidence_threshold:
                results.append(result)

            if progress_callback and not show_progress:
                progress_callback(i + 1, total)

        return results

    def filter_by_threshold(self, results: List[MappingResult],
                           threshold: float = 0.5,
                           level: Optional[str] = None) -> List[MappingResult]:
        """
        按置信度阈值和等级过滤结果

        Args:
            results: 对齐结果列表
            threshold: 置信度阈值
            level: 置信度等级（高/中/低），如果为 None 则不按等级过滤

        Returns:
            过滤后的结果列表
        """
        filtered = [r for r in results if r.confidence >= threshold]

        if level:
            filtered = [r for r in filtered if r.confidence_level == level]

        return filtered

    def get_stats(self, results: List[MappingResult]) -> dict:
        """
        获取对齐结果统计信息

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
                'unmatched': 0
            }

        high = len([r for r in results if r.confidence_level == '高'])
        medium = len([r for r in results if r.confidence_level == '中'])
        low = len([r for r in results if r.confidence_level == '低'])
        unmatched = len([r for r in results if r.medicare_drug is None])

        return {
            'total': total,
            'high': high,
            'medium': medium,
            'low': low,
            'unmatched': unmatched,
            'high_ratio': high / total if total > 0 else 0,
            'match_ratio': (total - unmatched) / total if total > 0 else 0
        }

    def align_from_files(self, his_file: str, medicare_file: str,
                        progress_callback: Optional[Callable[[int, int], None]] = None,
                        show_progress: bool = False) -> List[MappingResult]:
        """
        从文件加载数据并对齐

        Args:
            his_file: HIS 药品文件路径
            medicare_file: 医保目录文件路径
            progress_callback: 进度回调函数
            show_progress: 是否显示进度条

        Returns:
            对齐结果列表
        """
        # 加载数据
        his_drugs = self.load_his_drugs(his_file)
        medicare_drugs = self.load_medicare_drugs(medicare_file)

        # 执行对齐
        return self.align_all(his_drugs, medicare_drugs, progress_callback, show_progress)

    def incremental_align(self,
                         his_file: str,
                         medicare_file: str,
                         ledger: 'LedgerStore',
                         show_progress: bool = False) -> List[MappingResult]:
        """
        增量对齐 - 仅处理新增或变化的条目

        Args:
            his_file: HIS 药品文件路径
            medicare_file: 医保目录文件路径
            ledger: 台账存储实例（用于查询已有映射）
            show_progress: 是否显示进度条

        Returns:
            新增的对齐结果列表
        """
        # 加载数据
        his_drugs = self.load_his_drugs(his_file)
        medicare_drugs = self.load_medicare_drugs(medicare_file)

        # 获取已有的 HIS 药品编码集合
        existing_mappings = ledger.get_all_mappings()
        existing_his_codes = {row['his_code'] for row in existing_mappings}

        # 过滤出新的 HIS 药品
        new_his_drugs = [d for d in his_drugs if d.code not in existing_his_codes]

        # 获取已有的 Medicare 编码集合（用于检测医保目录变化）
        existing_medicare_codes = set()
        for row in existing_mappings:
            if row['medicare_code']:
                existing_medicare_codes.add(row['medicare_code'])

        # 检测 Medicare 目录中新增的编码
        current_medicare_codes = {d.code for d in medicare_drugs}
        new_medicare_codes = current_medicare_codes - existing_medicare_codes

        # 如果有新的 Medicare 条目，需要重新对齐所有 HIS（因为可能产生新的匹配）
        if new_medicare_codes:
            # 重新对齐所有 HIS 药品，但过滤掉已处理的
            all_results = self.align_all(his_drugs, medicare_drugs, show_progress=show_progress)
            # 过滤掉已有映射的 HIS 药品编码，只返回新的
            results = [r for r in all_results if r.his_drug.code not in existing_his_codes]
        else:
            # 只对齐新的 HIS 药品
            results = self.align_all(new_his_drugs, medicare_drugs, show_progress=show_progress)

        return results


def create_engine(name_threshold: int = 60, spec_threshold: int = 50,
                 confidence_threshold: float = 0.0) -> AlignmentEngine:
    """便捷函数：创建对齐引擎"""
    return AlignmentEngine(name_threshold, spec_threshold, confidence_threshold)


if __name__ == '__main__':
    # 测试对齐引擎
    import json

    # 创建测试数据
    his_drugs = [
        {'code': 'D001', 'name': '阿莫西林胶囊', 'spec': '0.25g*12粒', 'manufacturer': '扬子江药业'},
        {'code': 'D002', 'name': '布洛芬片', 'spec': '0.2g*20片', 'manufacturer': '拜耳医药'},
        {'code': 'D003', 'name': '头孢克肟颗粒', 'spec': '50mg*6袋', 'manufacturer': '石药集团'},
    ]

    medicare_drugs = [
        {'code': 'M001', 'name': '阿莫西林胶囊', 'spec': '0.25g*12粒/盒', 'dosage_form': '胶囊剂', 'manufacturer': '扬子江药业'},
        {'code': 'M002', 'name': '阿莫西林分散片', 'spec': '0.25g*6片', 'dosage_form': '片剂', 'manufacturer': '石药集团'},
        {'code': 'M003', 'name': '布洛芬缓释胶囊', 'spec': '0.3g*20粒', 'dosage_form': '胶囊剂', 'manufacturer': '中美史克'},
    ]

    # 写入临时测试文件
    with open('test_his.json', 'w', encoding='utf-8') as f:
        json.dump(his_drugs, f, ensure_ascii=False, indent=2)

    with open('test_medicare.json', 'w', encoding='utf-8') as f:
        json.dump(medicare_drugs, f, ensure_ascii=False, indent=2)

    # 测试引擎
    engine = create_engine()

    def progress(current, total):
        print(f"进度: {current}/{total}")

    results = engine.align_from_files('test_his.json', 'test_medicare.json', progress)
    stats = engine.get_stats(results)

    print("\n对齐结果统计:")
    for key, value in stats.items():
        print(f"  {key}: {value}")

    print("\n详细结果:")
    for r in results:
        print(f"  {r.his_drug.name} -> {r.medicare_drug.name if r.medicare_drug else '无'} ({r.confidence:.2f}, {r.confidence_level})")

    # 清理测试文件
    os.remove('test_his.json')
    os.remove('test_medicare.json')
