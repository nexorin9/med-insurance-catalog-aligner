"""数据库初始化脚本"""
import os
import sqlite3
import sys
from typing import Optional

# 添加项目根目录到 sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)


class DatabaseInitializer:
    """数据库初始化器"""

    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            # 默认数据库路径：项目根目录下的 data/aligner.db
            # __file__ is src/db/init_db.py, project_root is med-insurance-catalog-aligner/
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            data_dir = os.path.join(project_root, 'data')
            os.makedirs(data_dir, exist_ok=True)
            db_path = os.path.join(data_dir, 'aligner.db')
        self.db_path = db_path

    def get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_database(self) -> None:
        """初始化数据库，执行 schema.sql"""
        schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')

        if not os.path.exists(schema_path):
            raise FileNotFoundError(f"Schema file not found: {schema_path}")

        conn = self.get_connection()
        try:
            with open(schema_path, encoding='utf-8') as f:
                schema_sql = f.read()

            conn.executescript(schema_sql)
            conn.commit()
            print(f"Database initialized at: {self.db_path}")
        finally:
            conn.close()

    def get_db_version(self) -> str:
        """获取数据库版本"""
        conn = self.get_connection()
        try:
            cursor = conn.execute(
                "SELECT value FROM config WHERE key = 'db_version'"
            )
            row = cursor.fetchone()
            return row['value'] if row else '0.0'
        finally:
            conn.close()

    def get_stats(self) -> dict:
        """获取数据库统计信息"""
        conn = self.get_connection()
        try:
            stats = {}
            for table in ['his_drugs', 'medicare_drugs', 'mapping_results']:
                cursor = conn.execute(f"SELECT COUNT(*) as count FROM {table}")
                stats[table] = cursor.fetchone()['count']
            return stats
        finally:
            conn.close()


def init_db(db_path: Optional[str] = None) -> DatabaseInitializer:
    """便捷函数：初始化数据库"""
    initializer = DatabaseInitializer(db_path)
    initializer.init_database()
    return initializer


def get_db_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """便捷函数：获取数据库连接"""
    if db_path is None:
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        data_dir = os.path.join(project_root, 'data')
        os.makedirs(data_dir, exist_ok=True)
        db_path = os.path.join(data_dir, 'aligner.db')

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


if __name__ == '__main__':
    # 直接运行脚本时初始化数据库
    initializer = init_db()
    print(f"Database version: {initializer.get_db_version()}")
    print(f"Database stats: {initializer.get_stats()}")
