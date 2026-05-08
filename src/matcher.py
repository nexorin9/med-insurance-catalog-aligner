"""模糊匹配引擎 - 使用编辑距离和规格关键词进行药品编码匹配"""
import os
import sys
from typing import List, Tuple

# 添加项目根目录到 sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 尝试导入 rapidfuzz，如果不可用则使用 difflib
try:
    from rapidfuzz import fuzz
    HAS_RAPIDFUZZ = True
except ImportError:
    import difflib
    HAS_RAPIDFUZZ = False

from models import HisDrug, MappingResult, MedicareDrug
from normalizer import DrugNormalizer
from unit_normalizer import UnitNormalizer


class DrugMatcher:
    """药品模糊匹配器"""

    def __init__(self, name_threshold: int = 60, spec_threshold: int = 50):
        """
        初始化匹配器

        Args:
            name_threshold: 名称相似度阈值（0-100）
            spec_threshold: 规格相似度阈值（0-100）
        """
        self.name_threshold = name_threshold
        self.spec_threshold = spec_threshold
        self.normalizer = DrugNormalizer()
        self.unit_normalizer = UnitNormalizer()

    def _calculate_name_similarity(self, name1: str, name2: str) -> float:
        """计算名称相似度"""
        if not name1 or not name2:
            return 0.0

        # 标准化
        n1 = self.normalizer.normalize_drug_name(name1)
        n2 = self.normalizer.normalize_drug_name(name2)

        if HAS_RAPIDFUZZ:
            # 使用 rapidfuzz（更快速准确）
            return fuzz.ratio(n1, n2)
        else:
            # 回退到 difflib
            return difflib.SequenceMatcher(None, n1, n2).ratio() * 100

    def _calculate_spec_similarity(self, spec1: str, spec2: str) -> float:
        """计算规格相似度"""
        if not spec1 or not spec2:
            return 0.0

        # 标准化
        s1 = self.normalizer.normalize_drug_spec(spec1)
        s2 = self.normalizer.normalize_drug_spec(spec2)

        # 检查规格单位是否等价（使用单位标准化器）
        if self.unit_normalizer.are_equivalent(spec1, spec2):
            # 如果单位等价但写法不同，给中等相似度
            if s1 != s2:
                return 75.0

        # 提取规格关键词
        kw1 = set(self.normalizer.extract_spec_keywords(s1))
        kw2 = set(self.normalizer.extract_spec_keywords(s2))

        if not kw1 or not kw2:
            # 如果没有关键词，使用编辑距离
            if HAS_RAPIDFUZZ:
                return fuzz.ratio(s1, s2)
            else:
                return difflib.SequenceMatcher(None, s1, s2).ratio() * 100

        # 计算关键词重叠度
        overlap = len(kw1 & kw2)
        union = len(kw1 | kw2)

        if union == 0:
            return 0.0

        keyword_score = (overlap / union) * 100

        # 也考虑编辑距离作为补充
        if HAS_RAPIDFUZZ:
            edit_score = fuzz.ratio(s1, s2)
        else:
            edit_score = difflib.SequenceMatcher(None, s1, s2).ratio() * 100

        # 综合得分：关键词权重更高
        return keyword_score * 0.6 + edit_score * 0.4

    def _calculate_manufacturer_similarity(self, mfr1: str, mfr2: str) -> float:
        """计算生产企业相似度"""
        if not mfr1 or not mfr2:
            return 0.0

        # 标准化
        m1 = self.normalizer.normalize_manufacturer_name(mfr1)
        m2 = self.normalizer.normalize_manufacturer_name(mfr2)

        if m1 == m2:
            return 100.0

        # 提取核心词根进行比较
        core1 = self.normalizer.extract_company_core(mfr1)
        core2 = self.normalizer.extract_company_core(mfr2)

        # 如果核心词根相同，直接给高相似度
        if core1 and core2 and core1 == core2:
            return 85.0  # 核心词根相同，后缀不同

        # 如果核心词根完全不同，使用编辑距离
        if HAS_RAPIDFUZZ:
            return fuzz.ratio(m1, m2)
        else:
            return difflib.SequenceMatcher(None, m1, m2).ratio() * 100

    def match(self, his_drug: HisDrug, medicare_drugs: List[MedicareDrug]) -> List[Tuple[MedicareDrug, float, float, float]]:
        """
        将一个 HIS 药品与多个医保药品进行匹配

        Args:
            his_drug: HIS 药品
            medicare_drugs: 医保药品列表

        Returns:
            匹配结果列表，按综合得分降序排列
            每项: (medicare_drug, name_sim, spec_sim, mfr_sim)
        """
        results = []

        for med in medicare_drugs:
            name_sim = self._calculate_name_similarity(his_drug.name, med.name)
            spec_sim = self._calculate_spec_similarity(his_drug.spec, med.spec)
            mfr_sim = self._calculate_manufacturer_similarity(his_drug.manufacturer, med.manufacturer)

            # 名称相似度必须达到阈值
            if name_sim >= self.name_threshold:
                results.append((med, name_sim, spec_sim, mfr_sim))

        # 按名称相似度降序排列
        results.sort(key=lambda x: x[1], reverse=True)

        return results

    def multi_strategy_match(self, his_drug: HisDrug, medicare_drugs: List[MedicareDrug],
                              name_weight: float = 0.50,
                              spec_weight: float = 0.35,
                              mfr_weight: float = 0.15) -> MappingResult:
        """
        多级匹配策略（可配置权重）：
        1. 名称优先匹配
        2. 规格次之
        3. 企业补充

        Args:
            his_drug: HIS 药品
            medicare_drugs: 医保药品列表
            name_weight: 名称相似度权重（默认 0.50）
            spec_weight: 规格相似度权重（默认 0.35）
            mfr_weight: 生产企业相似度权重（默认 0.15）

        Returns:
            最优匹配结果
        """
        if not medicare_drugs:
            return MappingResult(
                his_drug=his_drug,
                medicare_drug=None,
                confidence=0.0,
                confidence_level='低',
                name_similarity=0.0,
                spec_similarity=0.0,
                manufacturer_similarity=0.0
            )

        matches = self.match(his_drug, medicare_drugs)

        if not matches:
            return MappingResult(
                his_drug=his_drug,
                medicare_drug=None,
                confidence=0.0,
                confidence_level='低',
                name_similarity=0.0,
                spec_similarity=0.0,
                manufacturer_similarity=0.0
            )

        best_match = matches[0]
        med, name_sim, spec_sim, mfr_sim = best_match

        # 计算综合置信度（使用传入的权重）
        confidence = (name_sim * name_weight + spec_sim * spec_weight + mfr_sim * mfr_weight) / 100

        # 确定置信度等级
        if confidence >= 0.8:
            level = '高'
        elif confidence >= 0.5:
            level = '中'
        else:
            level = '低'

        return MappingResult(
            his_drug=his_drug,
            medicare_drug=med,
            confidence=confidence,
            confidence_level=level,
            name_similarity=name_sim,
            spec_similarity=spec_sim,
            manufacturer_similarity=mfr_sim
        )

    def multi_level_match(self, his_drug: HisDrug, medicare_drugs: List[MedicareDrug]) -> MappingResult:
        """
        多级匹配策略（使用默认权重）：
        1. 名称优先匹配
        2. 规格次之
        3. 企业补充

        返回最优匹配结果
        """
        if not medicare_drugs:
            return MappingResult(
                his_drug=his_drug,
                medicare_drug=None,
                confidence=0.0,
                confidence_level='低',
                name_similarity=0.0,
                spec_similarity=0.0,
                manufacturer_similarity=0.0
            )

        matches = self.match(his_drug, medicare_drugs)

        if not matches:
            return MappingResult(
                his_drug=his_drug,
                medicare_drug=None,
                confidence=0.0,
                confidence_level='低',
                name_similarity=0.0,
                spec_similarity=0.0,
                manufacturer_similarity=0.0
            )

        best_match = matches[0]
        med, name_sim, spec_sim, mfr_sim = best_match

        # 计算综合置信度
        # 名称权重最高（50%），规格次之（35%），企业补充（15%）
        confidence = (name_sim * 0.5 + spec_sim * 0.35 + mfr_sim * 0.15) / 100

        # 确定置信度等级
        if confidence >= 0.8:
            level = '高'
        elif confidence >= 0.5:
            level = '中'
        else:
            level = '低'

        return MappingResult(
            his_drug=his_drug,
            medicare_drug=med,
            confidence=confidence,
            confidence_level=level,
            name_similarity=name_sim,
            spec_similarity=spec_sim,
            manufacturer_similarity=mfr_sim
        )


def create_matcher(name_threshold: int = 60, spec_threshold: int = 50) -> DrugMatcher:
    """便捷函数：创建匹配器"""
    return DrugMatcher(name_threshold, spec_threshold)


if __name__ == '__main__':
    # 测试匹配器
    matcher = DrugMatcher()

    # 创建测试数据
    his_drugs = [
        HisDrug(code='D001', name='阿莫西林胶囊', spec='0.25g*12粒', manufacturer='扬子江药业'),
        HisDrug(code='D002', name='布洛芬片', spec='0.2g*20片', manufacturer='拜耳医药'),
    ]

    medicare_drugs = [
        MedicareDrug(code='M001', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂', manufacturer='扬子江药业'),
        MedicareDrug(code='M002', name='阿莫西林分散片', spec='0.25g*6片', dosage_form='片剂', manufacturer='石药集团'),
        MedicareDrug(code='M003', name='布洛芬缓释胶囊', spec='0.3g*20粒', dosage_form='胶囊剂', manufacturer='中美史克'),
    ]

    for his in his_drugs:
        result = matcher.multi_level_match(his, medicare_drugs)
        print(f"HIS: {his.name} ({his.spec})")
        print(f"匹配: {result.medicare_drug.name if result.medicare_drug else '无'} ({result.medicare_drug.code if result.medicare_drug else 'N/A'})")
        print(f"置信度: {result.confidence:.2f} ({result.confidence_level})")
        print(f"相似度: name={result.name_similarity:.1f}, spec={result.spec_similarity:.1f}, mfr={result.manufacturer_similarity:.1f}")
        print()
