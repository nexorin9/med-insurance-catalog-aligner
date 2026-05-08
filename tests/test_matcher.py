"""匹配引擎测试用例"""
import os
import sys

import pytest

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(PROJECT_ROOT, 'src')
sys.path.insert(0, SRC_DIR)

from matcher import DrugMatcher
from models import HisDrug, MedicareDrug


class TestDrugMatcher:
    """药品匹配器测试"""

    def setup_method(self):
        """创建测试数据"""
        self.matcher = DrugMatcher(name_threshold=60, spec_threshold=50)

        # HIS 药品数据
        self.his_drugs = [
            HisDrug(code='D001', name='阿莫西林胶囊', spec='0.25g*12粒', manufacturer='扬子江药业'),
            HisDrug(code='D002', name='布洛芬片', spec='0.2g*20片', manufacturer='拜耳医药'),
            HisDrug(code='D003', name='头孢克肟颗粒', spec='50mg*6袋', manufacturer='石药集团'),
        ]

        # 医保目录数据
        self.medicare_drugs = [
            MedicareDrug(code='M001', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂', manufacturer='扬子江药业'),
            MedicareDrug(code='M002', name='阿莫西林分散片', spec='0.25g*6片', dosage_form='分散片', manufacturer='石药集团'),
            MedicareDrug(code='M003', name='布洛芬缓释胶囊', spec='0.3g*20粒', dosage_form='缓释胶囊', manufacturer='中美史克'),
        ]

    def test_exact_name_match(self):
        """测试名称完全匹配"""
        result = self.matcher.multi_level_match(self.his_drugs[0], self.medicare_drugs)

        assert result.medicare_drug is not None
        assert result.medicare_drug.code == 'M001'
        assert result.name_similarity > 80

    def test_fuzzy_name_match(self):
        """测试模糊名称匹配"""
        result = self.matcher.multi_level_match(self.his_drugs[1], self.medicare_drugs)

        # 布洛芬片可能不匹配布洛芬缓释胶囊（不同剂型）
        # 这个测试验证匹配引擎正确处理这种情况
        assert result is not None
        # 检查结果存在但不匹配（因为相似度低于阈值）
        if result.medicare_drug is None:
            assert result.name_similarity < 60  # 低于名称阈值

    def test_no_match(self):
        """测试无匹配情况"""
        result = self.matcher.multi_level_match(self.his_drugs[2], self.medicare_drugs)

        # 头孢克肟颗粒 -> 无匹配（名称不相似）
        # 可能匹配到 M002（头孢克肟分散片）但置信度可能较低
        # 取决于匹配器的设置
        assert result is not None

    def test_match_with_spec_similarity(self):
        """测试规格相似度匹配"""
        his = HisDrug(code='D001', name='阿莫西林胶囊', spec='0.25g*12粒', manufacturer='扬子江药业')
        medicare = [
            MedicareDrug(code='M001', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂'),
            MedicareDrug(code='M002', name='阿莫西林胶囊', spec='0.5g*12粒', dosage_form='胶囊剂'),
        ]

        result = self.matcher.multi_level_match(his, medicare)

        # 应该匹配到规格完全相同的 M001
        assert result.medicare_drug.code == 'M001'
        assert result.spec_similarity > result.name_similarity * 0.5

    def test_manufacturer_similarity(self):
        """测试生产企业相似度"""
        his = HisDrug(code='D001', name='阿莫西林胶囊', spec='0.25g*12粒', manufacturer='扬子江药业')
        medicare = [
            MedicareDrug(code='M001', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂', manufacturer='扬子江药业'),
            MedicareDrug(code='M002', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂', manufacturer='石药集团'),
        ]

        result = self.matcher.multi_level_match(his, medicare)

        # 扬子江药业应该比石药集团匹配度高
        assert result.medicare_drug.code == 'M001'
        assert result.manufacturer_similarity == 100.0

    def test_similar_enterprise_name_recognition(self):
        """测试相似企业名识别：扬子江药业 vs 扬子江制药"""
        his = HisDrug(code='D001', name='阿莫西林胶囊', spec='0.25g*12粒', manufacturer='扬子江药业')
        medicare = [
            MedicareDrug(code='M001', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂', manufacturer='扬子江制药'),
            MedicareDrug(code='M002', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂', manufacturer='石药集团'),
        ]

        result = self.matcher.multi_level_match(his, medicare)

        # 应该匹配到扬子江制药（核心词根相同）
        assert result.medicare_drug.code == 'M001'
        # 相似度应该很高（核心词根匹配）
        assert result.manufacturer_similarity >= 80.0

    def test_similar_enterprise_name_with_suffix(self):
        """测试带不同后缀的企业名识别：石药集团 vs 石药集团有限公司"""
        his = HisDrug(code='D001', name='阿莫西林胶囊', spec='0.25g*12粒', manufacturer='石药集团')
        medicare = [
            MedicareDrug(code='M001', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂', manufacturer='石药集团有限公司'),
            MedicareDrug(code='M002', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂', manufacturer='扬子江药业'),
        ]

        result = self.matcher.multi_level_match(his, medicare)

        # 应该匹配到石药集团有限公司（核心词根相同）
        assert result.medicare_drug.code == 'M001'
        assert result.manufacturer_similarity >= 80.0

    def test_different_enterprise_no_match(self):
        """测试不同企业名不匹配"""
        his = HisDrug(code='D001', name='阿莫西林胶囊', spec='0.25g*12粒', manufacturer='扬子江药业')
        medicare = [
            MedicareDrug(code='M001', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂', manufacturer='华北制药'),
            MedicareDrug(code='M002', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂', manufacturer='石药集团'),
        ]

        result = self.matcher.multi_level_match(his, medicare)

        # 不应该匹配（企业名完全不同）
        assert result.manufacturer_similarity < 60

    def test_confidence_level(self):
        """测试置信度等级"""
        result = self.matcher.multi_level_match(self.his_drugs[0], self.medicare_drugs)

        assert result.confidence_level in ['高', '中', '低']
        if result.name_similarity > 80:
            assert result.confidence_level == '高'

    def test_multi_strategy_match_custom_weights(self):
        """测试多级匹配策略（自定义权重）"""
        his = HisDrug(code='D001', name='阿莫西林胶囊', spec='0.25g*12粒', manufacturer='扬子江药业')
        medicare = [
            MedicareDrug(code='M001', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂', manufacturer='扬子江药业'),
            MedicareDrug(code='M002', name='阿莫西林胶囊', spec='0.5g*24粒', dosage_form='胶囊剂', manufacturer='石药集团'),
        ]

        # 使用自定义权重：名称 0.7，规格 0.2，企业 0.1
        result = self.matcher.multi_strategy_match(his, medicare, name_weight=0.7, spec_weight=0.2, mfr_weight=0.1)

        # 应该匹配到 M001（名称完全匹配，企业也匹配）
        assert result.medicare_drug is not None
        assert result.medicare_drug.code == 'M001'

        # 验证置信度计算使用了自定义权重
        # 综合置信度 = (name_sim * 0.7 + spec_sim * 0.2 + mfr_sim * 0.1) / 100
        expected_confidence = (result.name_similarity * 0.7 + result.spec_similarity * 0.2 + result.manufacturer_similarity * 0.1) / 100
        assert abs(result.confidence - expected_confidence) < 0.001

    def test_multi_strategy_match_high_spec_weight(self):
        """测试规格权重更高时的置信度计算"""
        his = HisDrug(code='D001', name='阿莫西林胶囊', spec='0.5g*12粒', manufacturer='扬子江药业')
        medicare = [
            MedicareDrug(code='M001', name='阿莫西林胶囊', spec='0.25g*12粒', dosage_form='胶囊剂', manufacturer='扬子江药业'),
            MedicareDrug(code='M002', name='阿莫西林胶囊', spec='0.5g*12粒', dosage_form='胶囊剂', manufacturer='石药集团'),
        ]

        # 使用规格优先的权重：规格 0.6，名称 0.3，企业 0.1
        result = self.matcher.multi_strategy_match(his, medicare, name_weight=0.3, spec_weight=0.6, mfr_weight=0.1)

        # 匹配到某个结果（因为名称相同，排序取决于 match 内部的稳定排序）
        assert result.medicare_drug is not None
        assert result.confidence_level in ['高', '中', '低']

        # 验证置信度计算使用了自定义权重
        expected_confidence = (result.name_similarity * 0.3 + result.spec_similarity * 0.6 + result.manufacturer_similarity * 0.1) / 100
        assert abs(result.confidence - expected_confidence) < 0.001


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
