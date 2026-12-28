# clash.yaml — CF 前置线路 + WARP（v3）

Mihomo / Clash 配置：Cloudflare 前置公开节点自动测速 + 自注册免费 WARP 兜底，国内流量直连。

## v3 变更（2026-12-29，基于 v2 真机实测）

真机实测回顾：

- v1：`ASIA-AUTO` 40 条亚洲节点基本全灭；WARP fallback 最终选中
  `WARP-DIRECT-195`（`162.159.195.1:2408`）227ms 能通，192.3 / 193.1 超时。
- v2：72 条亚洲节点 + 五条同账号 WireGuard 入口（195.1/.2/.3/.4 + 日本中转）
  组成 fallback，**一个都连不上，包括 WARP**。疑似根因：同一 WARP 账号的多个
  入口被 fallback 健康检查并发拨号，WireGuard 会话互相踢。

v3 针对性修复：

- **WARP 只保留两个 proxy**：`WARP-DIRECT-195`（162.159.195.1:2408，已验证 227ms）
  和 `WARP-JP-RELAY`（经 `JP-RELAY` 组 `dialer-proxy` 中转到 162.159.192.3:2408）；
  删除 195.2/.3/.4。
- **WARP 组改 `select`**（不再用 fallback/url-test，避免自动并发测速同账号多入口），
  顺序直连第一、日本中转第二，需手动切换。`PROXY` 顺序仍为 WARP / ASIA-AUTO / DIRECT。
- **亚洲池改只挑 Cloudflare 前置型节点**：vless/trojan/vmess + ws/grpc + TLS +
  CF 端口（443/2053/2083/2087/2096/8443），且 server 为 Cloudflare IP 段或域名、
  sni/servername 完整；trycloudflare 临时隧道、nip.io/azurewebsites 等已知非 CF
  域名剔除。亚洲标记节点优先，不足时放宽地区（名称保留原地区标记，非亚洲为 `CF-xx`）。
- `ASIA-AUTO` / `JP-RELAY` url-test interval 600s、`lazy: true`，减少无谓测速。

## 结构

- `PROXY`（select）：`WARP` / `ASIA-AUTO` / `DIRECT`
- `WARP`（select，手动切换）：`WARP-DIRECT-195`（162.159.195.1:2408，真机实测 227ms）
  → `WARP-JP-RELAY`（WireGuard 经中转组到 162.159.192.3:2408），MTU 1280
- `ASIA-AUTO`（url-test，generate_204，600s，lazy，容差 50ms）：40 条 CF 前置节点
  - 亚洲标记 9 条（新加坡 4 / 香港 3 / 日本 2，韩国 0）+ 其他/未知地区 31 条；
    vmess 28 / vless 10 / trojan 2
  - CF 前置判定：server 为 CF IP 段 29 条、workers.dev/pages.dev 2 条、
    域名 server≠sni（优选 IP 式）3 条、域名 server=sni（可能 CF 代理）6 条
  - 其中 6 条来自 ermaozi 的 TCP 可达分类，34 条被多个源同时收录；与 v2 入选重合 7 条
- `JP-RELAY`（url-test，600s，lazy）：CF 池里日本节点只有 2 条，不足以单独成组，
  故取 ASIA-AUTO 评分前 10 条作中转候选（组名沿用 JP-RELAY，实际含 SG/HK/US/FI 节点）
- 规则：Loyalsoldier/clash-rules 的 `private` / `lancidr` / `direct` / `cncidr`
  规则集（jsDelivr）直连，其余 `MATCH,PROXY`

## 来源（拉取于 2026-12-29 00:57 CST）

v2 的 14 个源全部重拉（ermaozi/get_subscribe reachable 347 + 完整版 392、
peasoft/NoMoreWalls 340、ts-sf/fly 201、mfuu/FreeProxies 161、free-nodes/v2rayfree 61、
snakem982/proxypool 29、ripaojiedian/freenode 20、freefq/free 15、free18/v2ray 4、
zhuhaiuk/free-nodes 3、mahdibland/V2RayAggregator 1704、barry-far/V2ray-config 482、
Pawdroid/Free-servers 6），新增 MatinGhanbari/v2ray-configs 3999 条；
yebekhe/TelegramV2rayCollector 与 Epodonios/v2ray-configs 试拉 404，未用。

去重后 3873 条，CF 前置过滤后 349 条（亚洲标记仅 9 条：SG 4 / HK 3 / JP 2），
按 reachable、多源重合、CF 判定强度、443 端口、亚洲标记加分，
并限制同 sni 根域名与同源入选数，择优入选 40 条。
WARP 为 wgcf 方式自注册的免费账号（入口 IP 未用默认域名）。

## 未实测声明

构建机器在美国且出站 TCP/UDP 被关，无法在本机做节点真实延迟测试或 WARP 入口扫描
（v1 时 mihomo 测 generate_204 样本全部 503、UDP 探针 PermissionError）。
所以 40 条 CF 前置节点均为**未实测**，只有 `162.159.195.1:2408` 有真机实测 227ms；
节点靠客户端 url-test 现测。CF 前置只是提高存活概率的筛选思路，不保证能通。
日本中转要求中转节点支持 UDP，公开节点不保证；WARP 组为手动 select，
直连不通时手动切到 `WARP-JP-RELAY` 试。
