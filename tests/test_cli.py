"""CLI 测试用例"""
import json
import os
import subprocess
import sys

import pytest

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(PROJECT_ROOT, 'src')
CLI_PY = os.path.join(SRC_DIR, 'cli.py')


class TestCLI:
    """CLI 测试类"""

    def setup_method(self):
        """每个测试方法前创建测试数据"""
        # 创建测试用的 HIS 数据
        self.his_data = [
            {'code': 'D001', 'name': '阿莫西林胶囊', 'spec': '0.25g*12粒', 'manufacturer': '扬子江药业'},
            {'code': 'D002', 'name': '布洛芬片', 'spec': '0.2g*20片', 'manufacturer': '拜耳医药'},
        ]

        # 创建测试用的医保目录数据
        self.medicare_data = [
            {'code': 'M001', 'name': '阿莫西林胶囊', 'spec': '0.25g*12粒/盒', 'dosage_form': '胶囊剂'},
            {'code': 'M002', 'name': '布洛芬片', 'spec': '0.2g*20片/盒', 'dosage_form': '片剂'},
        ]

        # 临时文件路径
        self.his_file = os.path.join(PROJECT_ROOT, 'test_his.json')
        self.medicare_file = os.path.join(PROJECT_ROOT, 'test_medicare.json')

    def teardown_method(self):
        """每个测试方法后清理临时文件"""
        for f in [self.his_file, self.medicare_file]:
            if os.path.exists(f):
                os.remove(f)

    def write_test_files(self):
        """写入测试文件"""
        with open(self.his_file, 'w', encoding='utf-8') as f:
            json.dump(self.his_data, f, ensure_ascii=False)
        with open(self.medicare_file, 'w', encoding='utf-8') as f:
            json.dump(self.medicare_data, f, ensure_ascii=False)

    def run_cli(self, args):
        """运行 CLI 命令"""
        env = os.environ.copy()
        # 确保使用项目根目录的 src，而不是 sys.path 中其他项目的 src
        env['PYTHONPATH'] = PROJECT_ROOT
        cmd = [sys.executable, CLI_PY] + args
        result = subprocess.run(
            cmd,
            capture_output=True,
            cwd=PROJECT_ROOT,
            env=env
        )
        # Handle encoding on Windows
        try:
            stdout = result.stdout.decode('utf-8', errors='replace') if result.stdout else ''
            stderr = result.stderr.decode('utf-8', errors='replace') if result.stderr else ''
        except Exception:
            stdout = ''
            stderr = ''
        result.stdout_text = stdout
        result.stderr_text = stderr
        return result

    def test_align_command(self):
        """测试 align 命令"""
        self.write_test_files()

        result = self.run_cli([
            'align',
            '--his-input', self.his_file,
            '--medicare-input', self.medicare_file,
            '--threshold', '0.5',
            '--format', 'table'
        ])

        assert result.returncode == 0, f"CLI failed with stderr: {result.stderr_text}"
        assert '对齐完成' in result.stdout_text
        assert '阿莫西林胶囊' in result.stdout_text

    def test_stats_command(self):
        """测试 stats 命令"""
        self.write_test_files()

        result = self.run_cli([
            'stats',
            '--his-input', self.his_file,
            '--medicare-input', self.medicare_file
        ])

        assert result.returncode == 0, f"CLI failed with stderr: {result.stderr_text}"
        assert 'HIS 药品数量' in result.stdout_text
        assert '医保目录数量' in result.stdout_text

    def test_align_with_json_output(self):
        """测试 align 命令 JSON 输出"""
        self.write_test_files()

        result = self.run_cli([
            'align',
            '--his-input', self.his_file,
            '--medicare-input', self.medicare_file,
            '--format', 'json'
        ])

        assert result.returncode == 0, f"CLI failed with stderr: {result.stderr_text}"
        assert 'stats' in result.stdout_text or 'results' in result.stdout_text

    def test_align_with_csv_output(self):
        """测试 align 命令 CSV 输出"""
        self.write_test_files()

        result = self.run_cli([
            'align',
            '--his-input', self.his_file,
            '--medicare-input', self.medicare_file,
            '--format', 'csv'
        ])

        assert result.returncode == 0, f"CLI failed with stderr: {result.stderr_text}"
        assert 'his_code' in result.stdout_text.lower() or 'HIS' in result.stdout_text

    def test_query_command(self):
        """测试 query 命令"""
        result = self.run_cli(['query', '--his-code', 'D001'])

        assert result.returncode == 0, f"CLI failed with stderr: {result.stderr_text}"
        assert 'D001' in result.stdout_text or '查询' in result.stdout_text


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
