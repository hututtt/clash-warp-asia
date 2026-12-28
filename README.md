# clash.yaml — 亚洲线路 + WARP（v2）

Mihomo / Clash 配置：亚洲公开节点自动测速 + 自注册免费 WARP 兜底，国内流量直连。

## v2 变更（2026-12-29，基于 v1 真机实测）

v1 真机实测（2026-12-29 00:48）：`ASIA-AUTO` 40 条亚洲节点基本全部失败/超时，
`JP-RELAY` 日本节点全失败；WARP fallback 最终选中 `WARP-DIRECT-195`
（`162.159.195.1:2408`）227ms 能通，`192.3` / `193.1` 直连超时，日本中转失败。

v2 针对性调整：

- **WARP 组重排**：已验证能通的 `162.159.195.1:2408` 放 fallback 第一位；
  新增 `162.159.195.2` / `.3` / `.4:2408` 三个同段候选（未实测）紧随其后；
  `WARP-JP-RELAY` 保留但移到直连之后（日本节点活了才用得上）；
  超时过的 `192.3` / `193.1` 直连入口删除（192.3 仍是日本中转的目标入口）。
- **亚洲池换源重筛**：新增 ermaozi/get_subscribe（含其 TCP 可达分类版 reachable）、
  free-nodes/v2rayfree、peasoft/NoMoreWalls、mfuu/FreeProxies、freefq/free、ts-sf/fly、
  snakem982/proxypool、ripaojiedian/freenode、zhuhaiuk/free-nodes、free18/v2ray 等源；
  筛选改严：优先 TLS + 域名 + 443、trojan/vless、vmess ws/grpc+tls、ss 强加密，
  多源重合与 reachable 分类加分，仅来自 v1 旧源的降权，裸 IP 非 TLS 基本剔除；
  v1 已测死的 40 条全部排除（与 v2 重合 0 条）。
- **数量放宽到 72 条**提高命中率，url-test interval 放宽到 600s 减轻测速负担。
- `PROXY` 默认顺序改为 `WARP` 第一（实测只有它通），其后 `ASIA-AUTO` / `DIRECT`。

## 结构

- `PROXY`（select）：`WARP` / `ASIA-AUTO` / `DIRECT`
- `WARP`（fallback，`https://cp.cloudflare.com/generate_204`，300s，按顺序）：
  `WARP-DIRECT-195`（162.159.195.1:2408，真机实测 227ms）→
  `WARP-DIRECT-195-2/3/4`（162.159.195.2/.3/.4:2408，未实测候选）→
  `WARP-JP-RELAY`（WireGuard 经日本组 `dialer-proxy` 中转到 162.159.192.3:2408），MTU 1280
- `ASIA-AUTO`（url-test，generate_204，600s，容差 50ms）：72 条亚洲节点，不按地区分组
  - 日本 28 / 香港 18 / 新加坡 18 / 韩国 8；trojan 35 / vless 22 / vmess 11 / ss 3 / hysteria2 1
  - 其中 22 条来自 ermaozi 的 TCP 可达分类，27 条被多个源同时收录
- `JP-RELAY`（url-test，600s）：新池日本节点前 15 条，供 WARP 中转
- 规则：Loyalsoldier/clash-rules 的 `private` / `lancidr` / `direct` / `cncidr` 规则集（jsDelivr）直连，其余 `MATCH,PROXY`

## 来源（拉取于 2026-12-29 00:51 CST）

新增源：ermaozi/get_subscribe reachable 347 条 + 完整版 392 条、peasoft/NoMoreWalls 340 条、
ts-sf/fly 201 条、mfuu/FreeProxies 161 条、free-nodes/v2rayfree 61 条、
snakem982/proxypool 29 条、ripaojiedian/freenode 20 条、freefq/free 15 条、
free18/v2ray 4 条、zhuhaiuk/free-nodes 3 条。
v1 旧源保留参与：mahdibland/V2RayAggregator 1704 条、barry-far/V2ray-config 482 条、
Pawdroid/Free-servers 6 条。
拉取失败/未用：aiboboxx/v2rayfree 与 mfuu/v2ray 旧路径 404（后者已迁 mfuu/FreeProxies）、
a2470982985/getNode 返回空、xiaoji235/airport-free 全量包 26 万行未解析。

去重后亚洲候选 226 条，排除 v1 节点与弱加密、质量地板过滤后 105 条，择优入选 72 条。
WARP 为 wgcf 方式自注册的免费账号（入口 IP 未用默认域名）。

## 未实测声明

构建机器在美国且出站 TCP/UDP 被关，无法在本机做节点真实延迟测试或 WARP 入口扫描
（v1 时 mihomo 测 generate_204 样本全部 503、UDP 探针 PermissionError）。
所以 72 条亚洲节点和 195.2/.3/.4 三个 WARP 候选入口均为**未实测**，
只有 `162.159.195.1:2408` 有真机实测 227ms；其余靠客户端 url-test / fallback 现测。
日本中转要求日本节点支持 UDP，公开节点不保证；中转不通时 fallback 停在直连入口。

## 警告

`clash.yaml` 内含 WARP 私钥（private-key）。仓库/链接公开 = 任何人可抄走使用该 WARP 账号，
被滥用可能被封；封了需重新注册并换配置。公开节点随时失效，失效就重新拉源生成。
