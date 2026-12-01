"""
images.py —— 多图字段的序列化
数据库中用逗号分隔的文本存储多张图片 URL（URL 中不含逗号）。
"""


def dump_images(urls: list[str]) -> str:
    """列表转存储字符串，去空去重"""
    seen: list[str] = []
    for url in urls:
        value = (url or '').strip()
        if value and value not in seen:
            seen.append(value)
    return ','.join(seen)


def load_images(text: str | None, legacy: str | None = None) -> list[str]:
    """存储字符串转列表；旧数据回退到单图字段"""
    if text:
        return [item for item in text.split(',') if item]
    if legacy:
        return [legacy]
    return []
