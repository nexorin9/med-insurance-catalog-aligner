"""API 接口测试用例"""
import json
import os
import sys

import pytest

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(PROJECT_ROOT, 'src')
sys.path.insert(0, SRC_DIR)

from fastapi.testclient import TestClient

import api


class TestAPI:
    """API 接口测试"""

    def setup_method(self):
        """创建测试客户端"""
        # 初始化引擎（模拟 startup 事件）
        api.engine = api.AlignmentEngine()
        self.client = TestClient(api.app)

        # 测试数据
        self.his_data = [
            {'code': 'D001', 'name': '阿莫西林胶囊', 'spec': '0.25g*12粒', 'manufacturer': '扬子江药业'},
        ]
        self.medicare_data = [
            {'code': 'M001', 'name': '阿莫西林胶囊', 'spec': '0.25g*12粒/盒', 'dosage_form': '胶囊剂'},
        ]

    def test_root(self):
        """测试根路径"""
        response = self.client.get('/')
        assert response.status_code == 200
        data = response.json()
        assert 'name' in data
        assert 'version' in data

    def test_health_check(self):
        """测试健康检查"""
        response = self.client.get('/health')
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'ok'
        assert data['engine'] == 'initialized'
        assert 'database' in data

    def test_stats_endpoint(self):
        """测试 /stats 端点（需要文件路径）"""
        # 创建临时测试文件
        his_file = os.path.join(PROJECT_ROOT, 'test_api_his.json')
        medicare_file = os.path.join(PROJECT_ROOT, 'test_api_medicare.json')

        with open(his_file, 'w', encoding='utf-8') as f:
            json.dump(self.his_data, f, ensure_ascii=False)
        with open(medicare_file, 'w', encoding='utf-8') as f:
            json.dump(self.medicare_data, f, ensure_ascii=False)

        try:
            response = self.client.get(f'/stats?his_input={his_file}&medicare_input={medicare_file}')
            assert response.status_code == 200
            data = response.json()
            assert 'his_count' in data
            assert 'medicare_count' in data
        finally:
            os.remove(his_file)
            os.remove(medicare_file)

    def test_query_endpoint(self):
        """测试 /query/{his_code} 端点"""
        response = self.client.get('/query/D001')
        assert response.status_code == 200
        data = response.json()
        assert 'his_code' in data


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
