"""文件处理工具"""

from pathlib import Path


def get_file_info(file_path):
    """
    获取文件信息

    Args:
        file_path: 文件路径

    Returns:
        dict: 文件信息
    """
    path = Path(file_path)
    if not path.exists():
        return None

    stat = path.stat()
    return {
        'name': path.name,
        'size': stat.st_size,
        'modified': stat.st_mtime
    }
