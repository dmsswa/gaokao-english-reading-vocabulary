# 贡献与维护

本仓库是项目的正式维护位置。建议在个人分支做小范围修改，提交 Pull Request 到 `main`，说明修改原因、影响范围和已执行的测试。问题反馈请提供浏览器版本、复现步骤与预期结果，不要上传未授权题文、原文截图或个人凭据。

## 文件在哪里

| 目标 | 入口 |
|---|---|
| 正式统计页 | `scripts/build_site.py` 载入 `analysis/v0.5/source` 中的页面模板、样式替换和 `extend.js`。只在这套源文件上修改，构建后提交 `site/index.html`。 |
| 数据与许可 | `data/` 分来源存放 CSV，`database/sqlite/public.sqlite.zip` 是公开数据库。见[分项许可](../DATA_LICENSES.md)和[字段说明](../database/README.md)。 |
| 历史复现 | `analysis/` 和 `database/migrations/` 保留研究程序。相同内容只保留一份，[旧路径对照](SHARED_FILES.tsv)列出归并位置。 |
| 原创语境示例 | `app/` 是独立教学示例，保留原文高亮、全文和替换语料逻辑。演示数据不能用于正式统计。 |
| 验收 | `tests/check_data.py`、`tests/public_view.py` 检查公开结果。`app/tests/` 检查示例与输入适配。 |

## 提交前

从仓库根目录执行。依赖安装与浏览器选择见[复现指南](REPRODUCE.md)。

```sh
python scripts/build_site.py
python tests/check_data.py
python tests/public_view.py
node tests/source_trace_node.cjs
python tests/source_trace.py
python -m unittest discover -s app/tests -v
python app/tests/browser.py
```

`tests/check_data.py` 会重新构建并核对网页。浏览器测试默认使用 Chromium，可设置 `EVE_BROWSER=msedge`。设置 `CHECK_WEBKIT=1` 可加测 WebKit，`PUBLIC_URL` 可指向线上站点。触屏测试使用 390×844 模拟视口。

仓库采用文件允许清单。新增公开文件需更新 `.gitignore`，确认暂存内容后执行 `python scripts/manifest.py`，再将 `MANIFEST.tsv` 加入提交。不要强制加入私有输入、临时数据或用户生成的全文网页。

## 自动发布与下载

[Pages 工作流](../.github/workflows/pages.yml)在正式网页合入后，把网页和 `.nojekyll` 同步到 `gh-pages`，保留历史并请求 Pages 构建。可在 Actions 手动重试。不要直接编辑发布分支。

单文件网页和数据下载对应最新稳定版本。发布新版本时保留附件名称 `gaokao-vocabulary.html`、`research.zip`、`public.sqlite.zip`，分别取自该标签的 `site/index.html`、完整 Git 归档和 `database/sqlite/public.sqlite.zip`。独立 SQLite 下载包在不改变数据库的情况下加入两份当前数据许可说明（`DATA_LICENSES.md`、`THIRD_PARTY_NOTICES.md`）。公开前核实许可证，下载后校验摘要并测试。不要将日常站点更新发布为未经验证的研究版本。
