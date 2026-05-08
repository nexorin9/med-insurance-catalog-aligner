"""置信度计算器 - 根据多维度相似度计算综合置信度评分"""
import os
import sys

# 添加项目根目录到 sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)


class ConfidenceScorer:
    """置信度计算器"""

    # 默认权重配置
    DEFAULT_NAME_WEIGHT = 0.50      # 名称相似度权重
    DEFAULT_SPEC_WEIGHT = 0.35       # 规格相似度权重
    DEFAULT_MFR_WEIGHT = 0.15        # 生产企业相似度权重

    # 置信度阈值
    HIGH_THRESHOLD = 0.80            # 高置信度阈值
    MEDIUM_THRESHOLD = 0.50          # 中置信度阈值

    def __init__(self, name_weight: float = None, spec_weight: float = None, mfr_weight: float = None):
        """
        初始化置信度计算器

        Args:
            name_weight: 名称相似度权重
            spec_weight: 规格相似度权重
            mfr_weight: 生产企业相似度权重
        """
        self.name_weight = name_weight if name_weight is not None else self.DEFAULT_NAME_WEIGHT
        self.spec_weight = spec_weight if spec_weight is not None else self.DEFAULT_SPEC_WEIGHT
        self.mfr_weight = mfr_weight if mfr_weight is not None else self.DEFAULT_MFR_WEIGHT

        # 确保权重和为1
        total = self.name_weight + self.spec_weight + self.mfr_weight
        if abs(total - 1.0) > 0.001:
            # 归一化
            self.name_weight /= total
            self.spec_weight /= total
            self.mfr_weight /= total

    def calculate_score(self, name_similarity: float, spec_similarity: float = 0.0,
                       manufacturer_similarity: float = 0.0) -> float:
        """
        计算综合置信度评分

        Args:
            name_similarity: 名称相似度 (0-100)
            spec_similarity: 规格相似度 (0-100)
            manufacturer_similarity: 生产企业相似度 (0-100)

        Returns:
            综合置信度评分 (0.0-1.0)
        """
        # 归一化到 0-1
        name = name_similarity / 100.0
        spec = spec_similarity / 100.0
        mfr = manufacturer_similarity / 100.0

        # 加权求和
        score = (name * self.name_weight +
                 spec * self.spec_weight +
                 mfr * self.mfr_weight)

        return round(score, 4)

    def get_confidence_level(self, confidence: float) -> str:
        """
        根据置信度评分获取置信度等级

        Args:
            confidence: 置信度评分 (0.0-1.0)

        Returns:
            置信度等级: 高/中/低
        """
        if confidence >= self.HIGH_THRESHOLD:
            return '高'
        elif confidence >= self.MEDIUM_THRESHOLD:
            return '中'
        else:
            return '低'

    def get_detailed_score(self, name_similarity: float, spec_similarity: float = 0.0,
                          manufacturer_similarity: float = 0.0) -> dict:
        """
        获取详细的置信度评分信息

        Args:
            name_similarity: 名称相似度 (0-100)
            spec_similarity: 规格相似度 (0-100)
            manufacturer_similarity: 生产企业相似度 (0-100)

        Returns:
            包含各项得分和综合评分的字典
        """
        score = self.calculate_score(name_similarity, spec_similarity, manufacturer_similarity)
        level = self.get_confidence_level(score)

        return {
            'name_similarity': name_similarity,
            'spec_similarity': spec_similarity,
            'manufacturer_similarity': manufacturer_similarity,
            'weighted_name': (name_similarity / 100.0) * self.name_weight,
            'weighted_spec': (spec_similarity / 100.0) * self.spec_weight,
            'weighted_mfr': (manufacturer_similarity / 100.0) * self.mfr_weight,
            'total_score': score,
            'level': level
        }

    def explain_score(self, name_similarity: float, spec_similarity: float = 0.0,
                     manufacturer_similarity: float = 0.0) -> str:
        """
        生成置信度评分解释

        Args:
            name_similarity: 名称相似度 (0-100)
            spec_similarity: 规格相似度 (0-100)
            manufacturer_similarity: 生产企业相似度 (0-100)

        Returns:
            解释字符串
        """
        details = self.get_detailed_score(name_similarity, spec_similarity, manufacturer_similarity)

        return (
            f"综合置信度: {details['total_score']:.2f} ({details['level']})\n"
            f"  - 名称相似度: {details['name_similarity']:.1f} (权重 {self.name_weight:.0%}, 贡献 {details['weighted_name']:.2f})\n"
            f"  - 规格相似度: {details['spec_similarity']:.1f} (权重 {self.spec_weight:.0%}, 贡献 {details['weighted_spec']:.2f})\n"
            f"  - 企业相似度: {details['manufacturer_similarity']:.1f} (权重 {self.mfr_weight:.0%}, 贡献 {details['weighted_mfr']:.2f})"
        )


def create_scorer(name_weight: float = None, spec_weight: float = None,
                 mfr_weight: float = None) -> ConfidenceScorer:
    """便捷函数：创建置信度计算器"""
    return ConfidenceScorer(name_weight, spec_weight, mfr_weight)


if __name__ == '__main__':
    # 测试置信度计算器
    scorer = ConfidenceScorer()

    test_cases = [
        (95.0, 85.0, 90.0),   # 高相似度
        (70.0, 60.0, 40.0),   # 中相似度
        (50.0, 30.0, 20.0),   # 低相似度
        (100.0, 100.0, 100.0), # 完全匹配
        (0.0, 0.0, 0.0),      # 无相似
    ]

    print("置信度计算器测试")
    print("=" * 50)

    for name_sim, spec_sim, mfr_sim in test_cases:
        score = scorer.calculate_score(name_sim, spec_sim, mfr_sim)
        level = scorer.get_confidence_level(score)
        print(f"名称={name_sim:.0f}, 规格={spec_sim:.0f}, 企业={mfr_sim:.0f}")
        print(f"  -> 综合评分: {score:.2f} ({level})")
        print()
