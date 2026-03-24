"""规则生成器

根据用户标记的样本生成解析规则。
"""

import re
from typing import List, Dict, Any, Optional


class RuleGenerator:
    """根据用户选择的样本生成解析规则"""

    # 预定义的编号模式
    NUMBERING_PATTERNS = [
        {"regex": r"^(\d+)\.(\d+)\.(\d+)\s+(.+)$", "level": 3, "name": "数字三级"},
        {"regex": r"^(\d+)\.(\d+)\s+(.+)$", "level": 2, "name": "数字二级"},
        {"regex": r"^(\d+)\s+(.+)$", "level": 1, "name": "数字一级"},
        {"regex": r"^[一二三四五六七八九十]+、\s*(.+)$", "level": 1, "name": "中文一级"},
        {"regex": r"^（[一二三四五六七八九十]+）\s*(.+)$", "level": 2, "name": "中文二级"},
        {"regex": r"^\([一二三四五六七八九十]+\)\s*(.+)$", "level": 2, "name": "中文二级括号"},
        {"regex": r"^[A-Z]\.\s*(.+)$", "level": 1, "name": "大写字母一级"},
        {"regex": r"^[a-z]\)\s*(.+)$", "level": 2, "name": "小写字母二级"},
    ]

    def __init__(self):
        self.heading_samples = []
        self.field_samples = []
        self.value_samples = []

    def analyze_samples(self, samples: List[Dict]) -> Dict:
        """
        分析用户标记的样本，生成规则

        Args:
            samples: 用户标记的样本列表
                [
                    {"text": "1.1 登录模块", "type": "heading", "level": 2},
                    {"text": "问题位置：登录页面", "type": "field", "fieldName": "问题位置"},
                    {"text": "http://example.com/login", "type": "value", "field": "问题位置"},
                ]

        Returns:
            生成的规则配置
        """
        # 分类样本
        self.heading_samples = [s for s in samples if s.get('type') == 'heading']
        self.field_samples = [s for s in samples if s.get('type') == 'field']
        self.value_samples = [s for s in samples if s.get('type') == 'value']

        rules = {
            "headingRules": self._generate_heading_rules(),
            "fieldExtraction": self._generate_field_extraction(),
            "fieldMappings": self._generate_field_mappings()
        }

        return rules

    def _generate_heading_rules(self) -> List[Dict]:
        """根据标题样本生成识别规则"""
        if not self.heading_samples:
            return []

        patterns = []

        for sample in self.heading_samples:
            text = sample.get('text') or ''
            level = sample.get('level', 1)

            # 尝试匹配预定义模式
            matched = False
            for pattern_info in self.NUMBERING_PATTERNS:
                try:
                    match = re.match(pattern_info['regex'], text)
                    if match:
                        # 检查是否已存在相同模式
                        if not any(p['regex'] == pattern_info['regex'] for p in patterns):
                            # 对于数字编号，动态计算层级
                            if pattern_info['name'].startswith('数字'):
                                # 从匹配结果计算层级
                                groups = match.groups()
                                if len(groups) >= 2:
                                    # 计算点的数量来确定层级
                                    dot_count = groups[0].count('.') + 1 if '.' in groups[0] else 1
                                    patterns.append({
                                        "regex": pattern_info['regex'],
                                        "level": dot_count,
                                        "name": f"数字{dot_count}级"
                                    })
                                else:
                                    patterns.append({
                                        "regex": pattern_info['regex'],
                                        "level": level,
                                        "name": pattern_info['name']
                                    })
                            else:
                                patterns.append({
                                    "regex": pattern_info['regex'],
                                    "level": level,
                                    "name": pattern_info['name']
                                })
                        matched = True
                        break
                except re.error:
                    continue

            # 如果没有匹配到预定义模式，尝试生成自定义模式
            if not matched:
                custom_pattern = self._generate_custom_heading_pattern(text, level)
                if custom_pattern and not any(p['regex'] == custom_pattern['regex'] for p in patterns):
                    patterns.append(custom_pattern)

        if patterns:
            return [{
                "id": "generated-rule",
                "type": "custom",
                "enabled": True,
                "priority": 1,
                "config": {"patterns": patterns}
            }]

        return []

    def _generate_custom_heading_pattern(self, text: str, level: int) -> Optional[Dict]:
        """为未匹配的标题生成自定义模式"""
        # 尝试提取编号前缀
        prefix_match = re.match(r'^([^\s]+)\s+(.+)$', text)
        if prefix_match:
            prefix = prefix_match.group(1)
            # 转义特殊字符
            escaped_prefix = re.escape(prefix)
            return {
                "regex": f"^{escaped_prefix}\\s+(.+)$",
                "level": level,
                "name": f"自定义{level}级"
            }
        return None

    def _generate_field_extraction(self) -> Dict:
        """根据字段样本生成提取配置"""
        if not self.field_samples:
            return {}

        # 收集所有字段名
        field_names = set()
        for sample in self.field_samples:
            field_name = sample.get('fieldName') or ''
            if field_name:
                field_names.add(field_name)

        # 尝试从值样本中检测分割字段
        split_by_field = None
        for sample in self.value_samples:
            text = sample.get('text') or ''
            # 检测是否是 URL
            if re.match(r'^https?://', text.strip()):
                # 如果值是 URL，可能"问题位置"是分割字段
                if '问题位置' in field_names:
                    split_by_field = '问题位置'
                    break

        # 如果没有检测到，默认使用第一个字段
        if not split_by_field and field_names:
            split_by_field = list(field_names)[0]

        return {
            "enabled": True,
            "splitByField": split_by_field
        }

    def _generate_field_mappings(self) -> List[Dict]:
        """根据字段样本生成映射配置"""
        mappings = []

        for sample in self.field_samples:
            field_name = sample.get('fieldName') or ''
            if field_name:
                mappings.append({
                    "sourceField": field_name,
                    "targetColumn": field_name
                })

        return mappings

    def test_rules(self, rules: Dict, test_samples: List[Dict]) -> Dict:
        """
        测试规则效果

        Args:
            rules: 生成的规则
            test_samples: 测试样本

        Returns:
            测试结果 {"matched": int, "total": int, "details": [...]}
        """
        results = []
        matched = 0

        heading_rules = rules.get('headingRules') or []
        patterns = []
        for rule in heading_rules:
            if rule.get('enabled', True):
                config = rule.get('config') or {}
                patterns.extend(config.get('patterns') or [])

        for sample in test_samples:
            text = sample.get('text') or ''
            expected_type = sample.get('type') or ''
            expected_level = sample.get('level')

            sample_result = {
                "text": text,
                "expected": expected_type,
                "matched": False,
                "actual": None
            }

            if expected_type == 'heading':
                for pattern_info in patterns:
                    try:
                        regex = pattern_info.get('regex', '')
                        if not regex:
                            continue
                        match = re.match(regex, text)
                        if match:
                            sample_result['matched'] = True
                            sample_result['actual'] = f"heading:{pattern_info.get('name', '')}"
                            if expected_level == pattern_info.get('level'):
                                matched += 1
                            break
                    except re.error:
                        continue
            else:
                # 字段和值的匹配暂时返回 True
                sample_result['matched'] = True
                matched += 1

            results.append(sample_result)

        return {
            "matched": matched,
            "total": len(test_samples),
            "details": results
        }


def generate_rules_from_samples(samples: List[Dict]) -> Dict:
    """
    便捷函数：根据样本生成规则

    Args:
        samples: 用户标记的样本列表

    Returns:
        生成的规则配置
    """
    generator = RuleGenerator()
    return generator.analyze_samples(samples)
