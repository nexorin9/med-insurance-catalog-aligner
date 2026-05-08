"""台账存储测试用例"""
import os
import sys
import tempfile

import pytest

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(PROJECT_ROOT, 'src')
sys.path.insert(0, SRC_DIR)

from db.init_db import init_db
from ledger import LedgerStore
from models import HisDrug, MappingResult, MedicareDrug


class TestLedgerStore:
    """台账存储测试"""

    def setup_method(self):
        """创建测试实例"""
        # 创建临时数据库
        self.temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.temp_db.close()
        self.db_path = self.temp_db.name

        # 初始化数据库
        init_db(self.db_path)

        # 创建台账存储实例
        self.ledger = LedgerStore(self.db_path)

        # 创建测试数据
        self.his = HisDrug(code='D001', name='阿莫西林胶囊', spec='0.25g*12粒', manufacturer='扬子江药业')
        self.medicare = MedicareDrug(code='M001', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂')
        self.result = MappingResult(
            his_drug=self.his,
            medicare_drug=self.medicare,
            confidence=0.93,
            confidence_level='高',
            name_similarity=95.0,
            spec_similarity=85.0
        )

    def test_save_mapping(self):
        """测试保存单个映射"""
        record_id = self.ledger.save_mapping(self.result)
        assert record_id > 0

        # 查询验证
        mapping = self.ledger.get_mapping('D001')
        assert mapping is not None
        assert mapping['his_code'] == 'D001'
        assert mapping['medicare_code'] == 'M001'
        assert mapping['confidence'] == 0.93

    def test_get_mapping_not_found(self):
        """测试查询不存在的映射"""
        mapping = self.ledger.get_mapping('NONEXISTENT')
        assert mapping is None

    def test_update_manual_correction(self):
        """测试手动纠正"""
        # 先保存一个映射
        self.ledger.save_mapping(self.result)

        # 手动纠正
        success = self.ledger.update_manual_correction('D001', 'M002')
        assert success is True

        # 验证纠正后的值
        mapping = self.ledger.get_mapping('D001')
        assert mapping['is_manual_corrected'] == 1
        assert mapping['corrected_medicare_code'] == 'M002'

    def test_get_all_mappings(self):
        """测试获取所有映射"""
        # 保存一个映射
        self.ledger.save_mapping(self.result)

        # 获取所有映射
        all_mappings = self.ledger.get_all_mappings()
        assert len(all_mappings) > 0
        assert all(isinstance(m, dict) for m in all_mappings)

    def teardown_method(self):
        """清理临时数据库"""
        import os
        if hasattr(self, 'db_path') and os.path.exists(self.db_path):
            os.unlink(self.db_path)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
