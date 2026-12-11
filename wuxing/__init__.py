"""五行数字参考工具的核心包。

对外只暴露两个入口：
- build_reading：一次完整读数（含解释文本）
- Reading / Chart / Pillar：只读数据模型
"""

from .models import Chart, Pillar, Reading
from .rules import build_reading

__all__ = ["build_reading", "Reading", "Chart", "Pillar"]
