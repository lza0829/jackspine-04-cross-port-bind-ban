import React, { useCallback, useEffect, useState } from "react";
import { get, post } from "../api.js";

// 列名映射：接口占位行里「口号」是结点口号归属，「请求口号」是写框请求。
const 列名 = {
  占位号: "占位号",
  结点号: "结点号",
  请求口号: "请求口号",
  口号: "结点口号",
  接口序: "接口序",
  态: "态",
  幂等键: "幂等键",
  钉时: "钉时",
  释时: "释时",
};

export default function 接口占位() {
  const [rows, setRows] = useState([]);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [请求口号, set请求口号] = useState("口甲");
  const [结点号, set结点号] = useState("");
  const [接口序, set接口序] = useState(0);

  const load = useCallback(async () => {
    setRows(await get("/api/接口占位"));
  }, []);

  useEffect(() => {
    load().catch((e) => setErr(String(e.message || e)));
  }, [load]);

  async function 钉() {
    setErr("");
    setMsg("");
    try {
      const out = await post("/api/钉占位", {
        结点号,
        请求口号,
        接口序: Number(接口序) || 0,
      });
      setMsg(`钉成 ${out.占位号}（请求口号 ${out.请求口号}，结点口号 ${out.口号}）`);
      await load();
    } catch (e) {
      // 跨口落败文案原样展示
      setErr(String(e.message || e));
    }
  }

  const cols = rows[0] ? Object.keys(rows[0]) : [];

  return (
    <section>
      <h2 className="块题">接口占位</h2>
      <p className="说明">
        钉写框须填请求口号；写闸当场校验结点口号归属，跨口即拒。释钉后才允许净拔。
      </p>
      <div className="行钮">
        <label className="字段">
          请求口号
          <input
            value={请求口号}
            onChange={(e) => set请求口号(e.target.value)}
            placeholder="口甲"
          />
        </label>
        <label className="字段">
          结点号
          <input
            value={结点号}
            onChange={(e) => set结点号(e.target.value)}
            placeholder="从枚举树复制结点号"
          />
        </label>
        <label className="字段">
          接口序
          <input
            type="number"
            value={接口序}
            onChange={(e) => set接口序(e.target.value)}
          />
        </label>
        <button type="button" onClick={钉} disabled={!结点号}>
          钉写框
        </button>
        <button className="次" type="button" onClick={() => load().catch((e) => setErr(String(e.message || e)))}>
          刷新
        </button>
      </div>
      {msg ? <p className="提示">{msg}</p> : null}
      {err ? <p className="提示 错">{err}</p> : null}
      <div className="表外">
        <table>
          <thead>
            <tr>
              {cols.map((c) => (
                <th key={c}>{列名[c] || c}</th>
              ))}
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={(cols.length || 1) + 1}>暂无行</td>
              </tr>
            ) : (
              rows.map((r) => (
                <tr key={r.占位号}>
                  {cols.map((c) => (
                    <td key={c}>{String(r[c] ?? "")}</td>
                  ))}
                  <td>
                    {r.态 === "钉" ? (
                      <button
                        type="button"
                        onClick={async () => {
                          setErr("");
                          try {
                            await post(`/api/释占位/${r.占位号}`);
                            setMsg(`已释 ${r.占位号}`);
                            await load();
                          } catch (e) {
                            setErr(String(e.message || e));
                          }
                        }}
                      >
                        释钉
                      </button>
                    ) : (
                      "—"
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
