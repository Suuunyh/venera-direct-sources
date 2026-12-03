# venera-direct-sources

Venera / VeneraNext 直连漫画源：国内网络无需代理即可访问的 56 个源。

- 索引：`index.json`（Venera 漫画源列表格式）
- 来源：55 个整理自 handahao666-boop/venera_comic_source（64 个源），去掉需代理的 3 个（Comick、MangaDex、Rawkuma）和访问情况不确定的 6 个（Komiic、xkcd、GlobalComix、NamiComi、Toomics、Comic Fury）；禁漫天堂 1 个来自 BB-CHICKEN/venera-jm
- 导入地址（jsDelivr）：https://cdn.jsdelivr.net/gh/Suuunyh/venera-direct-sources@main/index.json

在 VeneraNext 里：漫画源 → 漫画源列表 → 仓库地址填上面的链接 → 刷新勾选。

## 自动更新

每天 04:00（北京时间）自动从上游同步一次，有新版就自动提交到本仓库：

- 工作流：`.github/workflows/sync-upstream.yml`
- 同步脚本：`scripts/sync_upstream.py`，上游地址清单：`scripts/upstream.json`
- 只更新已有的 56 个源文件（按内容哈希比对，变了才换，版本号从文件里的 `version` 字段同步到 `index.json`）；上游新增的源不会自动加进来，也不会删除本地文件；上游拉取失败时跳过该文件，不影响其他源
- 也可以在 GitHub 仓库的 Actions 页手动点 Run workflow 立即同步一次
