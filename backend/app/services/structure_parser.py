"""文档结构解析器

解析 Word 文档的层级结构，构建标题树并提取内容块。
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from docx import Document

from .heading_parser import HeadingRecognizer, HeadingInfo


@dataclass
class TreeNode:
    """层级树节点"""
    level: int
    text: str
    index: int  # 段落索引
    content_preview: str = ""
    content: str = ""  # 完整内容
    children: List['TreeNode'] = field(default_factory=list)
    match_type: str = ""
    matched_pattern: str = ""

    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "level": self.level,
            "text": self.text,
            "index": self.index,
            "contentPreview": self.content_preview[:100] if self.content_preview else "",
            "content": self.content,
            "children": [child.to_dict() for child in self.children],
            "matchType": self.match_type,
            "matchedPattern": self.matched_pattern
        }


@dataclass
class ContentBlock:
    """内容块"""
    heading: Optional[HeadingInfo]
    content: str
    start_index: int
    end_index: int
    level: int


class DocumentStructureParser:
    """文档结构解析器

    解析 Word 文档的层级结构，支持：
    - 多种标题识别规则
    - 层级树构建
    - 内容块提取
    """

    def __init__(self, rules: Optional[List[Dict]] = None):
        """
        初始化解析器

        Args:
            rules: 标题识别规则列表
        """
        self.recognizer = HeadingRecognizer(rules)

    def parse(self, doc: Document, rules: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """
        解析文档结构

        Args:
            doc: python-docx Document 对象
            rules: 可选的识别规则（覆盖初始化时的规则）

        Returns:
            {
                "headings": [...],  # 识别到的标题列表
                "hierarchyTree": [...],  # 层级树
                "levelStats": {...},  # 各级别统计
                "totalParagraphs": int
            }
        """
        if rules:
            self.recognizer.update_rules(rules)

        # 识别所有标题
        headings = self.recognizer.recognize_all(doc)

        # 构建层级树
        tree = self.build_hierarchy_tree(headings)

        # 统计各级别数量
        level_stats = {}
        for h in headings:
            level_str = str(h.level)
            level_stats[level_str] = level_stats.get(level_str, 0) + 1

        # 提取内容预览
        self._attach_content_preview(doc, tree)

        return {
            "headings": [self._heading_to_dict(h) for h in headings],
            "hierarchyTree": [node.to_dict() for node in tree],
            "levelStats": level_stats,
            "totalParagraphs": len(doc.paragraphs)
        }

    def _heading_to_dict(self, heading: HeadingInfo) -> Dict:
        """将 HeadingInfo 转换为字典"""
        return {
            "level": heading.level,
            "text": heading.text,
            "index": heading.index,
            "matchType": heading.match_type,
            "matchedPattern": heading.matched_pattern,
            "originalText": heading.original_text
        }

    def build_hierarchy_tree(self, headings: List[HeadingInfo]) -> List[TreeNode]:
        """
        构建层级树

        使用栈结构，遇到高层级标题时弹出栈，低层级标题时压入栈

        Args:
            headings: 标题信息列表

        Returns:
            根节点列表（可能有多个一级标题）
        """
        if not headings:
            return []

        roots = []
        stack = []  # 栈，存储当前路径上的节点

        for heading in headings:
            node = TreeNode(
                level=heading.level,
                text=heading.text,
                index=heading.index,
                match_type=heading.match_type,
                matched_pattern=heading.matched_pattern
            )

            # 弹出栈中级别 >= 当前级别的节点
            while stack and stack[-1].level >= heading.level:
                stack.pop()

            if stack:
                # 当前节点是栈顶节点的子节点
                stack[-1].children.append(node)
            else:
                # 当前节点是根节点
                roots.append(node)

            # 将当前节点压入栈
            stack.append(node)

        return roots

    def _attach_content_preview(self, doc: Document, tree: List[TreeNode]):
        """
        为树节点附加内容预览

        Args:
            doc: Document 对象
            tree: 层级树
        """
        # 收集所有节点及其下一个节点的索引
        all_nodes = []

        def collect_nodes(nodes: List[TreeNode]):
            for node in nodes:
                all_nodes.append(node)
                collect_nodes(node.children)

        collect_nodes(tree)

        # 按索引排序
        all_nodes.sort(key=lambda n: n.index)

        # 提取每个节点的内容
        for i, node in enumerate(all_nodes):
            # 确定内容范围
            start_idx = node.index + 1
            if i + 1 < len(all_nodes):
                end_idx = all_nodes[i + 1].index
            else:
                end_idx = len(doc.paragraphs)

            # 提取内容
            content_parts = []
            for idx in range(start_idx, end_idx):
                if idx < len(doc.paragraphs):
                    text = doc.paragraphs[idx].text.strip()
                    if text:
                        content_parts.append(text)

            content = "\n".join(content_parts)
            node.content = content
            node.content_preview = content[:100] + "..." if len(content) > 100 else content

    def extract_content_blocks(self, doc: Document, tree: List[TreeNode],
                                split_level: int = 2) -> List[ContentBlock]:
        """
        按层级提取内容块

        Args:
            doc: Document 对象
            tree: 层级树
            split_level: 分割级别，只处理该级别的标题

        Returns:
            内容块列表
        """
        blocks = []

        # 收集所有标题（按索引排序）
        all_headings = []

        def collect_headings(nodes: List[TreeNode]):
            for node in nodes:
                all_headings.append(node)
                collect_headings(node.children)

        collect_headings(tree)
        all_headings.sort(key=lambda n: n.index)

        # 提取内容块 - 只处理指定级别的标题
        for i, node in enumerate(all_headings):
            # 只处理指定级别的标题
            if node.level != split_level:
                continue

            # 确定内容范围
            start_idx = node.index + 1

            # 找到下一个同级或更高级标题
            end_idx = len(doc.paragraphs)
            for j in range(i + 1, len(all_headings)):
                if all_headings[j].level <= node.level:
                    end_idx = all_headings[j].index
                    break

            # 提取内容（跳过子标题）
            content_parts = []
            for idx in range(start_idx, end_idx):
                if idx < len(doc.paragraphs):
                    # 检查这个段落是否是子标题
                    is_child_heading = False
                    for h in all_headings:
                        if h.index == idx and h.level > node.level:
                            is_child_heading = True
                            break
                    if not is_child_heading:
                        text = doc.paragraphs[idx].text.strip()
                        if text:
                            content_parts.append(text)

            blocks.append(ContentBlock(
                heading=HeadingInfo(
                    level=node.level,
                    text=node.text,
                    index=node.index,
                    match_type=node.match_type,
                    matched_pattern=node.matched_pattern
                ),
                content="\n".join(content_parts),
                start_index=start_idx,
                end_index=end_idx,
                level=node.level
            ))

        return blocks

    def get_flattened_structure(self, doc: Document, rules: Optional[List[Dict]] = None,
                                 split_level: int = 2) -> List[Dict]:
        """
        获取扁平化的文档结构

        按顺序返回所有标题和内容，便于后续映射处理

        Args:
            doc: Document 对象
            rules: 识别规则
            split_level: 分割级别

        Returns:
            [{"level": int, "text": str, "content": str, "index": int, "parentPath": {level: text}}, ...]
        """
        result = self.parse(doc, rules)
        tree = [self._dict_to_node(n) for n in result["hierarchyTree"]]

        # 构建所有节点的父路径映射
        all_nodes = []
        def collect_with_path(nodes: List[TreeNode], parent_path: Dict[int, str]):
            for node in nodes:
                current_path = {**parent_path, node.level: node.text}
                all_nodes.append({
                    'node': node,
                    'parent_path': {k: v for k, v in parent_path.items()}  # 不包含当前节点
                })
                collect_with_path(node.children, current_path)

        collect_with_path(tree, {})

        # 按索引排序
        all_nodes.sort(key=lambda x: x['node'].index)

        # 只保留指定级别的节点
        filtered_nodes = [n for n in all_nodes if n['node'].level == split_level]

        # 提取内容块
        blocks = self.extract_content_blocks(doc, tree, split_level)

        # 创建索引到 block 的映射
        block_by_index = {b.heading.index: b for b in blocks if b.heading}

        flattened = []
        for item in filtered_nodes:
            node = item['node']
            parent_path = item['parent_path']
            block = block_by_index.get(node.index)

            flattened.append({
                "level": node.level,
                "text": node.text,
                "content": block.content if block else "",
                "index": node.index,
                "matchType": node.match_type,
                "parentPath": parent_path,  # 父标题路径
                # 新增：内容范围信息，用于图片匹配
                "contentStartIndex": block.start_index if block else node.index + 1,
                "contentEndIndex": block.end_index if block else node.index + 1
            })

        return flattened

    def _dict_to_node(self, data: Dict) -> TreeNode:
        """将字典转换为 TreeNode"""
        node = TreeNode(
            level=data["level"],
            text=data["text"],
            index=data["index"],
            content_preview=data.get("contentPreview") or "",
            content=data.get("content") or "",
            match_type=data.get("matchType") or "",
            matched_pattern=data.get("matchedPattern") or ""
        )
        for child in data.get("children") or []:
            node.children.append(self._dict_to_node(child))
        return node


def parse_document_structure(doc: Document, rules: Optional[List[Dict]] = None) -> Dict:
    """
    便捷函数：解析文档结构

    Args:
        doc: Document 对象
        rules: 识别规则

    Returns:
        解析结果
    """
    parser = DocumentStructureParser(rules)
    return parser.parse(doc)
