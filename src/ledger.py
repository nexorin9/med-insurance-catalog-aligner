"""台账存储模块 - 将对齐结果存储到 SQLite 台账"""
import os
import sys
from typing import Dict, List, Optional

# 添加项目根目录到 sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from db.init_db import get_db_connection
from models import HisDrug, MappingResult


class LedgerStore:
    """台账存储"""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path

    def _get_conn(self):
        return get_db_connection(self.db_path)

    def save_mapping(self, result: MappingResult) -> int:
        """
        保存对齐结果到台账

        Args:
            result: 对齐结果

        Returns:
            插入记录的 ID
        """
        conn = self._get_conn()
        try:
            cursor = conn.execute("""
                INSERT INTO mapping_results (
                    his_code, medicare_code, confidence, confidence_level,
                    name_similarity, spec_similarity, manufacturer_similarity,
                    is_manual_corrected, corrected_medicare_code
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                result.his_drug.code,
                result.medicare_drug.code if result.medicare_drug else None,
                result.confidence,
                result.confidence_level,
                result.name_similarity,
                result.spec_similarity,
                result.manufacturer_similarity,
                1 if result.is_manual_corrected else 0,
                result.corrected_medicare_code
            ))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def save_batch(self, results: List[MappingResult]) -> int:
        """
        批量保存对齐结果

        Args:
            results: 对齐结果列表

        Returns:
            插入记录数
        """
        conn = self._get_conn()
        try:
            count = 0
            for result in results:
                conn.execute("""
                    INSERT INTO mapping_results (
                        his_code, medicare_code, confidence, confidence_level,
                        name_similarity, spec_similarity, manufacturer_similarity,
                        is_manual_corrected, corrected_medicare_code
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    result.his_drug.code,
                    result.medicare_drug.code if result.medicare_drug else None,
                    result.confidence,
                    result.confidence_level,
                    result.name_similarity,
                    result.spec_similarity,
                    result.manufacturer_similarity,
                    1 if result.is_manual_corrected else 0,
                    result.corrected_medicare_code
                ))
                count += 1
            conn.commit()
            return count
        finally:
            conn.close()

    def get_mapping(self, his_code: str) -> Optional[Dict]:
        """
        查询指定 HIS 药品的对齐结果

        Args:
            his_code: HIS 药品编码

        Returns:
            对齐结果字典，未找到返回 None
        """
        conn = self._get_conn()
        try:
            cursor = conn.execute("""
                SELECT * FROM mapping_results WHERE his_code = ?
            """, (his_code,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_history(self, his_code: str) -> List[Dict]:
        """
        查询指定 HIS 药品的对齐历史

        Args:
            his_code: HIS 药品编码

        Returns:
            历史记录列表
        """
        conn = self._get_conn()
        try:
            cursor = conn.execute("""
                SELECT * FROM mapping_history
                WHERE his_code = ?
                ORDER BY changed_at DESC
            """, (his_code,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def update_manual_correction(self, his_code: str, corrected_medicare_code: str) -> bool:
        """
        手动纠正对齐结果

        Args:
            his_code: HIS 药品编码
            corrected_medicare_code: 纠正后的医保编码

        Returns:
            是否成功
        """
        conn = self._get_conn()
        try:
            # 记录历史
            cursor = conn.execute("""
                SELECT medicare_code FROM mapping_results WHERE his_code = ?
            """, (his_code,))
            row = cursor.fetchone()
            old_code = row['medicare_code'] if row else None

            if old_code:
                conn.execute("""
                    INSERT INTO mapping_history (his_code, old_medicare_code, new_medicare_code, change_type)
                    VALUES (?, ?, ?, 'manual')
                """, (his_code, old_code, corrected_medicare_code))

            # 更新当前结果
            conn.execute("""
                UPDATE mapping_results
                SET is_manual_corrected = 1,
                    corrected_medicare_code = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE his_code = ?
            """, (corrected_medicare_code, his_code))

            conn.commit()
            return True
        finally:
            conn.close()

    def get_all_mappings(self) -> List[Dict]:
        """获取所有对齐结果"""
        conn = self._get_conn()
        try:
            cursor = conn.execute("""
                SELECT * FROM mapping_results ORDER BY created_at DESC
            """)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def delete_mapping(self, his_code: str) -> bool:
        """删除指定 HIS 药品的对齐结果"""
        conn = self._get_conn()
        try:
            conn.execute("DELETE FROM mapping_results WHERE his_code = ?", (his_code,))
            conn.commit()
            return True
        finally:
            conn.close()


def create_ledger_store(db_path: Optional[str] = None) -> LedgerStore:
    """便捷函数：创建台账存储"""
    return LedgerStore(db_path)


if __name__ == '__main__':
    # 测试台账存储
    from db.init_db import init_db

    # 初始化数据库
    init_db()

    # 创建台账存储
    ledger = LedgerStore()

    # 创建测试数据
    from models import HisDrug, MappingResult, MedicareDrug

    his = HisDrug(code='D001', name='阿莫西林胶囊', spec='0.25g*12粒', manufacturer='扬子江药业')
    medicare = MedicareDrug(code='M001', name='阿莫西林胶囊', spec='0.25g*12粒/盒', dosage_form='胶囊剂')

    result = MappingResult(
        his_drug=his,
        medicare_drug=medicare,
        confidence=0.93,
        confidence_level='高',
        name_similarity=95.0,
        spec_similarity=85.0
    )

    # 保存
    record_id = ledger.save_mapping(result)
    print(f"保存成功，ID: {record_id}")

    # 查询
    mapping = ledger.get_mapping('D001')
    print(f"查询结果: {mapping}")
