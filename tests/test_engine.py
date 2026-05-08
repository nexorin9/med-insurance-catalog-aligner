"""引擎集成测试用例"""
import json
import os
import sys

import pytest

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(PROJECT_ROOT, 'src')
sys.path.insert(0, SRC_DIR)

from engine import AlignmentEngine
from models import HisDrug, MappingResult, MedicareDrug


class TestAlignmentEngine:
    """对齐引擎集成测试"""

    def setup_method(self):
        """创建测试数据"""
        self.engine = AlignmentEngine()

        # HIS 药品
        self.his_drugs = [
            HisDrug(code='D001', name='阿莫西林胶囊', spec='0.25g*12粒', manufacturer='扬子江药业'),
            HisDrug(code='D002', name='布洛芬片', spec='0.2g*20片', manufacturer='拜耳医药'),
            HisDrug(code='D003', name='头孢克肟颗粒', spec='50mg*6袋', manufacturer='石药集团'),
        ]

        # 医保目录
        self.medicare_drugs = [
            MedicareDrug(code='M001', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂', manufacturer='扬子江药业'),
            MedicareDrug(code='M002', name='布洛芬片', spec='0.2g*20片/盒', dosage_form='片剂', manufacturer='拜耳医药'),
            MedicareDrug(code='M003', name='头孢克肟颗粒', spec='50mg*6袋/盒', dosage_form='颗粒剂', manufacturer='石药集团'),
        ]

    def test_align_all(self):
        """测试 align_all 方法"""
        results = self.engine.align_all(self.his_drugs, self.medicare_drugs)

        assert len(results) == 3
        assert all(isinstance(r, MappingResult) for r in results)

    def test_align_single(self):
        """测试 align_single 方法"""
        result = self.engine.align_single(self.his_drugs[0], self.medicare_drugs)

        assert isinstance(result, MappingResult)
        assert result.his_drug.code == 'D001'
        assert result.medicare_drug.code == 'M001'

    def test_filter_by_threshold(self):
        """测试 filter_by_threshold 方法"""
        results = self.engine.align_all(self.his_drugs, self.medicare_drugs)

        # 过滤高置信度
        high_conf = self.engine.filter_by_threshold(results, threshold=0.8, level='高')
        assert all(r.confidence >= 0.8 for r in high_conf)

    def test_empty_his_drugs(self):
        """测试空 HIS 药品列表"""
        results = self.engine.align_all([], self.medicare_drugs)
        assert len(results) == 0

    def test_empty_medicare_drugs(self):
        """测试空医保目录列表"""
        results = self.engine.align_all(self.his_drugs, [])
        assert len(results) == 3
        # 所有结果应该未匹配
        assert all(r.medicare_drug is None for r in results)

    def test_get_stats(self):
        """测试 get_stats 方法"""
        results = self.engine.align_all(self.his_drugs, self.medicare_drugs)
        stats = self.engine.get_stats(results)

        assert 'total' in stats
        assert 'high' in stats
        assert 'medium' in stats
        assert 'low' in stats
        assert stats['total'] == 3

    def test_align_from_files(self):
        """测试 align_from_files 方法"""
        # 创建临时测试文件
        his_file = os.path.join(PROJECT_ROOT, 'test_engine_his.json')
        medicare_file = os.path.join(PROJECT_ROOT, 'test_engine_medicare.json')

        with open(his_file, 'w', encoding='utf-8') as f:
            json.dump([
                {'code': 'D001', 'name': '阿莫西林胶囊', 'spec': '0.25g*12粒', 'manufacturer': '扬子江药业'}
            ], f, ensure_ascii=False)

        with open(medicare_file, 'w', encoding='utf-8') as f:
            json.dump([
                {'code': 'M001', 'name': '阿莫西林胶囊', 'spec': '0.25g*12粒/盒', 'dosage_form': '胶囊剂'}
            ], f, ensure_ascii=False)

        try:
            results = self.engine.align_from_files(his_file, medicare_file)
            assert len(results) == 1
            assert results[0].his_drug.code == 'D001'
        finally:
            os.remove(his_file)
            os.remove(medicare_file)

    def test_incremental_align(self):
        """测试增量对齐方法"""
        import tempfile

        from ledger import LedgerStore

        # 创建临时数据库
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            temp_db = f.name

        try:
            # 初始化台账
            from db.init_db import init_db
            init_db(temp_db)

            # 创建台账并保存初始数据
            ledger = LedgerStore(temp_db)

            # 创建并保存初始对齐结果
            his_drug = HisDrug(code='D001', name='阿莫西林胶囊', spec='0.25g*12粒', manufacturer='扬子江药业')
            medicare_drug = MedicareDrug(code='M001', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂')
            result = MappingResult(
                his_drug=his_drug,
                medicare_drug=medicare_drug,
                confidence=0.95,
                confidence_level='高',
                name_similarity=100.0,
                spec_similarity=85.0
            )
            ledger.save_mapping(result)

            # 创建新的 HIS 文件（只包含新药品）
            his_file = os.path.join(PROJECT_ROOT, 'test_incremental_his.json')
            medicare_file = os.path.join(PROJECT_ROOT, 'test_incremental_medicare.json')

            with open(his_file, 'w', encoding='utf-8') as f:
                json.dump([
                    {'code': 'D001', 'name': '阿莫西林胶囊', 'spec': '0.25g*12粒', 'manufacturer': '扬子江药业'},
                    {'code': 'D004', 'name': '维生素C片', 'spec': '0.1g*30片', 'manufacturer': '华中药业'}
                ], f, ensure_ascii=False)

            with open(medicare_file, 'w', encoding='utf-8') as f:
                json.dump([
                    {'code': 'M001', 'name': '阿莫西林胶囊', 'spec': '0.25g*12粒/盒', 'dosage_form': '胶囊剂'},
                    {'code': 'M004', 'name': '维生素C片', 'spec': '0.1g*30片/盒', 'dosage_form': '片剂', 'manufacturer': '华中药业'}
                ], f, ensure_ascii=False)

            try:
                # 执行增量对齐
                results = self.engine.incremental_align(his_file, medicare_file, ledger, show_progress=False)

                # 应该只返回新增的 D004 对齐结果（因为 D001 已在台账中）
                assert len(results) == 1
                assert results[0].his_drug.code == 'D004'
            finally:
                os.remove(his_file)
                os.remove(medicare_file)
        finally:
            os.unlink(temp_db)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
