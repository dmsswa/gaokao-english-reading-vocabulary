# 构建与复现

## 离线入口

直接打开 `site/index.html`。数据库另行解压 `database/sqlite/public.sqlite.zip`。两者都不依赖私人目录。[原始方法](../analysis/v0.5/docs/数据与方法.md)与[历史分析](../analysis/ProjectA/方法与复现.md)描述原研究，文件名以当时本地结构为准。

## 公开版

在仓库根目录执行。构建主站及示例只需 Python 3.12 标准库。`tests/check_data.py` 会重建网页并要求结果和随包版本一致。

```sh
python scripts/build_site.py
python app/src/build.py
python tests/check_data.py
```

`build_site.py` 沿用 `analysis/v0.5/source` 的模板、页面替换规则与脚本，从公开 CSV 及 `data/bnc/v05/ratios.json` 读取数据。后者按词元、词性保存 BNC 比较数组，含比较词性、频次、两边每百万词频率、倍数与逐年剔除的最低倍数。网页内的计数索引按公开映射和文章重建，仅指向文章编号和拼写。没有原文坐标。不要将本地原始数据放入站点目录。

### 测试环境

```sh
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# Linux 或 macOS 使用 source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m playwright install chromium
python tests/public_view.py
node tests/source_trace_node.cjs
python tests/source_trace.py
python -m unittest discover -s app/tests -v
python app/tests/browser.py
```

Windows 已安装 Edge 时可设置 `$env:EVE_BROWSER='msedge'`，跳过 Chromium 下载。另装 `python -m playwright install webkit` 并设置 `$env:CHECK_WEBKIT='1'` 可复查移动 WebKit。依赖安装需要网络或本地 wheel 缓存。已安装后的本机浏览器测试禁用外部网络。

### 替换为自有语料

参照 [标注格式](../app/docs/DATA.md)把两组获准使用的文本和词表保存在仓库外。运行 `python app/src/build.py --input private/my-study`，此处路径换成自己的目录。`app/build/local.html` 含用户输入全文，严禁误作为本站文件公开。Excel 导入使用 openpyxl 3.1.5。该入口保留完整上下文，计算口径与历史实验的区别见[演示流程](../app/docs/METHODS.md)。

## 有权使用原始资产时

私人投影请在独立工作区运行。以下 `PRIVATE` 指历史成果的父目录，含 `src`、`ProjectA`、`output_v0_1_1`、`v0.5`。`EXPORT` 必须另建，不指向私人资产或已提交目录。

```sh
python scripts/project_tables.py PRIVATE EXPORT
python scripts/project_counts.py PRIVATE/v0.5 EXPORT
python scripts/public_db.py PRIVATE/src/gaokao_reading_v0_3_3.sqlite EXPORT
```

首步核对[已知输入摘要](../scripts/input_hashes.json)，生成 141 个分析投影。第二步只提取分组次数与 BNC 比较数组。第三步以只读、不可变模式读取原库，校验 SHA-256 和完整性，再按字段生成新库和结构清单。随包清单另外包括两期 WordLens、稳定性历史导出和分组次数。只用公开包即可还原公开 SQLite 文件，不能从汇总表反推受限的原数据库。

原数据库 SHA-256 为 `72fa8f23ed16d12fa1fd7369a41502acc2853e3009207c34af91c7847dfcf9cb`。旧版起始库和全文不在包内。数据库升级程序依次为 `gaokao_upgrade_v0_3.py`、`gaokao_upgrade_v0_3_1.py`、`gaokao_process_bnc_v0_3_2.py`、`gaokao_analyze_reference_stability_v0_3_3.py`。见 [migrations](../database/migrations)。每步先读 --help，在新路径写结果。BNC 导入需要 UCREL 的 List 1.1 解压文本和 List 4.1。历史 WordLens 和原始 v0.5 构建需本地数据库、含数据的 base.html 和相应中间表。`base.template.html` 是去掉载荷的源码，不能直接冒充原始快照。

## 历史完整分析环境

| 阶段 | 已记录环境及入口 |
|---|---|
| 原库与词形分析 | Python 3.12，spaCy 3.8.11，en_core_web_sm 3.8.0，Kitconc 4.1.1。[历史锁定清单](../analysis/output_v0_1_1/requirements.txt) |
| 项目 A 词元分析 | 独立 Python 3.12.10，spaCy 3.8.21，en_core_web_sm 3.8.0，Kitconc 4.1.1，NumPy 1.26.4，pandas 2.3.3，SciPy 1.17.1。[独立清单](../analysis/ProjectA/requirements.txt) |
| v0.5 历史页面 | Python 3.12.10、openpyxl 3.1.5。历史 .cjs 使用 Node.js、Playwright 和 Edge。公开版浏览器测试使用 Playwright Python 1.56.0。 |

两份历史清单不能混装。按[第三方声明](../THIRD_PARTY_NOTICES.md)取得指定版本 wheel，按清单末尾的相对路径放入本地 work 或 wheels。历史流程依次为授权语料导出、MASC 下载与书面体裁切片、词形比较、版本审计与词元比较、分级匹配。见 [词形脚本](../analysis/output_v0_1_1/reproduce.ps1) 和 [项目 A 脚本](../analysis/ProjectA/reproduce.ps1)。历史脚本要求原始输入文件、离线依赖和本地文件布局，部分会自动下载资源。不要在公开仓库中执行含原文的旧流程。本次只复核已生成结果，没有重新运行完整语料实验。

## 网页部署

[在线网页](https://dmsswa.github.io/gaokao-english-reading-vocabulary/)使用 `gh-pages` 根目录。`main/site/index.html` 是唯一发布输入。提交网页更新后，[工作流](../.github/workflows/pages.yml)只同步这一文件和静态站点标志，并请求 GitHub Pages 构建。工作流不会上传研究包或 app 本地构建。

旧目录中的同内容文件已归并到[路径对照表](SHARED_FILES.tsv)所列位置。`data/inventory.csv` 保留原实验的逻辑表名与校验值，检查程序会自动解析旧路径。重放私人历史工作区时，按对照表准备文件或由脚本在临时目录中恢复依赖，勿把私人输入提交到仓库。
