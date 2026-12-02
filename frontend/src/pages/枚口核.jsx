import React, { useEffect, useState } from "react";
import { get } from "../api.js";

export default function 枚口核() {
  const [data, setData] = useState(null);
  const [账, set账] = useState([]);
  const [err, setErr] = useState("");
  const [请求口号, set请求口号] = useState("口甲");
  const [结点号, set结点号] = useState("");
  const [核, set核] = useState(null);
  const [核错, set核错] = useState("");

  async function load() {
    setErr("");
    try {
      const [d, z] = await Promise.all([get("/api/枚口核"), get("/api/跨口账")]);
      setData(d);
      set账(z);
    } catch (e) {
      setErr(String(e.message || e));
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function 核证() {
    set核错("");
    set核(null);
    try {
      const q = new URLSearchParams({ 请求口号, 结点号 });
      const v = await get(`/api/核证跨口?${q.toString()}`);
      set核(v);
    } catch (e) {
      set核错(String(e.message || e));
    }
  }

  const rows = data?.行 || [];
  const cols = rows[0] ? Object.keys(rows[0]) : [];

  return (
    <section>
      <h2 className="块题">枚口核</h2>
      <p className="说明">口态须与树根、钉中占位同票。下方核证跨口按四栏分列。</p>
      <div className="行钮">
        <button className="次" type="button" onClick={load}>
          刷新
        </button>
      </div>
      {err ? <p className="提示 错">{err}</p> : null}
      {data ? (
        <p className="提示">
          全过：{" "}
          <span className={data.全过 ? "徽通" : "徽破"}>{data.全过 ? "是" : "否"}</span>
        </p>
      ) : null}
      <div className="表外">
        <table>
          <thead>
            <tr>
              {cols.map((c) => (
                <th key={c}>{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i}>
                {cols.map((c) => (
                  <td key={c}>
                    {c === "核对" ? (
                      <span className={r[c] === "过" ? "徽通" : "徽破"}>{r[c]}</span>
                    ) : (
                      String(r[c] ?? "")
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3 className="块题" style={{ marginTop: "1.6rem" }}>
        核证跨口
      </h3>
      <p className="说明">请求口号、结点口号、占位有无、核对点四栏分列，只核不写。</p>
      <div className="行钮">
        <label className="字段">
          请求口号
          <input value={请求口号} onChange={(e) => set请求口号(e.target.value)} />
        </label>
        <label className="字段">
          结点号
          <input value={结点号} onChange={(e) => set结点号(e.target.value)} />
        </label>
        <button type="button" disabled={!结点号} onClick={核证}>
          核证
        </button>
      </div>
      {核错 ? <p className="提示 错">{核错}</p> : null}
      {核 ? (
        <div className="表外">
          <table>
            <thead>
              <tr>
                <th>请求口号</th>
                <th>结点口号</th>
                <th>占位有无</th>
                <th>核对点</th>
                <th>结论</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>{核.请求口号}</td>
                <td>{核.结点口号}</td>
                <td>{核.占位有无}</td>
                <td>{核.核对点}</td>
                <td>
                  <span className={核.结论 === "过" ? "徽通" : "徽破"}>{核.结论}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      ) : null}

      <h3 className="块题" style={{ marginTop: "1.6rem" }}>
        跨口落败账
      </h3>
      <p className="说明">跨口串绑拒证：请求口号与结点口号不一致时的失败闭记录。</p>
      <div className="表外">
        <table>
          <thead>
            <tr>
              <th>请求口号</th>
              <th>结点号</th>
              <th>结点口号</th>
              <th>接口序</th>
              <th>错码</th>
              <th>文案</th>
              <th>记时</th>
            </tr>
          </thead>
          <tbody>
            {账.length === 0 ? (
              <tr>
                <td colSpan={7}>暂无跨口落败</td>
              </tr>
            ) : (
              账.map((r) => (
                <tr key={r.账号}>
                  <td>{r.请求口号}</td>
                  <td>{r.结点号}</td>
                  <td>{r.结点口号}</td>
                  <td>{r.接口序}</td>
                  <td>
                    <span className="徽破">{r.错码}</span>
                  </td>
                  <td className="提示 错" style={{ margin: 0 }}>
                    {r.文案}
                  </td>
                  <td>{r.记时}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
