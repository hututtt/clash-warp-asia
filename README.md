# clash.yaml — Actions 实测存活节点 + WARP（v7）

Mihomo / Clash 配置：GitHub Actions 实测存活的公开节点自动测速 + 自注册免费 WARP 兜底，国内流量直连。

## v7 变更（2026-12-29，按 linux.do 帖子原版口令重做）

帖子原版（linux.do/t/topic/3444425）与最初执行的那段不同：不测速、不扫段、
不用亚洲公开节点。v7 按原版：三个指定入口 162.159.192.214 / .184 / .227
（端口 2408，MTU 1280，remote-dns-resolve true，dns 1.1.1.1/8.8.8.8）
放 `WARP优选` fallback 组（不用 url-test），国内直连其余走 WARP。
亚洲节点池和中转全部撤掉。唯一偏离：`GEOIP,CN,DIRECT` 换成 Loyalsoldier
规则集直连，因为 GEOIP 需要从 GitHub 下载 MMDB，国内不可靠。

## v6 变更（2026-12-29 真机反馈）

- WARP 入口端口 2408 → 4500（IP 仍 162.159.195.1）。v5 真机 WARP 通但
  642ms，亚洲节点仍超时；换端口试 UDP QoS/路由是否改善，不行回 v5。

## v5 变更（2026-12-29 真机反馈）

- 撤掉 `WARP-JP-RELAY` 中转条目和 `JP-RELAY` 组，`WARP` 组只留
  `WARP-DIRECT-195` 直连一条。原因：v4 真机导入后 WARP/ASIA 全超时、
  网页打不开，疑似组测速把同账号直连+中转并发握手、会话被踢；
  切回 v3 后直连恢复（582ms）。中转等亚洲节点在国内实测有活的再加回。
- `ASIA-AUTO` 仍为 v4 的 29 条 Actions 实测活节点，待真机逐个测。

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
- `WARP`（select）：只含 `WARP-DIRECT-195`（162.159.195.1:2408，真机实测
  213–582ms，trace 落点 colo=LAX、loc=CN），MTU 1280。
  同账号多入口不并存（v2 五入口 fallback 全灭、v4 组测速疑似踢会话的教训）。
- `ASIA-AUTO`（url-test，generate_204，600s，lazy，容差 50ms）：29 条 Actions 实测活节点
- 规则：Loyalsoldier/clash-rules 的 `private` / `lancidr` / `direct` / `cncidr`
  规则集（jsDelivr）直连，其余 `MATCH,PROXY`

## 历史实测

- v1：`ASIA-AUTO` 40 条亚洲节点真机基本全灭；WARP fallback 选中
  `WARP-DIRECT-195` 227ms 能通，192.3 / 193.1 超时。
- v2：72 条亚洲节点 + 五条同账号 WireGuard 入口 fallback，**一个都连不上，包括 WARP**。
  疑似同账号多入口被健康检查并发拨号、会话互相踢。
- v3：WARP 砍到 2 条改 select；亚洲池改 CF 前置 40 条（未实测）。
- v4：亚洲池改为 Actions 实测活的 29 条；真机导入后全超时、网页打不开，疑似组测速并发握手踢会话，切回 v3 直连恢复 582ms。
- v5：撤中转，WARP 只留直连。

## 说明

WARP 为 wgcf 方式自注册的免费账号（入口 IP 未用默认域名），私钥在 `clash.yaml` 里，
拿到文件/链接的人都能用这个账号。落点以
`https://cp.cloudflare.com/cdn-cgi/trace` 的 `colo=` 为准。
订阅更新用不钉版本链接 `https://gcore.jsdelivr.net/gh/hututtt/clash-warp-asia@main/clash.yaml`
（cdn.jsdelivr.net 在国内连不上，testingcf 的 @main 缓存滞后）。
