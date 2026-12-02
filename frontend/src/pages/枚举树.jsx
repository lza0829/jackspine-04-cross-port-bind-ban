import React, { useEffect, useState } from "react";
import { get, post } from "../api.js";

// 枚举树页：结点口号是本口归属；请求口号是钉写框当场填的，分列对拍。
export default function 枚举树() {
  const [rows, setRows] = useState([]);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [请求口号, set请求口号] = useState("口甲");

  async function load() {
    setErr("");
    try {
      setRows(await get("/api/枚举树"));
    } catch (e) {
      setErr(String(e.message || e));
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function 粘钉(结点号) {
    setErr("");
    setMsg("");
    try {
      const out = await post("/api/钉占位", { 结点号, 请求口号, 接口序: 0 });
      setMsg(`钉成 ${out.占位号}（请求口号 ${out.请求口号}，结点口号 ${out.口号}）`);
      await load();
    } catch (e) {
      // 拿邻口结点来钉时，跨口落败文案原样红字展示
      setErr(`【${请求口号}】${String(e.message || e)}`);
    }
  }

  if (!rows.length) {
    return (
      <section>
        <h2 className="块题">枚举树</h2>
        <p className="说明">插上后按描述符长出的结点树。</p>
        {err ? <p className="提示 错">{err}</p> : null}
        <p className="提示">暂无结点。先到总览台插棒 / 盘树。</p>
      </section>
    );
  }

  return (
    <section>
      <h2 className="块题">枚举树</h2>
      <p className="说明">
        结点口号列是本口归属；请求口号列由钉写框当场填。粘邻口结点进来钉即红。
      </p>
      <div className="行钮">
        <label className="字段">
          请求口号
          <input value={请求口号} onChange={(e) => set请求口号(e.target.value)} />
        </label>
        <button className="次" type="button" onClick={load}>
          刷新
        </button>
      </div>
      {msg ? <p className="提示">{msg}</p> : null}
      {err ? <p className="提示 错">{err}</p> : null}
      <div className="表外">
        <table>
          <thead>
            <tr>
              <th>结点号</th>
              <th>结点口号</th>
              <th>请求口号</th>
              <th>父结点</th>
              <th>层深</th>
              <th>类码摘要</th>
              <th>名</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.结点号}>
                <td>{r.结点号}</td>
                <td>{r.口号}</td>
                <td>{请求口号}</td>
                <td>{r.父结点}</td>
                <td>{r.层深}</td>
                <td>{r.类码摘要}</td>
                <td>{r.名}</td>
                <td>
                  <button type="button" onClick={() => 粘钉(r.结点号)}>
                    钉
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
