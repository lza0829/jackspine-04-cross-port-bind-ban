"""跨口串绑禁：钉写闸 + GET 核证跨口。

本题只贯通一层：**写时校验**。结点能否被钉，只认「结点口号归属」，
即枚举树里该结点所属的口号必须与请求口号一致；不以结点号前缀、
也不以票域前缀推断。读路径不做补校、不修正历史行，只做核证展示。

对外两条路径必须分开：
- 写闸 `写闸检查`：在钉写路径当场校验，跨口即拒并落跨口账；
- 核证 `核证`：GET 侧只核不写，返回请求口号 / 结点口号 / 占位有无 / 核对点。
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone


# 落败文案常量：四字「跨口落败」必须原样出现在文案里，供页面展示与断言。
落败文案 = "跨口落败：结点口号归属与请求口号不一致，钉写拒绝"
# 错码常量：跨口串绑，失败闭时写入跨口账，供断言。
错码 = "跨口串绑"

建表 = """
CREATE TABLE IF NOT EXISTS 跨口账 (
  账号 TEXT PRIMARY KEY,
  请求口号 TEXT NOT NULL,
  结点号 TEXT NOT NULL,
  结点口号 TEXT NOT NULL DEFAULT '',
  接口序 INTEGER NOT NULL DEFAULT 0,
  错码 TEXT NOT NULL,
  文案 TEXT NOT NULL,
  记时 TEXT NOT NULL
);
"""


class 串绑拒(Exception):
    """钉写闸的拒信号；仅在 module 内部使用，由钉写路径转成脊异常。"""

    def __init__(self, 文案: str, 错码_: str = 错码, 账号: str = ""):
        super().__init__(文案)
        self.文案 = 文案
        self.错码 = 错码_
        self.账号 = 账号


def _现在() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def 初始化(c) -> None:
    c.executescript(建表)


def 取结点(c, 结点号: str):
    return c.execute("SELECT * FROM 枚举树 WHERE 结点号=?", (结点号,)).fetchone()


def 记跨口败(
    c, 请求口号: str, 结点号: str, 结点口号: str, 接口序: int, 账号: str | None = None
) -> str:
    """把拒证落进跨口账。调用方负责提交。"""
    账号 = 账号 or f"跨口-{uuid.uuid4().hex[:10]}"
    ts = _现在()
    c.execute(
        "INSERT INTO 跨口账(账号,请求口号,结点号,结点口号,接口序,错码,文案,记时)"
        " VALUES(?,?,?,?,?,?,?,?)",
        (账号, 请求口号, 结点号, 结点口号, 接口序, 错码, 落败文案, ts),
    )
    return 账号


def 写闸检查(c, 请求口号: str, node, 接口序: int = 0) -> None:
    """钉写闸：当场校验结点所属口号；不一致即记败并抛串绑拒。

    只比较枚举树里登记的结点口号归属，不看结点号文本、不看票域前缀。
    """
    结点口号 = node["口号"] if node is not None else ""
    if node is not None and 结点口号 == 请求口号:
        return
    账号 = 记跨口败(c, 请求口号, node["结点号"] if node is not None else "", 结点口号, 接口序)
    raise 串绑拒(落败文案, 错码, 账号)


def 核证(c, 请求口号: str, 结点号: str) -> dict:
    """GET 核证跨口：只核不写、不补校。四栏：请求口号 / 结点口号 / 占位有无 / 核对点。"""
    node = 取结点(c, 结点号)
    结点口号 = node["口号"] if node is not None else ""
    钉 = c.execute(
        "SELECT * FROM 接口占位 WHERE 结点号=? AND 态='钉' ORDER BY 钉时",
        (结点号,),
    ).fetchall()
    占位口号 = ",".join(r["口号"] for r in 钉)
    占位请求口号 = ",".join(r["请求口号"] for r in 钉)
    跨口钉 = c.execute(
        "SELECT COUNT(*) FROM 接口占位 WHERE 结点号=? AND 态='钉' AND 请求口号!='' AND 请求口号!=口号",
        (结点号,),
    ).fetchone()[0]
    if node is None:
        核对点 = "结点不在枚举树上"
        结论 = "破"
    elif 结点口号 == 请求口号:
        核对点 = "结点口号与请求口号一致"
        结论 = "破" if 跨口钉 else "过"
    else:
        核对点 = "结点口号与请求口号不一致"
        结论 = "破"
    return {
        "请求口号": 请求口号,
        "结点号": 结点号,
        "结点口号": 结点口号,
        "占位有无": "有" if 钉 else "无",
        "占位口号": 占位口号,
        "占位请求口号": 占位请求口号,
        "核对点": 核对点,
        "结论": 结论,
    }
