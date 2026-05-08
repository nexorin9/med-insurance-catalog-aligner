"""数据加载器测试用例"""
import csv
import json
import os
import sys

import pytest

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(PROJECT_ROOT, 'src')
sys.path.insert(0, SRC_DIR)

from loaders import HisDrugLoader, MedicareDrugLoader


class TestHisDrugLoader:
    """HIS 药品加载器测试"""

    def setup_method(self):
        """每个测试前创建测试数据"""
        self.test_dir = PROJECT_ROOT

    def create_json_file(self, filename, data):
        """创建 JSON 测试文件"""
        filepath = os.path.join(self.test_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)
        return filepath

    def create_csv_file(self, filename, data, fieldnames):
        """创建 CSV 测试文件"""
        filepath = os.path.join(self.test_dir, filename)
        with open(filepath, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
        return filepath

    def teardown_method(self):
        """清理测试文件"""
        for f in ['test_his.json', 'test_his.csv']:
            filepath = os.path.join(self.test_dir, f)
            if os.path.exists(filepath):
                os.remove(filepath)

    def test_load_json(self):
        """测试 JSON 格式加载"""
        data = [
            {'code': 'D001', 'name': '阿莫西林胶囊', 'spec': '0.25g*12粒', 'manufacturer': '扬子江药业'},
            {'code': 'D002', 'name': '布洛芬片', 'spec': '0.2g*20片', 'manufacturer': '拜耳医药'},
        ]
        filepath = self.create_json_file('test_his.json', data)

        loader = HisDrugLoader(filepath)
        drugs = loader.load()

        assert len(drugs) == 2
        assert drugs[0].code == 'D001'
        assert drugs[0].name == '阿莫西林胶囊'
        assert drugs[1].code == 'D002'

    def test_load_csv(self):
        """测试 CSV 格式加载"""
        data = [
            {'code': 'D001', 'name': '阿莫西林胶囊', 'spec': '0.25g*12粒', 'manufacturer': '扬子江药业'},
            {'code': 'D002', 'name': '布洛芬片', 'spec': '0.2g*20片', 'manufacturer': '拜耳医药'},
        ]
        filepath = self.create_csv_file('test_his.csv', data, ['code', 'name', 'spec', 'manufacturer'])

        loader = HisDrugLoader(filepath)
        drugs = loader.load()

        assert len(drugs) == 2
        assert drugs[0].code == 'D001'
        assert drugs[0].name == '阿莫西林胶囊'

    def test_field_mapping_alternate_names(self):
        """测试字段名映射（不同字段名）"""
        data = [
            {'编码': 'D001', '名称': '阿莫西林胶囊', '规格': '0.25g*12粒', '生产企业': '扬子江药业'},
        ]
        filepath = self.create_json_file('test_his.json', data)

        loader = HisDrugLoader(filepath)
        drugs = loader.load()

        assert len(drugs) == 1
        assert drugs[0].code == 'D001'
        assert drugs[0].name == '阿莫西林胶囊'

    def test_skip_invalid_records(self):
        """测试跳过无效记录（缺少 code 或 name）"""
        data = [
            {'code': 'D001', 'name': '阿莫西林胶囊'},
            {'code': '', 'name': '无效记录'},
            {'name': '缺少编码'},
        ]
        filepath = self.create_json_file('test_his.json', data)

        loader = HisDrugLoader(filepath)
        drugs = loader.load()

        assert len(drugs) == 1
        assert drugs[0].code == 'D001'


class TestMedicareDrugLoader:
    """医保目录加载器测试"""

    def setup_method(self):
        """每个测试前创建测试数据"""
        self.test_dir = PROJECT_ROOT

    def create_json_file(self, filename, data):
        """创建 JSON 测试文件"""
        filepath = os.path.join(self.test_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)
        return filepath

    def create_csv_file(self, filename, data, fieldnames):
        """创建 CSV 测试文件"""
        filepath = os.path.join(self.test_dir, filename)
        with open(filepath, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
        return filepath

    def teardown_method(self):
        """清理测试文件"""
        for f in ['test_medicare.json', 'test_medicare.csv']:
            filepath = os.path.join(self.test_dir, f)
            if os.path.exists(filepath):
                os.remove(filepath)

    def test_load_json(self):
        """测试 JSON 格式加载"""
        data = [
            {'code': 'M001', 'name': '阿莫西林胶囊', 'spec': '0.25g*12粒/盒', 'dosage_form': '胶囊剂'},
            {'code': 'M002', 'name': '布洛芬片', 'spec': '0.2g*20片/盒', 'dosage_form': '片剂'},
        ]
        filepath = self.create_json_file('test_medicare.json', data)

        loader = MedicareDrugLoader(filepath)
        drugs = loader.load()

        assert len(drugs) == 2
        assert drugs[0].code == 'M001'
        assert drugs[0].name == '阿莫西林胶囊'
        assert drugs[0].dosage_form == '胶囊剂'

    def test_load_csv(self):
        """测试 CSV 格式加载"""
        data = [
            {'code': 'M001', 'name': '阿莫西林胶囊', 'spec': '0.25g*12粒/盒', 'dosage_form': '胶囊剂'},
            {'code': 'M002', 'name': '布洛芬片', 'spec': '0.2g*20片/盒', 'dosage_form': '片剂'},
        ]
        filepath = self.create_csv_file('test_medicare.csv', data, ['code', 'name', 'spec', 'dosage_form'])

        loader = MedicareDrugLoader(filepath)
        drugs = loader.load()

        assert len(drugs) == 2
        assert drugs[0].code == 'M001'

    def test_chinese_field_names(self):
        """测试中文字段名"""
        data = [
            {'医保编码': 'M001', '药品名称': '阿莫西林胶囊', '规格': '0.25g*12粒/盒', '剂型': '胶囊剂'},
        ]
        filepath = self.create_json_file('test_medicare.json', data)

        loader = MedicareDrugLoader(filepath)
        drugs = loader.load()

        assert len(drugs) == 1
        assert drugs[0].code == 'M001'
        assert drugs[0].name == '阿莫西林胶囊'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
