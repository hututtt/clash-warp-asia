# clash.yaml — Actions 实测存活节点 + WARP（v4）

Mihomo / Clash 配置：GitHub Actions 实测存活的公开节点自动测速 + 自注册免费 WARP 兜底，国内流量直连。

## v4 变更（2026-12-29，GitHub Actions 实测）

候选池 `pool.yaml` 共 258 条（v2 亚洲候选 226 + v3 CF 前置 40，去重），
由 GitHub Actions run
[#1 / 52345722433](https://github.com/hututtt/clash-warp-asia/actions/runs/52345722433)
在境外 runner 上用 mihomo 逐个测 `https://cp.cloudflare.com/generate_204` 延迟，
结果在 `results.json` / `results.md`。

- **活 29 / 258**，且 29 条全部是亚洲标记：日本 14 / 新加坡 9 / 香港 5 / 韩国 1；
  ss 21 / vmess 4 / vless 4。境外 runner 延迟 254–3934ms（最快为 HK 节点 254ms）。
- `ASIA-AUTO` 只放这 29 条实测活节点，按境外延迟升序；`JP-RELAY` 取前 10 条。
- **注意：境外 runner 活 ≠ 国内能用。** 公开节点在国内可能被墙或 QoS，
  最终以客户端 url-test 为准；v1/v2 的亚洲池就是在国内基本全灭的。
- WARP 结构同 v3 不变（见下）。

## 结构

- `PROXY`（select）：`WARP` / `ASIA-AUTO` / `DIRECT`
- `WARP`（select，手动切换）：`WARP-DIRECT-195`（162.159.195.1:2408，真机实测
  213–227ms，trace 落点 colo=LAX、loc=CN）→ `WARP-JP-RELAY`
  （WireGuard 经 `JP-RELAY` 组 `dialer-proxy` 中转到 162.159.192.3:2408），MTU 1280。
  同账号多入口不做自动健康检查（v2 五入口 fallback 全灭的教训）。
- `ASIA-AUTO`（url-test，generate_204，600s，lazy，容差 50ms）：29 条 Actions 实测活节点
- `JP-RELAY`（url-test，600s，lazy）：活节点延迟前 10 条，作 WARP 中转候选
- 规则：Loyalsoldier/clash-rules 的 `private` / `lancidr` / `direct` / `cncidr`
  规则集（jsDelivr）直连，其余 `MATCH,PROXY`

## 历史实测

- v1：`ASIA-AUTO` 40 条亚洲节点真机基本全灭；WARP fallback 选中
  `WARP-DIRECT-195` 227ms 能通，192.3 / 193.1 超时。
- v2：72 条亚洲节点 + 五条同账号 WireGuard 入口 fallback，**一个都连不上，包括 WARP**。
  疑似同账号多入口被健康检查并发拨号、会话互相踢。
- v3：WARP 砍到 2 条改 select；亚洲池改 CF 前置 40 条（未实测）。
- v4：亚洲池改为 Actions 实测活的 29 条。

## 说明

WARP 为 wgcf 方式自注册的免费账号（入口 IP 未用默认域名），私钥在 `clash.yaml` 里，
拿到文件/链接的人都能用这个账号。日本中转要求中转节点支持 UDP，公开节点不保证；
直连不通时在 WARP 组手动切到 `WARP-JP-RELAY` 试，落点是否离开 LAX 以
`https://cp.cloudflare.com/cdn-cgi/trace` 的 `colo=` 为准。
