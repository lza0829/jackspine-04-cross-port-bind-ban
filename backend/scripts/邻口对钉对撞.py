# -*- coding: utf-8 -*-
"""邻口对钉对撞：真开两线程，两段对撞。

段一 本口对钉：两线程抢本口（口甲）结点同一接口序 → 恰一成一败。
段二 跨口对钉：两线程抢邻口（口乙）结点 → 两线程都失败闭（全拒，
          且不留半截残钉、不把口乙拉成忙绿）。

要求：
- 真双线程（barrier 齐发），不是循环连点两次；
- 败方失败闭（抛脊异常，不残忙绿）；
- 邻口钉中数在本口钉成功后仍须为零；
- 两线程各自独立连接（sqlite 默认 check_same_thread）。

输出最后一行 JSON 供测试解析。
"""
import json
import sqlite3
import sys
import threading

from app import seed
from app.db import 连接
from app.modules import 插脊枚举

口甲 = "口甲"
口乙 = "口乙"
抢接口序 = 5
跨口接口序 = 0

本口结果 = []
跨口结果 = []
锁 = threading.Lock()


def _根(c, 口号):
    return c.execute(
        "SELECT 结点号 FROM 枚举树 WHERE 口号=? AND 父结点='' ORDER BY 入树时 LIMIT 1",
        (口号,),
    ).fetchone()["结点号"]


def _钉中(c, 口号):
    return c.execute(
        "SELECT COUNT(*) FROM 接口占位 WHERE 口号=? AND 态='钉'", (口号,)
    ).fetchone()[0]


def _枪(闸, 结果桶, 结点口号, 请求口号, 接口序):
    c = 连接()
    try:
        node = _根(c, 结点口号)
        闸.wait(timeout=10)  # 真齐发
        try:
            out = 插脊枚举.钉占位(c, node, 接口序, 请求口号=请求口号)
            r = {"线程id": threading.get_ident(), "结果": "成", "占位号": out["占位号"]}
        except (插脊枚举.脊异常, sqlite3.IntegrityError, sqlite3.OperationalError) as e:
            r = {"线程id": threading.get_ident(), "结果": "败", "因": str(e)}
    finally:
        c.close()
    with 锁:
        结果桶.append(r)


def _对撞(结点口号, 请求口号, 接口序, 桶):
    闸 = threading.Barrier(2)
    a = threading.Thread(target=_枪, args=(闸, 桶, 结点口号, 请求口号, 接口序))
    b = threading.Thread(target=_枪, args=(闸, 桶, 结点口号, 请求口号, 接口序))
    a.start()
    b.start()
    a.join(timeout=30)
    b.join(timeout=30)
    return not (a.is_alive() or b.is_alive())


def main() -> int:
    # 独立可跑：库空则建表并 seed 口甲口乙各一树，再对撞。
    seed.初始化库()
    c0 = 连接()
    try:
        if c0.execute("SELECT COUNT(*) FROM 枚举树").fetchone()[0] == 0:
            插脊枚举.演示清台(c0)
            插脊枚举.演示插棒(c0, 口甲)
            插脊枚举.演示盘树(c0, 口乙)
        前 = _钉中(c0, 口甲)
    finally:
        c0.close()

    # 段一：本口对钉，恰一成一败。
    收敛 = _对撞(口甲, 口甲, 抢接口序, 本口结果)
    if not 收敛:
        print(json.dumps({"错": "本口线程未收敛", "本口线程": 本口结果}, ensure_ascii=False))
        return 2
    成 = sum(1 for r in 本口结果 if r["结果"] == "成")
    败 = sum(1 for r in 本口结果 if r["结果"] == "败")

    # 段二：跨口对钉，两线程都失败闭。
    if not _对撞(口乙, 口甲, 跨口接口序, 跨口结果):
        print(json.dumps({"错": "跨口线程未收敛", "跨口线程": 跨口结果}, ensure_ascii=False))
        return 2
    跨口成 = sum(1 for r in 跨口结果 if r["结果"] == "成")
    跨口败 = sum(1 for r in 跨口结果 if r["结果"] == "败")

    c = 连接()
    try:
        邻钉 = _钉中(c, 口乙)
        本钉 = _钉中(c, 口甲)
        抢槽钉 = c.execute(
            "SELECT COUNT(*) FROM 接口占位 WHERE 结点号=? AND 接口序=? AND 态='钉'",
            (_根(c, 口甲), 抢接口序),
        ).fetchone()[0]
        乙态 = c.execute("SELECT 态 FROM 宿主口册 WHERE 口号=?", (口乙,)).fetchone()["态"]
    finally:
        c.close()

    print(
        json.dumps(
            {
                "线程数": 2,
                "本口线程": 本口结果,
                "本口成": 成,
                "本口败": 败,
                "跨口线程": 跨口结果,
                "跨口成": 跨口成,
                "跨口败": 跨口败,
                "抢槽钉": 抢槽钉,
                "本口钉中": 本钉,
                "邻口钉中": 邻钉,
                "邻口态": 乙态,
            },
            ensure_ascii=False,
        )
    )
    return (
        0
        if (
            成 == 1
            and 败 == 1
            and 跨口成 == 0
            and 跨口败 == 2
            and 邻钉 == 0
            and 抢槽钉 == 1
            and 本钉 == 前 + 1
            and 乙态 == "有树"          # 半截跨钉不得残忙绿
        )
        else 1
    )


if __name__ == "__main__":
    sys.exit(main())
