"""业务路由汇总：结论审阅联专用路由先于通用资源路由注册，避免动态路径抢先匹配。

main.py 按 ROUTERS 顺序 include 各模块的 ``router``；专用固定前缀路由排在
``resource`` 的 /api/{module} 动态路由之前。
"""
from __future__ import annotations

from app.routers import resource, review_docket

ROUTERS = [review_docket, resource]
