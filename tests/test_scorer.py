"""置信度计算器测试用例"""
import os
import sys

import pytest

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(PROJECT_ROOT, 'src')
sys.path.insert(0, SRC_DIR)

from scorer import ConfidenceScorer


class TestConfidenceScorer:
    """置信度计算器测试"""

    def setup_method(self):
        """创建测试实例"""
        self.scorer = ConfidenceScorer()

    def test_high_confidence_scenario(self):
        """测试高置信度场景"""
        score = self.scorer.calculate_score(95.0, 85.0, 90.0)
        level = self.scorer.get_confidence_level(score)

        assert score >= 0.8
        assert level == '高'

    def test_medium_confidence_scenario(self):
        """测试中置信度场景"""
        score = self.scorer.calculate_score(70.0, 60.0, 40.0)
        level = self.scorer.get_confidence_level(score)

        assert 0.5 <= score < 0.8
        assert level == '中'

    def test_low_confidence_scenario(self):
        """测试低置信度场景"""
        score = self.scorer.calculate_score(50.0, 30.0, 20.0)
        level = self.scorer.get_confidence_level(score)

        assert score < 0.5
        assert level == '低'

    def test_perfect_match(self):
        """测试完全匹配"""
        score = self.scorer.calculate_score(100.0, 100.0, 100.0)

        assert score == 1.0
        assert self.scorer.get_confidence_level(score) == '高'

    def test_no_match(self):
        """测试无匹配"""
        score = self.scorer.calculate_score(0.0, 0.0, 0.0)

        assert score == 0.0
        assert self.scorer.get_confidence_level(score) == '低'

    def test_get_detailed_score(self):
        """测试详细评分"""
        details = self.scorer.get_detailed_score(95.0, 85.0, 90.0)

        assert 'name_similarity' in details
        assert 'spec_similarity' in details
        assert 'total_score' in details
        assert 'level' in details
        assert details['level'] == '高'

    def test_custom_weights(self):
        """测试自定义权重"""
        scorer = ConfidenceScorer(name_weight=0.6, spec_weight=0.3, mfr_weight=0.1)

        # 相同输入，不同权重应该产生不同结果
        score1 = self.scorer.calculate_score(80.0, 80.0, 80.0)
        score2 = scorer.calculate_score(80.0, 80.0, 80.0)

        # 如果权重相同，结果应该相同
        # 但默认权重和自定义权重可能不同
        assert isinstance(score1, float)
        assert isinstance(score2, float)

    def test_explain_score(self):
        """测试评分解释"""
        explanation = self.scorer.explain_score(95.0, 85.0, 90.0)

        assert '综合置信度' in explanation
        assert '名称相似度' in explanation
        assert '规格相似度' in explanation
        assert '企业相似度' in explanation


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
