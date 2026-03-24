"""标题识别引擎

支持多种标题识别方式：
- 样式识别：基于 Word 样式（Heading、标题等）
- 编号识别：基于编号格式（1.1、一、等）
- 自定义正则：用户自定义匹配规则
"""

import re
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any


@dataclass
class HeadingInfo:
    """标题信息"""
    level: int
    text: str
    index: int  # 段落在文档中的索引
    match_type: str  # style/numbering/custom
    matched_pattern: Optional[str] = None
    original_text: str = ""


@dataclass
class HeadingRule:
    """标题识别规则"""
    id: str
    type: str  # style/numbering/custom
    enabled: bool = True
    priority: int = 1
    config: Dict[str, Any] = field(default_factory=dict)


# 预定义编号模式库
DEFAULT_NUMBERING_PATTERNS = [
    # 多级数字编号（特异性最高，优先匹配）
    {"regex": r"^(\d+)\.(\d+)\.(\d+)\s+(.+)$", "level": 3, "name": "数字三级"},
    {"regex": r"^(\d+)\.(\d+)\s+(.+)$", "level": 2, "name": "数字二级"},
    {"regex": r"^(\d+)\s+(.+)$", "level": 1, "name": "数字一级"},

    # 中文编号
    {"regex": r"^[一二三四五六七八九十]+、\s*(.+)$", "level": 1, "name": "中文一级"},
    {"regex": r"^（[一二三四五六七八九十]+）\s*(.+)$", "level": 2, "name": "中文二级"},
    {"regex": r"^\([一二三四五六七八九十]+\)\s*(.+)$", "level": 2, "name": "中文二级括号"},

    # 字母编号
    {"regex": r"^[A-Z]\.\s*(.+)$", "level": 1, "name": "大写字母一级"},
    {"regex": r"^[a-z]\)\s*(.+)$", "level": 2, "name": "小写字母二级"},
    {"regex": r"^\([a-z]\)\s*(.+)$", "level": 2, "name": "小写字母括号"},

    # 带括号数字
    {"regex": r"^（(\d+)）\s*(.+)$", "level": 2, "name": "中文括号数字"},
    {"regex": r"^\((\d+)\)\s*(.+)$", "level": 2, "name": "英文括号数字"},
]


class HeadingRecognizer:
    """标题识别器

    支持多种识别策略，按优先级顺序执行：
    1. 样式识别（style）
    2. 编号识别（numbering）
    3. 自定义正则（custom）
    """

    def __init__(self, rules: Optional[List[Dict]] = None):
        """
        初始化识别器

        Args:
            rules: 识别规则列表，如果为 None 则使用默认规则
                   也可以传入包含 headingRules 键的 dict
        """
        # 处理 rules 可能是 dict 的情况（从模板传入）
        if isinstance(rules, dict):
            rules = rules.get('headingRules')
        self.rules = self._parse_rules(rules or self._default_rules())
        self._compiled_patterns = {}  # 编译后的正则缓存

    def _default_rules(self) -> List[Dict]:
        """获取默认规则配置"""
        return [
            {
                "id": "style-rule",
                "type": "style",
                "enabled": True,
                "priority": 1,
                "config": {
                    "stylePatterns": ["Heading", "标题"],
                    "levelMapping": {
                        "Heading 1": 1, "Heading 2": 2, "Heading 3": 3,
                        "标题 1": 1, "标题 2": 2, "标题 3": 3,
                        "Heading1": 1, "Heading2": 2, "Heading3": 3,
                    }
                }
            },
            {
                "id": "number-rule",
                "type": "numbering",
                "enabled": True,
                "priority": 2,
                "config": {
                    "patterns": DEFAULT_NUMBERING_PATTERNS
                }
            },
            {
                "id": "custom-rule",
                "type": "custom",
                "enabled": False,
                "priority": 5,
                "config": {
                    "patterns": []
                }
            }
        ]

    def _parse_rules(self, rules_data: List[Dict]) -> List[HeadingRule]:
        """解析规则配置"""
        rules = []
        for r in rules_data:
            rule = HeadingRule(
                id=r.get('id') or '',
                type=r.get('type') or 'custom',
                enabled=r.get('enabled', True),
                priority=r.get('priority', 1),
                config=r.get('config') or {}
            )
            rules.append(rule)
        # 按优先级排序
        return sorted(rules, key=lambda x: x.priority)

    def _compile_pattern(self, pattern: str) -> re.Pattern:
        """编译并缓存正则表达式"""
        if pattern not in self._compiled_patterns:
            self._compiled_patterns[pattern] = re.compile(pattern)
        return self._compiled_patterns[pattern]

    def recognize(self, paragraph, index: int) -> Optional[HeadingInfo]:
        """
        识别段落是否为标题

        Args:
            paragraph: python-docx Paragraph 对象
            index: 段落在文档中的索引

        Returns:
            HeadingInfo 或 None
        """
        text = paragraph.text.strip()
        if not text:
            return None

        # 按优先级顺序尝试各规则
        for rule in self.rules:
            if not rule.enabled:
                continue

            if rule.type == 'style':
                result = self.recognize_by_style(paragraph, rule.config, index)
            elif rule.type == 'numbering':
                result = self.recognize_by_numbering(paragraph, rule.config, index)
            elif rule.type == 'custom':
                result = self.recognize_by_custom(paragraph, rule.config, index)
            else:
                continue

            if result:
                return result

        return None

    def recognize_by_style(self, paragraph, config: Dict, index: int) -> Optional[HeadingInfo]:
        """
        基于样式识别标题

        Args:
            paragraph: python-docx Paragraph 对象
            config: 配置 {"stylePatterns": [...], "levelMapping": {...}}
            index: 段落索引

        Returns:
            HeadingInfo 或 None
        """
        style_name = paragraph.style.name if paragraph.style else ""
        style_patterns = config.get('stylePatterns') or []
        level_mapping = config.get('levelMapping') or {}

        # 检查样式名是否匹配
        for pattern in style_patterns:
            if pattern in style_name:
                # 尝试获取级别
                level = level_mapping.get(style_name, 0)
                if level == 0:
                    # 尝试从样式名中提取数字
                    match = re.search(r'(\d+)', style_name)
                    if match:
                        level = int(match.group(1))
                    else:
                        level = 1  # 默认一级

                if level > 0:
                    return HeadingInfo(
                        level=level,
                        text=paragraph.text.strip(),
                        index=index,
                        match_type='style',
                        matched_pattern=f"style:{style_name}",
                        original_text=paragraph.text
                    )

        return None

    def recognize_by_numbering(self, paragraph, config: Dict, index: int) -> Optional[HeadingInfo]:
        """
        基于编号格式识别标题

        按特异性排序：更多数字/符号的模式优先匹配

        Args:
            paragraph: python-docx Paragraph 对象
            config: 配置 {"patterns": [...]}
            index: 段落索引

        Returns:
            HeadingInfo 或 None
        """
        text = paragraph.text.strip()
        patterns = config.get('patterns') or DEFAULT_NUMBERING_PATTERNS

        # 按特异性排序（正则长度越长，特异性越高）
        sorted_patterns = sorted(patterns, key=lambda p: len(p.get('regex', '')), reverse=True)

        for pattern_info in sorted_patterns:
            regex = pattern_info.get('regex', '')
            level = pattern_info.get('level', 1)
            name = pattern_info.get('name') or ''

            if not regex:
                continue

            try:
                compiled = self._compile_pattern(regex)
                match = compiled.match(text)
                if match:
                    # 提取标题文本（最后一个捕获组）
                    groups = match.groups()
                    if groups:
                        # 最后一个组通常是标题文本
                        heading_text = groups[-1] if len(groups) > 1 else groups[0]
                        return HeadingInfo(
                            level=level,
                            text=heading_text.strip(),
                            index=index,
                            match_type='numbering',
                            matched_pattern=f"numbering:{name}",
                            original_text=text
                        )
            except re.error:
                continue

        return None

    def recognize_by_custom(self, paragraph, config: Dict, index: int) -> Optional[HeadingInfo]:
        """
        基于自定义正则识别标题

        Args:
            paragraph: python-docx Paragraph 对象
            config: 配置 {"patterns": [{"regex": "...", "level": 1}, ...]}
            index: 段落索引

        Returns:
            HeadingInfo 或 None
        """
        text = paragraph.text.strip()
        patterns = config.get('patterns') or []

        for pattern_info in patterns:
            regex = pattern_info.get('regex') or ''
            level = pattern_info.get('level', 1)

            if not regex:
                continue

            try:
                compiled = self._compile_pattern(regex)
                match = compiled.match(text)
                if match:
                    groups = match.groups()
                    heading_text = groups[-1] if groups else text
                    return HeadingInfo(
                        level=level,
                        text=heading_text.strip(),
                        index=index,
                        match_type='custom',
                        matched_pattern=f"custom:{regex[:30]}",
                        original_text=text
                    )
            except re.error:
                continue

        return None

    def recognize_all(self, doc) -> List[HeadingInfo]:
        """
        识别文档中所有标题

        Args:
            doc: python-docx Document 对象

        Returns:
            标题信息列表
        """
        headings = []
        for index, para in enumerate(doc.paragraphs):
            heading = self.recognize(para, index)
            if heading:
                headings.append(heading)
        return headings

    def update_rules(self, rules: List[Dict]):
        """更新识别规则"""
        # 处理 rules 可能是 dict 的情况
        if isinstance(rules, dict):
            rules = rules.get('headingRules')
        self.rules = self._parse_rules(rules or self._default_rules())
