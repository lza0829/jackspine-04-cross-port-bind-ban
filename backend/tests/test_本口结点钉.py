"""本口结点钉：钉写闸的正面与单层校验。

只验「结点口号归属 = 请求口号」这一层：本口树上的结点在本口钉写框钉成，
邻口钉中仍须为零。不依赖前端禁用按钮，全部走后端写闸。
"""
import os
import tempfile

import pytest

# 测前指定临时库（与 test_邻口结点粘.py 各自独立命名，两文件禁止合并）
_tmpdir = tempfile.mkdtemp(prefix="jackspine-benkou-")
os.environ["数据目录"] = _tmpdir

from app.db import 连接, 库路径  # noqa: E402
from app.modules import 插脊枚举, 跨口串绑禁  # noqa: E402

口甲 = "口甲"
口乙 = "口乙"
邻 = {口甲: 口乙, 口乙: 口甲}


def 取根(c, 口号: str) -> str:
    row = c.execute(
        "SELECT 结点号 FROM 枚举树 WHERE 口号=? AND 父结点='' ORDER BY 入树时 LIMIT 1",
        (口号,),
    ).fetchone()
    assert row is not None, f"{口号} 应有树"
    return row["结点号"]


def 钉中(c, 口号: str) -> int:
    return c.execute(
        "SELECT COUNT(*) FROM 接口占位 WHERE 口号=? AND 态='钉'", (口号,)
    ).fetchone()[0]


def 跨口账(c):
    return [dict(r) for r in c.execute("SELECT * FROM 跨口账").fetchall()]


@pytest.fixture()
def 台():
    """净台：口甲口乙各一树、钉中为零。"""
    if 库路径.exists():
        库路径.unlink()
    c = 连接()
    插脊枚举.演示清台(c)
    插脊枚举.插(c, 口甲, 厂商="DemoVid", 产品="存储棒甲", 类码="08", 配置="cfg1")
    插脊枚举.插(c, 口乙, 厂商="DockVid", 产品="拓展坞乙", 类码="09", 配置="cfg2")
    yield c
    c.close()


@pytest.mark.parametrize("口号", [口甲, 口乙])
@pytest.mark.parametrize("接口序", range(12))
def test_本口钉成矩阵(台, 口号, 接口序):
    node = 取根(台, 口号)
    out = 插脊枚举.钉占位(台, node, 接口序, 请求口号=口号)
    assert out["口号"] == 口号
    assert out["请求口号"] == 口号
    assert 钉中(台, 口号) == 1
    # 邻口钉中数在本口钉成功后仍须为零
    assert 钉中(台, 邻[口号]) == 0


@pytest.mark.parametrize("口号", [口甲, 口乙])
@pytest.mark.parametrize("接口序", range(12))
def test_未附请求口号即拒矩阵(台, 口号, 接口序):
    node = 取根(台, 口号)
    with pytest.raises(插脊枚举.脊异常, match="跨口落败"):
        插脊枚举.钉占位(台, node, 接口序, 请求口号="")
    assert 钉中(台, 口号) == 0
    assert 钉中(台, 邻[口号]) == 0
    assert len(跨口账(台)) == 1


@pytest.mark.parametrize("口号", [口甲, 口乙])
@pytest.mark.parametrize("键", ["k1", "k2", "k3", "k4"])
def test_本口幂等重钉不二次(台, 口号, 键):
    node = 取根(台, 口号)
    a = 插脊枚举.钉占位(台, node, 0, 幂等键=键, 请求口号=口号)
    b = 插脊枚举.钉占位(台, node, 0, 幂等键=键, 请求口号=口号)
    assert a["占位号"] == b["占位号"]
    assert 钉中(台, 口号) == 1
    assert 钉中(台, 邻[口号]) == 0


@pytest.mark.parametrize("口号", [口甲, 口乙])
@pytest.mark.parametrize("先钉", [False, True])
def test_核证分列本口一致(台, 口号, 先钉):
    node = 取根(台, 口号)
    if 先钉:
        插脊枚举.钉占位(台, node, 0, 请求口号=口号)
    v = 跨口串绑禁.核证(台, 口号, node)
    assert v["请求口号"] == 口号          # 请求口号
    assert v["结点口号"] == 口号          # 结点口号
    assert v["占位有无"] == ("有" if 先钉 else "无")
    assert v["结论"] == "过"


def test_本口结点钉成(台):
    node = 取根(台, 口甲)
    out = 插脊枚举.钉占位(台, node, 0, 请求口号=口甲)
    assert out["占位号"].startswith("占-")
    assert 钉中(台, 口甲) == 1
    assert 钉中(台, 口乙) == 0
    assert 插脊枚举.枚口核(台, 口甲)["全过"] is True
    assert len(跨口账(台)) == 0


def test_口号分列对拍(台):
    """接口占位行与枚举树行：请求口号、结点口号各自成列，对拍口径一致。"""
    node = 取根(台, 口甲)
    插脊枚举.钉占位(台, node, 0, 请求口号=口甲)
    占 = dict(
        台.execute("SELECT * FROM 接口占位 WHERE 结点号=? AND 态='钉'", (node,)).fetchone()
    )
    树 = dict(台.execute("SELECT * FROM 枚举树 WHERE 结点号=?", (node,)).fetchone())
    # 两列分开存在，不是一列兼任
    assert "请求口号" in 占 and "口号" in 占
    assert 占["请求口号"] == 口甲
    assert 占["口号"] == 树["口号"] == 口甲          # 结点口号列 = 枚举树归属
    # 接口占位页展示时把「口号」列名写作「结点口号」，此处对拍口径一致
    assert 占["口号"] == 占["请求口号"]


def test_结点不在树上附口号也记证(台):
    with pytest.raises(插脊枚举.脊异常, match="跨口落败"):
        插脊枚举.钉占位(台, "结-无此结点", 0, 请求口号=口甲)
    rows = 跨口账(台)
    assert len(rows) == 1
    assert rows[0]["错码"] == "跨口串绑"
    assert rows[0]["结点口号"] == ""
    assert 钉中(台, 口甲) == 0 and 钉中(台, 口乙) == 0
