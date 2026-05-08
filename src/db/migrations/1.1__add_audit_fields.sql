-- 迁移脚本模板
-- 版本: 1.1
-- 名称: add_audit_fields
-- 描述: 添加审计字段到映射结果表

-- UP: 升级脚本
ALTER TABLE mapping_results ADD COLUMN audit_note TEXT;
ALTER TABLE mapping_results ADD COLUMN auditor TEXT;
ALTER TABLE mapping_results ADD COLUMN audited_at TEXT;

CREATE INDEX IF NOT EXISTS idx_mapping_auditor ON mapping_results(auditor);

-- DOWN: 回滚脚本
DROP INDEX IF EXISTS idx_mapping_auditor;
-- 注意: SQLite 不支持 DROP COLUMN，需要重建表
-- 这里仅作标记，实际回滚需要更复杂的操作