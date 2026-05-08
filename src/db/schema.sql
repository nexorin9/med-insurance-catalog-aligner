-- 医保目录对码工具数据库 Schema
-- SQLite 数据库

-- HIS 药品字典表
CREATE TABLE IF NOT EXISTS his_drugs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,        -- HIS 药品编码
    name TEXT NOT NULL,              -- 药品名称
    spec TEXT,                       -- 规格
    manufacturer TEXT,               -- 生产企业
    unit TEXT,                       -- 单位
    dosage_form TEXT,                -- 剂型
    raw_data TEXT,                   -- 原始 JSON 数据
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_his_code ON his_drugs(code);
CREATE INDEX IF NOT EXISTS idx_his_name ON his_drugs(name);

-- 医保目录表
CREATE TABLE IF NOT EXISTS medicare_drugs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,        -- 医保编码
    name TEXT NOT NULL,               -- 药品名称
    spec TEXT,                        -- 规格
    dosage_form TEXT,                 -- 剂型
    manufacturer TEXT,                -- 生产企业
    医保编码 TEXT,                    -- 医保编码（兼容中文键名）
    报销比例 TEXT,                    -- 报销比例
    raw_data TEXT,                    -- 原始 JSON 数据
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_medicare_code ON medicare_drugs(code);
CREATE INDEX IF NOT EXISTS idx_medicare_name ON medicare_drugs(name);

-- 对齐结果表（台账）
CREATE TABLE IF NOT EXISTS mapping_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    his_code TEXT NOT NULL,           -- HIS 药品编码
    medicare_code TEXT,               -- 匹配的医保编码（可为NULL表示未匹配）
    confidence REAL DEFAULT 0,         -- 置信度 0-1
    confidence_level TEXT,            -- 高/中/低
    name_similarity REAL DEFAULT 0,   -- 名称相似度 0-100
    spec_similarity REAL DEFAULT 0,   -- 规格相似度 0-100
    manufacturer_similarity REAL DEFAULT 0, -- 生产企业相似度 0-100
    is_manual_corrected INTEGER DEFAULT 0,  -- 是否人工纠正
    corrected_medicare_code TEXT,      -- 人工纠正后的医保编码
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_mapping_his ON mapping_results(his_code);
CREATE INDEX IF NOT EXISTS idx_mapping_medicare ON mapping_results(medicare_code);
CREATE INDEX IF NOT EXISTS idx_mapping_confidence ON mapping_results(confidence);

-- 对齐历史记录表
CREATE TABLE IF NOT EXISTS mapping_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    his_code TEXT NOT NULL,           -- HIS 药品编码
    old_medicare_code TEXT,           -- 原医保编码
    new_medicare_code TEXT,           -- 新医保编码
    change_type TEXT,                 -- 变更类型：auto/manual
    changed_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_history_his ON mapping_history(his_code);
CREATE INDEX IF NOT EXISTS idx_history_time ON mapping_history(changed_at);

-- 配置表
CREATE TABLE IF NOT EXISTS config (
    key TEXT PRIMARY KEY,
    value TEXT,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- 初始化默认配置
INSERT OR IGNORE INTO config (key, value) VALUES ('db_version', '1.0');
INSERT OR IGNORE INTO config (key, value) VALUES ('default_threshold', '0.7');
INSERT OR IGNORE INTO config (key, value) VALUES ('last_align_time', '');