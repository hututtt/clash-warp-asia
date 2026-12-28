# clash.yaml — 亚洲线路 + WARP

Mihomo / Clash 配置：亚洲公开节点自动测速 + 自注册免费 WARP 兜底，国内流量直连。

## 结构

- `PROXY`（select）：`ASIA-AUTO` / `WARP` / `DIRECT`
- `ASIA-AUTO`（url-test，`https://cp.cloudflare.com/generate_204`，300s，容差 50ms）：40 条亚洲节点，不按地区分组
  - 日本 12 / 新加坡 11 / 香港 9 / 韩国 8；trojan 14 / vmess 14 / ss 12
- `JP-RELAY`（url-test）：仅 12 条日本节点，供 WARP 中转
- `WARP`（fallback，按顺序）：`WARP-JP-RELAY`（WireGuard 经日本组 `dialer-proxy` 中转）→ 3 个直连入口
  `162.159.192.3:2408`、`162.159.193.1:2408`、`162.159.195.1:2408`，MTU 1280
- 规则：Loyalsoldier/clash-rules 的 `private` / `lancidr` / `direct` / `cncidr` 规则集（jsDelivr）直连，其余 `MATCH,PROXY`

## 来源（拉取于 2026-12-29 00:36 CST）

- mahdibland/V2RayAggregator `sub/sub_merge.txt`：1704 条
- barry-far/V2ray-config `Sub1.txt`：482 条
- Pawdroid/Free-servers `sub`：6 条
- a2470982985/getNode `clash.yaml`：拉取为空，未采用

按名称/旗帜筛 JP/KR/HK/SG，去重后 165 条，再按地区均衡、协议多样、字段完整择优 40 条。
WARP 为 wgcf 方式自注册的免费账号（入口 IP 未用默认域名）。

## 未实测声明

构建机器在美国且出站 TCP/UDP 被关：节点真实延迟测试（mihomo API 测 generate_204，
36 条跨地区/协议样本全部 503）、WARP 入口 UDP 扫描（PermissionError）均无法在本机完成。
所以 40 条是**未实测择优**，不是实测最快；靠客户端 `ASIA-AUTO` / `JP-RELAY` 现测选最快，
WARP 3 个入口为未实测候选（192.3 为注册接口返回的入口地址）。
日本中转要求日本节点支持 UDP，公开节点不保证；中转不通时 fallback 会退到直连入口。

## 警告

`clash.yaml` 内含 WARP 私钥（private-key）。仓库/链接公开 = 任何人可抄走使用该 WARP 账号，
被滥用可能被封；封了需重新注册并换配置。公开节点随时失效，失效就重新拉源生成。
