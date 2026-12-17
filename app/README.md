> 仅说明 app 子目录中的既有示例。真实结果见[项目首页](../README.md)。以下命令在 app 中执行。

# Exam Vocabulary Explorer · 阅读词汇筛选工具

**v0.5.0 · 中文界面 · 单文件离线运行**

一个词在试卷中频繁出现，究竟是同一篇文章反复提到它，还是很多文章都在用它？这个工具把出现次数、篇章分布、参考文本中的表现和原句放在一起，方便学生选词，也方便教师和研究者复查筛选依据。

项目从高考英语阅读词汇筛选工具 v0.5 整理而来。本子目录附带原创校园观察短文，词族等级、分级词表、主题和外部词频均为模拟数据。**可以复现演示和分析流程。原试题、第三方词表、原实验统计与研究结论均未写入演示页。**

## 三步体验

1. 下载[研究包](../README.md)，解压并进入 app 文件夹，双击 [demo.html](demo.html)。无需服务器、网络或 Python。GitHub 文件页只展示源码。
2. 保持“词元”模式，选择词族 `2K`、词表 `B1` 和主题“校园水域”。`pond` 和 `channel` 都会出现。添加“出现次数”条件，把最小值填为 `3`。
3. 点开 `pond`。它在 6 篇中出现 7 次。选择 2024 年和 *Quiet wheels*，看看原文中的 `ponds`。关闭详情并导出 CSV，表中会保留本次筛选条件与例句。

试着切到“原始词形”，分别查找 `pond` 和 `ponds`。还可以按词性、年份覆盖和单篇占比筛选，或只查看比参考文本覆盖更广的词。词表等级不能判断个人掌握程度。样本差异也不代表必考或必须背诵。

## 在本机构建

以下命令均在项目根目录执行，验证环境为 Python 3.12。演示和 CSV 输入只使用标准库。

```sh
python src/build.py
```

生成 `build/demo.html`。仓库根目录的 `demo.html` 是随版本发布的同一份演示。

用自己的材料时，将 [examples](examples) 的格式复制到本机 `private/my-study/`，换成有权使用的两组已标注文章。删除不使用的模拟词表，按需放入自己的 CSV 或 Excel。执行

```sh
python src/build.py --input private/my-study
```

打开 `build/local.html`。再次构建会覆盖该文件。网页含完整目标文本，CSV 含原句。请将自有输入和产物留在本地，避免替换仓库中的示例。导出前请确认分享权限。

## Excel 与自动测试

建议在虚拟环境中执行。只读 Excel 时仅需 `openpyxl==3.1.5`。完整测试还需要 Playwright 及浏览器。

```sh
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux 使用 source .venv/bin/activate
python -m pip install -r ../requirements.txt
python -m playwright install chromium
python -m unittest discover -s tests -v
python tests/browser.py
```

已有 Edge 的 Windows 用户可跳过下载 Chromium 的命令，在同一 PowerShell 窗口运行 `$env:EVE_BROWSER="msedge"`。安装依赖或浏览器可能需要联网。浏览器测试本身禁止网络访问。

## 复用入口

| 文件 | 作用 |
| --- | --- |
| [数据格式](docs/DATA.md) | 句子标注、词表列名、位置索引和导出范围 |
| [方法与限制](docs/METHODS.md) | 两种统计单位、覆盖分母、比较公式、适用范围 |
| [build.py](src/build.py) · [resources.py](src/resources.py) | 对齐、汇总、匹配词表和生成单文件 |
| [page.html](src/page.html) · [app.js](src/app.js) | 复用 v0.5 的页面、筛选、语境和导出逻辑 |
| [测试说明](docs/TESTING.md) | 如何验证构建、演示和替换语料 |
| [第三方资源](../THIRD_PARTY_NOTICES.md) | 下载入口、署名、使用条件和排除范围 |

本目录中的原创代码采用 [MIT](../LICENSE)。外部资源遵循各自授权。

## English quick start

Explore how often a word occurs, how widely it is distributed across readings, and how it is used in context. Unzip the release and open `demo.html` offline. The Chinese interface supports filtering by spelling, lemma, part of speech, family band, level and topic. Select **2K → B1 → 校园水域**, then click **pond** to inspect highlighted examples.

Run `python src/build.py` with Python 3.12 to reproduce the demo using only the standard library. To reuse the tool, follow [the input schema](docs/DATA.md), replace both annotated corpora and optional tables in a separate directory, then run `python src/build.py --input private/my-study`. Open `build/local.html` locally. Keep that file and exported sentences private unless you have permission to redistribute them.

The sample texts are original. The example classifications and external rates are fictional. The demo page contains no exam passages or actual study results. See [third-party notices](../THIRD_PARTY_NOTICES.md).
