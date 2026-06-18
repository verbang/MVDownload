# 资源提供商抽象接口

from abc import ABC, abstractmethod
from typing import List


class ResourceProvider(ABC):
    """资源提供商抽象基类

    所有资源提供商必须实现此接口，提供统一的搜索和解析方法。
    """

    name: str  # 提供商名称

    @abstractmethod
    async def search(self, query: str, timeout: float | None = None) -> List[dict]:
        """搜索资源，返回原始结果列表

        Args:
            query: 搜索关键词
            timeout: 请求超时时间（秒），为 None 时使用默认值

        Returns:
            原始结果列表，每个元素为提供商特定的原始数据字典
        """
        pass

    @abstractmethod
    def parse_result(self, raw: dict) -> dict:
        """解析单条原始结果为标准格式

        Args:
            raw: 提供商返回的原始结果字典

        Returns:
            标准化的结果字典，包含以下字段：
            - provider: 提供商名称
            - title: 资源标题
            - magnet_uri: 完整 magnet 链接
            - info_hash: info hash（用于去重）
            - size_bytes: 文件大小（可选）
            - seeders: 做种数（可选）
            - leechers: 下载数（可选）
            - published_at: 发布时间（可选）
            - detail_url: 详情页链接（可选）
            - raw: 原始响应数据
        """
        pass
