"""药品名称和规格标准化引擎"""
import os
import re
import sys

# 添加项目根目录到 sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)


# 剂型关键词映射
DOSAGE_FORM_KEYWORDS = {
    '片': ['片', '片剂', '素片', '薄膜衣片', '糖衣片', '肠溶片'],
    '胶囊': ['胶囊', '胶囊剂', '硬胶囊', '软胶囊', '肠溶胶囊'],
    '颗粒': ['颗粒', '颗粒剂', '散剂', '混悬颗粒'],
    '注射液': ['注射液', '注射剂', '水针', '注射用水', '输液'],
    '口服液': ['口服液', '溶液', '糖浆', '混悬液'],
    '膏': ['软膏', '凝胶', '贴膏', '贴剂', '膏药'],
    '栓': ['栓', '栓剂', '阴道栓', '肛门栓'],
    '丸': ['丸', '丸剂', '大蜜丸', '小蜜丸', '水蜜丸'],
    '散': ['散', '散剂', '粉剂', '粉末'],
}

# 常见规格单位
UNIT_MAPPING = {
    'g': 'g',
    'mg': 'mg',
    'ml': 'ml',
    'ml': 'ml',
    'ug': 'μg',
    'mcg': 'μg',
    'iu': 'IU',
    'u': 'U',
}


def standardize_name(name: str) -> str:
    """
    标准化药品名称
    - 统一空格
    - 去除括号内容
    - 转小写（但保留中文）
    """
    if not name:
        return ''

    # 去除括号内容及其中的内容
    result = re.sub(r'[（(].*?[）)]', '', name)

    # 统一空格
    result = re.sub(r'\s+', ' ', result).strip()

    return result


def standardize_spec(spec: str) -> str:
    """
    标准化药品规格
    - 统一空格
    - 去除括号内容
    - 统一单位写法
    """
    if not spec:
        return ''

    # 去除括号内容
    result = re.sub(r'[（(].*?[）)]', '', spec)

    # 统一空格
    result = re.sub(r'\s+', ' ', result).strip()

    # 标准化单位
    for old, new in UNIT_MAPPING.items():
        # 替换但不替换已经是正确形式的
        result = result.replace(old, new)

    return result


def extract_dosage_form(name: str) -> str:
    """
    从药品名称中提取剂型关键词
    返回：片/胶囊/颗粒/注射液/口服液/膏/栓/丸/散/其他
    """
    if not name:
        return '其他'

    for category, keywords in DOSAGE_FORM_KEYWORDS.items():
        for keyword in keywords:
            if keyword in name:
                return category

    return '其他'


# 企业名后缀变体映射（同类词替换）
COMPANY_SUFFIX_VARIANTS = {
    '药业': ['制药', '医药', '生物医药', '药业有限公司'],
    '制药': ['药业', '医药', '生物制药'],
    '医药': ['药业', '制药'],
    '集团': ['集团有限公司', '股份有限公司'],
    '有限公司': ['股份有限公司', '集团'],
}

# 常见企业名中的虚词（不参与相似度计算）
COMPANY_NOISE_WORDS = ['北京', '上海', '广州', '深圳', '成都', '武汉', '杭州', '南京', '西安', '重庆']


def normalize_manufacturer(manufacturer: str) -> str:
    """
    标准化生产企业名称
    - 去除括号内容
    - 统一空格
    - 去除"有限公司"等后缀的常见变体
    """
    if not manufacturer:
        return ''

    # 去除括号内容
    result = re.sub(r'[（(].*?[）)]', '', manufacturer)

    # 统一空格
    result = re.sub(r'\s+', ' ', result).strip()

    # 标准化常见后缀
    suffixes = ['有限公司', '股份有限公司', '集团有限公司', '有限公司', 'Co.,Ltd.', 'Co., Ltd.']
    for suffix in suffixes:
        if result.endswith(suffix):
            result = result[:-len(suffix)].strip()

    return result


def extract_company_core(manufacturer: str) -> str:
    """
    提取企业名核心识别部分（去除后缀词后剩余的词根）
    例如：
        「扬子江药业」-> 「扬子江」
        「扬子江制药」-> 「扬子江」
        「石药集团」-> 「石药」
        「石药集团有限公司」-> 「石药」
    """
    if not manufacturer:
        return ''

    # 先做基础标准化
    name = normalize_manufacturer(manufacturer)

    # 逐个尝试去除后缀变体
    all_suffixes = set()
    for variants in COMPANY_SUFFIX_VARIANTS.values():
        all_suffixes.update(variants)
    all_suffixes.update(['药业', '制药', '医药', '集团', '有限公司', '股份有限公司'])

    for suffix in all_suffixes:
        if name.endswith(suffix):
            name = name[:-len(suffix)].strip()

    return name


def extract_spec_keywords(spec: str) -> list:
    """
    从规格中提取关键词（数字 + 单位）
    例如: "0.25g*12粒/盒" -> ["0.25", "g", "12", "粒"]
    """
    if not spec:
        return []

    # 分割字符串，提取所有数字和中文单位
    keywords = []

    # 匹配数字（包括小数）
    numbers = re.findall(r'\d+\.?\d*', spec)
    keywords.extend(numbers)

    # 匹配中文单位
    chinese_units = re.findall(r'[克毫克毫升粒盒袋支瓶片]', spec)
    keywords.extend(chinese_units)

    return keywords


class DrugNormalizer:
    """药品标准化器"""

    def __init__(self):
        pass

    def normalize_drug_name(self, name: str) -> str:
        """标准化药品名称"""
        return standardize_name(name)

    def normalize_drug_spec(self, spec: str) -> str:
        """标准化药品规格"""
        return standardize_spec(spec)

    def get_dosage_form(self, name: str) -> str:
        """获取剂型"""
        return extract_dosage_form(name)

    def normalize_manufacturer_name(self, manufacturer: str) -> str:
        """标准化生产企业名称"""
        return normalize_manufacturer(manufacturer)

    def extract_company_core(self, manufacturer: str) -> str:
        """提取企业名核心词根"""
        return extract_company_core(manufacturer)

    def extract_spec_keywords(self, spec: str) -> list:
        """提取规格关键词"""
        return extract_spec_keywords(spec)

    def normalize_all(self, name: str, spec: str, manufacturer: str = '') -> dict:
        """
        一次性标准化所有字段
        返回包含所有标准化结果的字典
        """
        return {
            'normalized_name': standardize_name(name),
            'normalized_spec': standardize_spec(spec),
            'dosage_form': extract_dosage_form(name),
            'normalized_manufacturer': normalize_manufacturer(manufacturer) if manufacturer else '',
            'spec_keywords': extract_spec_keywords(spec)
        }


def create_normalizer() -> DrugNormalizer:
    """便捷函数：创建标准化器"""
    return DrugNormalizer()


if __name__ == '__main__':
    # 测试标准化功能
    normalizer = DrugNormalizer()

    test_cases = [
        ('阿莫西林胶囊（0.25g*12粒）', '0.25g*12粒/盒', '扬子江药业有限公司'),
        ('布洛芬缓释片', '0.3g*20片', '中美史克制药'),
        ('头孢克肟颗粒', '50mg*6袋', '石药集团（有限公司）'),
    ]

    for name, spec, mfr in test_cases:
        result = normalizer.normalize_all(name, spec, mfr)
        print(f"原始: {name} | {spec} | {mfr}")
        print(f"标准化: {result}")
        print()
