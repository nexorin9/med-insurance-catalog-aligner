"""数据库迁移管理模块"""
import os
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple


@dataclass
class Migration:
    """迁移脚本"""
    version: str
    name: str
    up_sql: str
    down_sql: str


class MigrationManager:
    """数据库迁移管理器"""

    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            # project_root is med-insurance-catalog-aligner/
            # __file__ is src/db/migrations/__init__.py (one level deeper than init_db due to migrations/ subdir)
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            data_dir = os.path.join(project_root, 'data')
            os.makedirs(data_dir, exist_ok=True)
            db_path = os.path.join(data_dir, 'aligner.db')
        self.db_path = db_path
        # migrations 目录与 __init__.py 同级（src/db/migrations/）
        self.migrations_dir = os.path.dirname(__file__)

    def get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_current_version(self) -> str:
        """获取当前数据库版本"""
        conn = self.get_connection()
        try:
            cursor = conn.execute(
                "SELECT value FROM config WHERE key = 'db_version'"
            )
            row = cursor.fetchone()
            return row['value'] if row else '0.0'
        finally:
            conn.close()

    def set_version(self, version: str) -> None:
        """设置数据库版本"""
        conn = self.get_connection()
        try:
            conn.execute(
                "INSERT OR REPLACE INTO config (key, value, updated_at) VALUES ('db_version', ?, CURRENT_TIMESTAMP)",
                (version,)
            )
            conn.commit()
        finally:
            conn.close()

    def get_applied_migrations(self) -> List[str]:
        """获取已应用的迁移版本列表"""
        conn = self.get_connection()
        try:
            # 检查 migrations 表是否存在
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_migrations'"
            )
            if not cursor.fetchone():
                return []

            cursor = conn.execute(
                "SELECT version FROM schema_migrations ORDER BY applied_at ASC"
            )
            return [row['version'] for row in cursor.fetchall()]
        finally:
            conn.close()

    def ensure_migrations_table(self) -> None:
        """确保 migrations 表存在"""
        conn = self.get_connection()
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    applied_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
        finally:
            conn.close()

    def load_migration_files(self) -> List[Migration]:
        """从 migrations 目录加载所有迁移脚本"""
        migrations = []

        if not os.path.exists(self.migrations_dir):
            os.makedirs(self.migrations_dir, exist_ok=True)
            return migrations

        # 按文件名排序（版本号顺序）
        migration_files = sorted([f for f in os.listdir(self.migrations_dir) if f.endswith('.sql')])

        for filename in migration_files:
            filepath = os.path.join(self.migrations_dir, filename)
            with open(filepath, encoding='utf-8') as f:
                content = f.read()

            # 解析迁移脚本
            migration = self._parse_migration_file(filename, content)
            if migration:
                migrations.append(migration)

        return migrations

    def _parse_migration_file(self, filename: str, content: str) -> Optional[Migration]:
        """解析迁移文件内容"""
        # 文件名格式: 001_add_field.sql, 000_initial_schema.sql, 1.1__add_field.sql
        name = filename.replace('.sql', '')

        # 尝试提取版本号 - 优先匹配数字前缀
        # 格式: 001 -> 0.1, 1.0__add_field -> 1.0, 000 -> 0.0
        version = name  # 默认用全名

        # 匹配数字前缀: 001, 000, 011 (纯数字) 或 1.0, 2.1 (带点)
        prefix_match = re.match(r'^(\d+(?:\.\d+)?)', name)
        if prefix_match:
            raw = prefix_match.group(1)
            if '.' in raw:
                # 已经是 x.y 格式: 1.0 -> 1.0
                version = raw
            else:
                # 纯数字: 001 -> 0.1, 000 -> 0.0, 011 -> 1.1
                num = int(raw)
                major = num // 10
                minor = num % 10
                version = f'{major}.{minor}'

        # 分割 UP 和 DOWN SQL
        parts = content.split('--- DOWN')
        if len(parts) < 2:
            # 没有 DOWN 部分，检查是否有 -- UP 标记
            up_parts = content.split('---')
            if len(up_parts) >= 2:
                up_sql = up_parts[0].strip()
                down_sql = up_parts[1].strip() if len(up_parts) > 1 else ''
            else:
                up_sql = content.strip()
                down_sql = ''
        else:
            up_sql = parts[0].strip()
            down_sql = parts[1].strip()

        return Migration(
            version=version,
            name=name,
            up_sql=up_sql,
            down_sql=down_sql
        )

    def migrate(self, target_version: Optional[str] = None) -> Tuple[int, List[str]]:
        """
        执行数据库迁移

        Args:
            target_version: 目标版本，None 表示迁移到最新

        Returns:
            (应用的迁移数量, 迁移日志列表)
        """
        self.ensure_migrations_table()

        migrations = self.load_migration_files()
        if not migrations:
            return 0, ["No migration files found"]

        applied = self.get_applied_migrations()
        current_version = self.get_current_version()

        logs = []
        applied_count = 0

        # 按版本排序
        migrations_sorted = sorted(migrations, key=lambda m: self._parse_version(m.version))

        if target_version is None:
            # 迁移到最新：应用所有未应用的迁移
            for migration in migrations_sorted:
                if migration.version not in applied:
                    if self._should_apply(migration.version, current_version, applied):
                        success, log = self._apply_migration(migration)
                        if success:
                            logs.append(log)
                            applied_count += 1
                        else:
                            logs.append(f"Failed to apply {migration.name}: {log}")
                            break
        else:
            # 迁移到指定版本
            for migration in migrations_sorted:
                if migration.version in applied:
                    if self._should_revert(migration.version, target_version, applied):
                        success, log = self._revert_migration(migration)
                        if success:
                            logs.append(log)
                            applied_count += 1
                        else:
                            logs.append(f"Failed to revert {migration.name}: {log}")
                            break
                elif self._should_apply(migration.version, current_version, applied):
                    if migration.version <= target_version:
                        success, log = self._apply_migration(migration)
                        if success:
                            logs.append(log)
                            applied_count += 1
                        else:
                            logs.append(f"Failed to apply {migration.name}: {log}")
                            break

        return applied_count, logs

    def _parse_version(self, version: str) -> Tuple[int, int]:
        """解析版本号为元组用于排序"""
        parts = version.split('.')
        try:
            return (int(parts[0]), int(parts[1]) if len(parts) > 1 else 0)
        except:
            return (0, 0)

    def _should_apply(self, version: str, current_version: str, applied: List[str]) -> bool:
        """判断是否应该应用这个迁移"""
        if version in applied:
            return False
        return self._parse_version(version) > self._parse_version(current_version)

    def _should_revert(self, version: str, target_version: str, applied: List[str]) -> bool:
        """判断是否应该回滚这个迁移"""
        return version in applied and self._parse_version(version) > self._parse_version(target_version)

    def _apply_migration(self, migration: Migration) -> Tuple[bool, str]:
        """应用单个迁移"""
        conn = self.get_connection()
        try:
            cursor = conn.execute("SELECT version FROM schema_migrations WHERE version = ?", (migration.version,))
            if cursor.fetchone():
                return False, f"Migration {migration.version} already applied"

            # 解析 SQL 语句（按行过滤注释后按分号分割）
            statements = []
            for line in migration.up_sql.split('\n'):
                stripped = line.strip()
                # 跳过空行和 SQL 注释行
                if not stripped or stripped.startswith('--'):
                    continue
                statements.append(stripped)

            # 执行每条语句
            for stmt in statements:
                try:
                    conn.execute(stmt)
                except sqlite3.OperationalError as e:
                    # 忽略 "duplicate column" / "already exists" 等已存在的错误
                    err_lower = str(e).lower()
                    if 'duplicate column' not in err_lower and 'already exists' not in err_lower:
                        raise

            # 记录迁移
            conn.execute(
                "INSERT INTO schema_migrations (version, name) VALUES (?, ?)",
                (migration.version, migration.name)
            )

            # 更新版本（使用同一连接，避免多连接冲突）
            conn.execute(
                "INSERT OR REPLACE INTO config (key, value, updated_at) VALUES ('db_version', ?, CURRENT_TIMESTAMP)",
                (migration.version,)
            )

            conn.commit()
            return True, f"Applied migration {migration.version}: {migration.name}"
        except Exception as e:
            conn.rollback()
            return False, str(e)
        finally:
            conn.close()

    def _revert_migration(self, migration: Migration) -> Tuple[bool, str]:
        """回滚单个迁移"""
        if not migration.down_sql:
            return False, f"No DOWN SQL for {migration.version}"

        conn = self.get_connection()
        try:
            conn.executescript(migration.down_sql)

            # 删除迁移记录
            conn.execute("DELETE FROM schema_migrations WHERE version = ?", (migration.version,))

            # 更新版本（需要找到前一个版本）
            applied = self.get_applied_migrations()
            if applied:
                prev_version = applied[-2] if len(applied) >= 2 else '0.0'
                self.set_version(prev_version)
            else:
                self.set_version('0.0')

            conn.commit()
            return True, f"Reverted migration {migration.version}: {migration.name}"
        except Exception as e:
            conn.rollback()
            return False, str(e)
        finally:
            conn.close()

    def status(self) -> dict:
        """获取迁移状态"""
        migrations = self.load_migration_files()
        applied = self.get_applied_migrations()
        current_version = self.get_current_version()

        pending = [m for m in migrations if m.version not in applied]

        return {
            'current_version': current_version,
            'applied_migrations': applied,
            'pending_migrations': [m.version for m in pending],
            'total_migrations': len(migrations)
        }


def run_migrations(db_path: Optional[str] = None, target_version: Optional[str] = None) -> Tuple[int, List[str]]:
    """便捷函数：运行迁移"""
    manager = MigrationManager(db_path)
    return manager.migrate(target_version)


def get_migration_status(db_path: Optional[str] = None) -> dict:
    """便捷函数：获取迁移状态"""
    manager = MigrationManager(db_path)
    return manager.status()


if __name__ == '__main__':
    # 直接运行脚本时执行迁移
    count, logs = run_migrations()
    print(f"Applied {count} migrations:")
    for log in logs:
        print(f"  - {log}")

    status = get_migration_status()
    print(f"\nCurrent version: {status['current_version']}")
    print(f"Total migrations: {status['total_migrations']}")
    print(f"Pending: {status['pending_migrations']}")
