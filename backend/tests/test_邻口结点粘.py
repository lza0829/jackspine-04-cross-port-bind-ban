"""邻口结点粘：跨口串绑禁的拒证与失败闭。

拿邻口（口乙）树上的结点粘进口甲钉写框：必须整拒并落跨口账；
本口（口甲）钉中仍须为零。另验半截跨钉杀进程拉起后钉中清零。
两文件禁止合并：本文件只做「邻口」侧。
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

_tmpdir = tempfile.mkdtemp(prefix="jackspine-linkou-")
os.environ["数据目录"] = _tmpdir

from app.db import 连接, 库路径  # noqa: E402
from app.modules import 插脊枚举, 跨口串绑禁  # noqa: E402

口甲 = "口甲"
口乙 = "口乙"
承台目录 = Path(__file__).resolve().parent.parent.parent
预置目录 = 承台目录 / "fixtures"
脚本 = Path(__file__).resolve().parent.parent / "scripts" / "邻口对钉对撞.py"


def 读料(名: str) -> dict:
    return json.loads((预置目录 / 名).read_text(encoding="utf-8"))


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
    if 库路径.exists():
        库路径.unlink()
    c = 连接()
    插脊枚举.演示清台(c)
    插脊枚举.插(c, 口甲, 厂商="DemoVid", 产品="存储棒甲", 类码="08", 配置="cfg1")
    插脊枚举.插(c, 口乙, 厂商="DockVid", 产品="拓展坞乙", 类码="09", 配置="cfg2")
    yield c
    c.close()


@pytest.mark.parametrize("粘口", [口甲, 口乙])
@pytest.mark.parametrize("接口序", range(12))
def test_邻口结点粘整拒(台, 粘口, 接口序):
    """邻口结点粘进本口写框：整拒，且本口钉中仍空（两件事分开断）。"""
    本口 = 粘口
    邻口 = 口乙 if 粘口 == 口甲 else 口甲
    node = 取根(台, 邻口)                       # 结点归邻口
    with pytest.raises(插脊枚举.脊异常, match="跨口落败"):
        插脊枚举.钉占位(台, node, 接口序, 请求口号=本口)
    # 1) 整拒留证
    rows = 跨口账(台)
    assert len(rows) == 1
    assert rows[0]["错码"] == "跨口串绑"
    assert rows[0]["请求口号"] == 本口
    assert rows[0]["结点口号"] == 邻口
    # 2) 本口钉中仍空
    assert 钉中(台, 本口) == 0
    assert 钉中(台, 邻口) == 0


@pytest.mark.parametrize("粘口", [口甲, 口乙])
@pytest.mark.parametrize("接口序", range(12))
def test_核证跨口点破(台, 粘口, 接口序):
    """GET 核证跨口：请求口号 / 结点口号 / 占位有无 / 核对点四栏分列。"""
    本口 = 粘口
    邻口 = 口乙 if 粘口 == 口甲 else 口甲
    node = 取根(台, 邻口)
    v = 跨口串绑禁.核证(台, 本口, node)
    assert v["请求口号"] == 本口
    assert v["结点口号"] == 邻口
    assert v["占位有无"] == "无"
    assert v["核对点"] == "结点口号与请求口号不一致"
    assert v["结论"] == "破"


@pytest.mark.parametrize("接口序", range(8))
def test_落败文案原样可断言(台, 接口序):
    node = 取根(台, 口乙)
    with pytest.raises(插脊枚举.脊异常, match="跨口落败"):
        插脊枚举.钉占位(台, node, 接口序, 请求口号=口甲)
    assert 跨口串绑禁.落败文案.startswith("跨口落败")
    assert "跨口落败" in 跨口串绑禁.落败文案
    assert 跨口账(台)[0]["文案"] == 跨口串绑禁.落败文案
    assert 钉中(台, 口甲) == 0 and 钉中(台, 口乙) == 0


def test_揭掉本口树后邻口结点仍拒(台):
    """揭掉口甲整棵树后，拿口乙结点请求口甲：仍整拒，本口钉中仍空。"""
    node乙 = 取根(台, 口乙)
    插脊枚举.拔(台, 口甲)                       # 口甲无钉，可净拔
    assert 台.execute("SELECT COUNT(*) FROM 枚举树 WHERE 口号=?", (口甲,)).fetchone()[0] == 0
    with pytest.raises(插脊枚举.脊异常, match="跨口落败"):
        插脊枚举.钉占位(台, node乙, 0, 请求口号=口甲)
    assert 钉中(台, 口甲) == 0
    assert len(跨口账(台)) == 1


def test_邻口对钉真双线程失败闭(台):
    """真开两线程对同一结点同一接口序：恰一成一败，失败闭，无半截残钉。"""
    台.close()
    env = dict(os.environ)
    env["PYTHONPATH"] = str(承台目录 / "backend")
    env["数据目录"] = str(库路径.parent)
    proc = subprocess.run(
        [sys.executable, str(脚本)],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout.strip().splitlines()[-1])
    assert out["线程数"] == 2
    assert len({t["线程id"] for t in out["本口线程"]}) == 2, "连点两次不算双线程"
    assert out["本口成"] == 1 and out["本口败"] == 1, out
    assert out["抢槽钉"] == 1, out
    # 跨口并发对钉须失败闭：两线程全拒
    assert len({t["线程id"] for t in out["跨口线程"]}) == 2
    assert out["跨口成"] == 0 and out["跨口败"] == 2, out
    for t in out["跨口线程"]:
        assert "跨口落败" in t["因"]
    assert out["邻口钉中"] == 0, "邻口钉中数在本口钉成功后仍须为零"
    assert out["邻口态"] == "有树", "半截跨钉不得残忙绿"
    c = 连接()
    try:
        assert 钉中(c, 口甲) + 钉中(c, 口乙) == 1
    finally:
        c.close()


def test_半截跨钉清零(台):
    """半截跨钉：子进程写钉未提交即被 kill -9，拉起后钉中水位必须回零。"""
    台.close()
    work = Path(tempfile.mkdtemp(prefix="halfbind-"))
    marker = work / "ready"
    child = (
        "import os,time\n"
        "from app.db import 连接\n"
        "c=连接()\n"
        "c.execute(\"BEGIN\")\n"
        f"node=c.execute(\"SELECT 结点号 FROM 枚举树 WHERE 口号='口乙'\").fetchone()['结点号']\n"
        "c.execute(\"INSERT INTO 接口占位(占位号,结点号,口号,请求口号,接口序,态,幂等键,钉时,释时)\"\n"
        "          \" VALUES('占-半截',?,?,?,?, '钉','','2026-01-01T00:00:00Z','')\",\n"
        "          (node,'口乙','口甲',0))\n"
        "c.execute(\"UPDATE 宿主口册 SET 态='忙' WHERE 口号='口乙'\")\n"
        f"open({str(marker)!r},'w').write('ready')\n"
        "time.sleep(60)\n"
    )
    env = dict(os.environ)
    env["PYTHONPATH"] = str(承台目录 / "backend")
    env["数据目录"] = str(库路径.parent)
    p = subprocess.Popen([sys.executable, "-c", child], env=env)
    try:
        t0 = time.time()
        while not marker.exists() and time.time() - t0 < 30:
            time.sleep(0.1)
        assert marker.exists(), "子进程未进入半截写入"
        p.kill()                                   # 中途杀进程
        p.wait(timeout=10)
    finally:
        if p.poll() is None:
            p.kill()
    # 拉起：重开库，未提交的半截钉必须已回滚
    c = 连接()
    try:
        c.execute("BEGIN")
        c.execute("ROLLBACK")                      # 触发回滚日志恢复
        assert c.execute("SELECT COUNT(*) FROM 接口占位 WHERE 态='钉'").fetchone()[0] == 0
        assert 钉中(c, 口甲) == 0 and 钉中(c, 口乙) == 0
        assert c.execute("SELECT 态 FROM 宿主口册 WHERE 口号='口乙'").fetchone()["态"] == "有树"
        assert 跨口串绑禁.核证(c, 口甲, 取根(c, 口乙))["占位有无"] == "无"
    finally:
        c.close()
