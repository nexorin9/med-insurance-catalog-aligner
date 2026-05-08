"""医保目录加载器"""
import csv
import json
import os
import sys
from pathlib import Path
from typing import List

# 添加项目根目录到 sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from models import MedicareDrug


class MedicareDrugLoader:
    """医保目录加载器，支持JSON和CSV格式"""

    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self._validate_path()

    def _validate_path(self):
        if not self.file_path.exists():
            raise FileNotFoundError(f"医保目录文件不存在: {self.file_path}")

    def load(self) -> List[MedicareDrug]:
        """加载医保目录数据"""
        suffix = self.file_path.suffix.lower()

        if suffix == '.json':
            return self._load_json()
        elif suffix in ('.csv', '.txt'):
            return self._load_csv()
        else:
            raise ValueError(f"不支持的文件格式: {suffix}，仅支持 JSON/CSV")

    def _load_json(self) -> List[MedicareDrug]:
        """从JSON文件加载"""
        with open(self.file_path, encoding='utf-8') as f:
            data = json.load(f)

        drugs = []
        for item in data:
            # 支持多种字段映射
            code = item.get('code') or item.get('医保编码') or item.get('medicare_code')
            name = item.get('name') or item.get('药品名称') or item.get('名称')
            spec = item.get('spec') or item.get('规格') or item.get('specification')
            dosage_form = item.get('dosage_form') or item.get('剂型', '')
            manufacturer = item.get('manufacturer') or item.get('生产企业') or item.get('厂家', '')

            if not code or not name:
                continue

            drugs.append(MedicareDrug(
                code=str(code),
                name=str(name).strip(),
                spec=str(spec).strip() if spec else '',
                dosage_form=str(dosage_form).strip() if dosage_form else '',
                manufacturer=str(manufacturer).strip() if manufacturer else ''
            ))

        return drugs

    def _load_csv(self) -> List[MedicareDrug]:
        """从CSV文件加载"""
        drugs = []

        with open(self.file_path, encoding='utf-8') as f:
            # 检测是否有BOM
            sample = f.read(3)
            f.seek(0)
            if sample == '\ufeff':
                # 跳过BOM
                f.read(1)

            reader = csv.DictReader(f)
            for row in reader:
                # 尝试多种可能的字段名
                code = row.get('code') or row.get('医保编码') or row.get('medicare_code')
                name = row.get('name') or row.get('药品名称') or row.get('名称')
                spec = row.get('spec') or row.get('规格') or row.get('specification')
                dosage_form = row.get('dosage_form') or row.get('剂型', '')
                manufacturer = row.get('manufacturer') or row.get('生产企业') or row.get('厂家', '')

                if not code or not name:
                    continue

                drugs.append(MedicareDrug(
                    code=str(code).strip(),
                    name=str(name).strip(),
                    spec=str(spec).strip() if spec else '',
                    dosage_form=str(dosage_form).strip() if dosage_form else '',
                    manufacturer=str(manufacturer).strip() if manufacturer else ''
                ))

        return drugs


def load_medicare_drugs(file_path: str) -> List[MedicareDrug]:
    """便捷函数：从文件加载医保目录数据"""
    loader = MedicareDrugLoader(file_path)
    return loader.load()
