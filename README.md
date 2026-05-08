# 医保目录对码自动纠正工具

## 项目简介

**med-insurance-catalog-aligner** — 医保目录对码自动纠正工具。对接HIS药品字典和医保目录，用模糊匹配引擎自动对齐药品编码，输出候选映射表及置信度评分。适用于医保经办和信息科药品管理员。

## 核心功能

- **HIS数据加载**：支持 JSON/CSV 格式的HIS药品字典导入
- **医保目录加载**：支持 JSON/CSV 格式的医保目录导入
- **模糊匹配引擎**：基于编辑距离和规格关键词抽取进行智能匹配
- **置信度评分**：综合名称、规格、企业匹配度计算可信度
- **台账管理**：SQLite存储对齐历史，支持追溯查询
- **CLI/API双接口**：命令行和REST API双重访问方式

## 技术栈

- Python 3.10+
- SQLite（台账存储）
- RapidFuzz（模糊匹配）
- Click（CLI框架）
- FastAPI（API服务）

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 准备数据文件

确保 HIS 药品字典和医保目录文件格式正确（支持 JSON/CSV）：

**HIS药品字典 JSON 格式示例：**
```json
[
  {
    "code": "HIS001",
    "name": "阿莫西林胶囊",
    "spec": "0.25g*24粒",
    "company": "华北制药股份有限公司"
  }
]
```

**医保目录 JSON 格式示例：**
```json
[
  {
    "medicare_code": "MED001",
    "name": "阿莫西林胶囊",
    "spec": "0.25g*24粒/盒",
    "dosage_form": "胶囊剂",
    "company": "华北制药股份有限公司"
  }
]
```

### CLI 使用

```bash
# 对齐HIS药品和医保目录
python -m src.cli align --his-input data/sample_his_drugs.json --medicare-input data/sample_medicare_drugs.json --threshold 0.8

# 查询已有对齐结果
python -m src.cli query --his-code HIS001

# 统计对齐情况
python -m src.cli stats
```

### API 服务

```bash
python -m src.api
```

访问 `http://localhost:8000/docs` 查看 Swagger API 文档。

## CLI 命令详解

### align — 批量对齐命令

**命令格式：**
```bash
python -m src.cli align --his-input <his_file> --medicare-input <medicare_file> [选项]
```

**主要参数：**

| 参数 | 说明 | 必填 |
|------|------|------|
| `--his-input` | HIS药品字典文件路径（JSON/CSV） | 是 |
| `--medicare-input` | 医保目录文件路径（JSON/CSV） | 是 |
| `--threshold` | 置信度阈值（0.0-1.0），默认 0.8 | 否 |
| `--output` | 结果输出文件路径，默认输出到台账 | 否 |
| `--format` | 输出格式（json/csv/excel），默认 json | 否 |
| `--progress` | 显示进度条，默认开启 | 否 |
| `--log-level` | 日志级别（DEBUG/INFO/WARNING/ERROR） | 否 |

**使用示例：**

```bash
# 基础对齐
python -m src.cli align --his-input data/his_drugs.json --medicare-input data/medicare.json

# 高阈值精确匹配
python -m src.cli align --his-input data/his_drugs.json --medicare-input data/medicare.json --threshold 0.95

# 低阈值获取更多候选
python -m src.cli align --his-input data/his_drugs.json --medicare-input data/medicare.json --threshold 0.6

# 导出为 CSV
python -m src.cli align --his-input data/his_drugs.json --medicare-input data/medicare.json --format csv --output results.csv
```

**输出示例：**
```
[INFO] 加载 HIS 药品: 20 条
[INFO] 加载医保目录: 20 条
[INFO] 开始对齐...
[INFO] 对齐完成: 高置信度 15 条, 中置信度 3 条, 低置信度 2 条
[INFO] 结果已保存到 ledger.db
```

### query — 查询命令

**命令格式：**
```bash
python -m src.cli query --his-code <code>
```

**主要参数：**

| 参数 | 说明 | 必填 |
|------|------|------|
| `--his-code` | HIS药品编码 | 是 |
| `--verbose` | 显示详细信息 | 否 |

**使用示例：**

```bash
# 查询单个药品对齐结果
python -m src.cli query --his-code HIS001

# 显示详细信息
python -m src.cli query --his-code HIS001 --verbose
```

**输出示例：**
```
HIS编码: HIS001
药品名称: 阿莫西林胶囊
推荐医保编码: MED001
置信度: 0.92 (高)
匹配依据: 名称完全匹配，规格相似
```

### stats — 统计命令

**命令格式：**
```bash
python -m src.cli stats
```

**使用示例：**

```bash
# 查看对齐统计
python -m src.cli stats
```

**输出示例：**
```
========== 对齐统计 ==========
总 HIS 药品数: 20
已对齐数: 18
未匹配数: 2
------------------------------
高置信度 (≥0.8): 15 条
中置信度 (0.6-0.8): 2 条
低置信度 (<0.6): 1 条
------------------------------
总计台账记录: 156 条
```

### manual-override — 手动纠正命令

**命令格式：**
```bash
python -m src.cli manual-override --his-code <code> --medicare-code <code>
```

**使用示例：**

```bash
# 手动纠正对齐结果
python -m src.cli manual-override --his-code HIS001 --medicare-code MED002
```

**输出示例：**
```
[INFO] 已将 HIS001 的人工纠正映射记录到台账
[INFO] 原匹配: MED001 -> 新匹配: MED002
```

### 其他命令

```bash
# 查看帮助
python -m src.cli --help

# 查看版本
python -m src.cli --version

# 启用调试日志
python -m src.cli align --his-input data/his.json --medicare-input data/med.json --log-level DEBUG
```

## 常见问题 FAQ

### Q1: 对齐结果为空怎么办？

**A:** 检查以下几点：
1. 确认 HIS 药品和医保目录文件格式正确
2. 尝试降低 `--threshold` 阈值（如设置为 0.6）
3. 检查药品名称是否有特殊字符或编码差异
4. 使用 `--log-level DEBUG` 查看详细日志

### Q2: 如何处理规格单位不一致的情况？

**A:** 工具内置了规格单位标准化功能，支持以下转换：
- 0.5g = 500mg
- 10ml = 10mL
- 1L = 1000mL

如遇特殊单位，可在 `src/unit_normalizer.py` 中扩展转换规则。

### Q3: 如何查看所有可用参数？

**A:** 使用 `--help` 查看完整帮助：
```bash
python -m src.cli align --help
```

### Q4: 如何仅对新数据增量对齐？

**A:** 使用增量对齐功能避免重复处理：
```bash
python -m src.cli align --his-input data/new_his.json --medicare-input data/new_medicare.json --incremental
```

### Q5: 置信度等级如何划分？

**A:** 置信度分为三个等级：

| 等级 | 阈值范围 | 说明 |
|------|----------|------|
| 高 | ≥ 0.8 | 名称、规格、企业均高度相似，可直接使用 |
| 中 | 0.6-0.8 | 部分匹配，建议人工确认 |
| 低 | < 0.6 | 匹配度低，需要人工核查 |

### Q6: 如何导出对齐结果？

**A:** 支持多种导出格式：

```bash
# JSON 格式
python -m src.cli align --format json --output result.json

# CSV 格式
python -m src.cli align --format csv --output result.csv

# Excel 格式
python -m src.cli align --format excel --output result.xlsx
```

### Q7: 如何查看台账历史记录？

**A:** 通过 API 查询：

```bash
curl http://localhost:8000/query/HIS001
```

或在 CLI 中使用 `stats` 命令查看汇总统计。

### Q8: 工具支持哪些数据格式？

**A:** 支持以下格式：
- **JSON**: 标准 JSON 数组，每条记录为对象
- **CSV**: 逗号分隔，需包含表头行

文件编码建议使用 UTF-8。

## 目录结构

```
med-insurance-catalog-aligner/
├── README.md
├── requirements.txt
├── .gitignore
├── buymeacoffee.png
├── src/
│   ├── __init__.py
│   ├── cli.py          # CLI入口
│   ├── api.py          # FastAPI接口
│   ├── models.py       # 数据模型
│   ├── engine.py       # 对齐引擎
│   ├── matcher.py      # 模糊匹配器
│   ├── scorer.py       # 置信度计算
│   ├── normalizer.py   # 标准化引擎
│   ├── ledger.py       # 台账存储
│   └── db/             # 数据库相关
├── data/
│   ├── sample_his_drugs.json
│   └── sample_medicare_drugs.json
└── tests/
```

## 使用场景

- 信息科：批量对齐HIS药品字典与医保目录，减少人工核查工作量
- 医保办：快速定位可疑对码差异，生成申诉材料
- 系统集成：作为中间件，实时校验对码一致性

## 适用岗位

- 医院信息科药品管理员
- 医保办经办人员
- HIS系统集成工程师

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
