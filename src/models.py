"""数据模型定义：HIS药品字典、医保目录、对齐结果"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class HisDrug:
    """HIS药品字典条目"""
    code: str           # HIS药品编码
    name: str           # 药品名称
    spec: str           # 规格
    manufacturer: str   # 生产企业
    unit: str = ""     # 单位
    dosage_form: str = ""  # 剂型

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "name": self.name,
            "spec": self.spec,
            "manufacturer": self.manufacturer,
            "unit": self.unit,
            "dosage_form": self.dosage_form
        }

    def __repr__(self):
        return f"HisDrug(code={self.code!r}, name={self.name!r}, spec={self.spec!r})"


@dataclass
class MedicareDrug:
    """医保目录条目"""
    code: str           # 医保编码
    name: str           # 药品名称
    spec: str           # 规格
    dosage_form: str   # 剂型
    manufacturer: str = ""  # 生产企业
    医保编码: str = ""    # 医保编码（中文键名兼容）
    报销比例: str = ""   # 报销比例

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "name": self.name,
            "spec": self.spec,
            "dosage_form": self.dosage_form,
            "manufacturer": self.manufacturer,
            "医保编码": getattr(self, '医保编码', ''),
            "报销比例": getattr(self, '报销比例', '')
        }

    def __repr__(self):
        return f"MedicareDrug(code={self.code!r}, name={self.name!r}, spec={self.spec!r})"


@dataclass
class MappingResult:
    """对齐结果"""
    his_drug: HisDrug
    medicare_drug: Optional[MedicareDrug]
    confidence: float          # 置信度 0.0-1.0
    confidence_level: str       # 高/中/低
    name_similarity: float     # 名称相似度 0-100
    spec_similarity: float     # 规格相似度 0-100
    manufacturer_similarity: float = 0.0  # 生产企业相似度 0-100
    is_manual_corrected: bool = False  # 是否经过人工纠正
    corrected_medicare_code: Optional[str] = None  # 人工纠正后的医保编码
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        return {
            "his_code": self.his_drug.code,
            "his_name": self.his_drug.name,
            "medicare_code": self.corrected_medicare_code or (self.medicare_drug.code if self.medicare_drug else None),
            "medicare_name": self.medicare_drug.name if self.medicare_drug else None,
            "confidence": self.confidence,
            "confidence_level": self.confidence_level,
            "name_similarity": self.name_similarity,
            "spec_similarity": self.spec_similarity,
            "manufacturer_similarity": self.manufacturer_similarity,
            "is_manual_corrected": self.is_manual_corrected,
            "created_at": self.created_at
        }

    def __repr__(self):
        status = "✓" if self.confidence >= 0.8 else ("~" if self.confidence >= 0.5 else "?")
        medicare_code = self.corrected_medicare_code or (self.medicare_drug.code if self.medicare_drug else "None")
        return f"MappingResult({status} his={self.his_drug.code} -> medicare={medicare_code} conf={self.confidence:.2f})"
