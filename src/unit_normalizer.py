"""药品规格单位标准化引擎 - 统一规格单位表示"""
import re
from typing import Dict, Optional, Tuple

# 单位转换因子（转换为基准单位）
# 重量单位 -> mg（毫克）
WEIGHT_CONVERSION = {
    'kg': 1000000,      # 千克 -> 毫克
    'g': 1000,          # 克 -> 毫克
    'mg': 1,            # 毫克
    'μg': 1,            # 微克 -> 毫克（视为等价）
    'ug': 1,            # 微克（ASCII）-> 毫克
    'mcg': 1,           # 微克 -> 毫克
    'iu': 0.6,          # IU（国际单位）-> 毫克（近似）
    'u': 0.6,           # U（单位）-> 毫克（近似）
}

# 容量单位 -> ml（毫升）
VOLUME_CONVERSION = {
    'l': 1000,          # 升 -> 毫升
    'ml': 1,            # 毫升
    'litre': 1000,      # 升（英文）
    'liter': 1000,      # 升（美式）
}

# 中文字符到符号的映射
UNIT_SYMBOL_MAP = {
    '微克': 'μg',
    '毫升': 'ml',
    '克': 'g',
    '毫克': 'mg',
    '升': 'L',
    '升': 'l',
}


class UnitNormalizer:
    """规格单位标准化器"""

    def __init__(self):
        self.weight_units = set(WEIGHT_CONVERSION.keys())
        self.volume_units = set(VOLUME_CONVERSION.keys())
        self.all_units = self.weight_units | self.volume_units

    def parse_spec_number(self, spec: str) -> Optional[Tuple[float, str]]:
        """
        从规格字符串中解析出数字和单位

        Args:
            spec: 规格字符串，如 "0.25g", "500mg", "10ml"

        Returns:
            (数值, 单位) 或 None
        """
        if not spec:
            return None

        # 清理字符串
        spec = spec.strip()

        # 匹配数字（支持小数）和单位
        match = re.match(r'^(\d+\.?\d*)\s*([a-zA-Zμμ]+|[一-龥]+)$', spec, re.IGNORECASE)
        if match:
            value = float(match.group(1))
            unit = match.group(2).lower()
            return (value, unit)

        # 处理中文单位
        for chinese, symbol in UNIT_SYMBOL_MAP.items():
            if chinese in spec:
                # 提取数字部分
                num_match = re.search(r'(\d+\.?\d*)', spec)
                if num_match:
                    return (float(num_match.group(1)), symbol.lower())

        return None

    def convert_to_base(self, value: float, unit: str) -> Optional[float]:
        """
        将数值转换为基准单位（mg 或 ml）

        Args:
            value: 数值
            unit: 单位

        Returns:
            基准单位数值，或 None（如果单位不支持）
        """
        unit_lower = unit.lower()

        if unit_lower in WEIGHT_CONVERSION:
            return value * WEIGHT_CONVERSION[unit_lower]
        elif unit_lower in VOLUME_CONVERSION:
            return value * VOLUME_CONVERSION[unit_lower]

        return None

    def normalize_unit(self, spec: str) -> str:
        """
        标准化规格单位表示

        处理示例：
        - "0.5g" -> "500mg"
        - "0.25g*12粒" -> "250mg*12粒"
        - "10ml" -> "10ml"
        - "1L" -> "1000ml"

        Args:
            spec: 原始规格字符串

        Returns:
            标准化后的规格字符串
        """
        if not spec:
            return spec

        result = spec

        # 匹配 "数字+单位" 的模式
        pattern = r'(\d+\.?\d*)\s*([a-zA-Zμ]+|[一-龥]+)'

        def replace_unit(match):
            value = float(match.group(1))
            unit = match.group(2).lower()

            # 尝试转换为基准单位
            base_value = self.convert_to_base(value, unit)
            if base_value is not None:
                # 确定基准单位类型
                if unit.lower() in WEIGHT_CONVERSION:
                    return f"{base_value:.0f}mg"
                elif unit.lower() in VOLUME_CONVERSION:
                    return f"{base_value:.0f}ml"

            # 如果无法转换，返回原匹配
            return match.group(0)

        result = re.sub(pattern, replace_unit, result, flags=re.IGNORECASE)

        return result

    def are_equivalent(self, spec1: str, spec2: str, tolerance: float = 0.01) -> bool:
        """
        判断两个规格是否表示相同的剂量

        Args:
            spec1: 规格1
            spec2: 规格2
            tolerance: 允许的误差（默认为 1%）

        Returns:
            True 如果等价
        """
        if spec1 == spec2:
            return True

        # 标准化后比较
        norm1 = self.normalize_unit(spec1)
        norm2 = self.normalize_unit(spec2)

        if norm1 == norm2:
            return True

        # 解析并比较数值
        parsed1 = self.parse_spec_number(self._extract_main_spec(norm1))
        parsed2 = self.parse_spec_number(self._extract_main_spec(norm2))

        if parsed1 is None or parsed2 is None:
            return False

        val1, unit1 = parsed1
        val2, unit2 = parsed2

        # 如果单位类型不同（重量vs容量），不可能等价
        if (unit1 in WEIGHT_CONVERSION) != (unit2 in WEIGHT_CONVERSION):
            return False

        # 转换为相同基准单位比较
        base1 = self.convert_to_base(val1, unit1)
        base2 = self.convert_to_base(val2, unit2)

        if base1 is None or base2 is None:
            return False

        # 在允许误差范围内认为等价
        return abs(base1 - base2) <= max(tolerance * max(base1, base2), 0.1)

    def _extract_main_spec(self, spec: str) -> str:
        """
        从复杂规格中提取主规格（用于比较）

        例如：
        - "250mg*12粒/盒" -> "250mg"
        - "0.25g*12粒" -> "250mg"
        """
        if not spec:
            return spec

        # 取第一个 "数字+单位" 组合
        match = re.search(r'(\d+\.?\d*)\s*([a-zA-Zμ]+)', spec, re.IGNORECASE)
        if match:
            return match.group(1) + match.group(2)

        return spec

    def parse_complex_spec(self, spec: str) -> Dict[str, str]:
        """
        解析复杂规格字符串，返回各部分

        例如："0.25g*12粒/盒" -> {"amount": "0.25g", "quantity": "12", "unit": "粒", "package": "盒"}

        Returns:
            包含各部分的字典
        """
        result = {
            "original": spec,
            "amount": "",
            "quantity": "",
            "unit": "",
            "package": ""
        }

        if not spec:
            return result

        # 提取主剂量
        amount_match = re.match(r'^(\d+\.?\d*)\s*([a-zA-Zμ]+)', spec, re.IGNORECASE)
        if amount_match:
            result["amount"] = amount_match.group(1) + amount_match.group(2)

        # 提取数量（如 *12粒）
        quantity_match = re.search(r'\*(\d+)\s*([一-龥]+)', spec)
        if quantity_match:
            result["quantity"] = quantity_match.group(1)
            result["unit"] = quantity_match.group(2)

        # 提取包装（如 /盒）
        package_match = re.search(r'/([一-龥]+)$', spec)
        if package_match:
            result["package"] = package_match.group(1)

        return result


def create_unit_normalizer() -> UnitNormalizer:
    """便捷函数：创建单位标准化器"""
    return UnitNormalizer()


if __name__ == '__main__':
    # 测试单位标准化
    normalizer = UnitNormalizer()

    test_cases = [
        ("0.25g", "250mg"),
        ("0.5g", "500mg"),
        ("1g", "1000mg"),
        ("10ml", "10ml"),
        ("0.5g*12粒", "500mg*12粒"),
        ("250mg*12粒/盒", "250mg*12粒/盒"),
        ("1L", "1000ml"),
    ]

    print("=== 规格单位标准化测试 ===\n")

    print("1. normalize_unit:")
    for spec, expected in test_cases:
        normalized = normalizer.normalize_unit(spec)
        status = "✓" if expected in normalized or normalized in expected else "~"
        print(f"  {status} {spec} -> {normalized} (期望: {expected})")

    print("\n2. are_equivalent:")
    equiv_pairs = [
        ("0.25g", "250mg"),
        ("0.5g", "500mg"),
        ("1g", "1000mg"),
        ("0.25g*12粒", "250mg*12粒"),
    ]

    for spec1, spec2 in equiv_pairs:
        result = normalizer.are_equivalent(spec1, spec2)
        print(f"  {'✓' if result else '✗'} {spec1} == {spec2}: {result}")

    print("\n3. parse_complex_spec:")
    complex_specs = [
        "0.25g*12粒/盒",
        "500mg*10支",
        "10ml*5支/盒",
    ]

    for spec in complex_specs:
        parsed = normalizer.parse_complex_spec(spec)
        print(f"  {spec}")
        print(f"    -> {parsed}")
