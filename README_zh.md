# Mega2

[English](README.md) · [运行当前源码](#本地运行) · [Windows 便携版](https://github.com/YangZhuo-KSM/MEGA-Tool/releases/tag/v0.4.0-alpha49)

**Mega2 是一个面向《马克思恩格斯全集》历史考证版（MEGA²）的德中对读工具。** 它把手稿段落、中文译文和各自版本的印刷页连在一起。目前可以连续阅读《1844年经济学哲学手稿》的三个手稿和马克思的詹姆斯·穆勒笔记，也可以就一句话提问，沿着回答的脚注回到原文。

## 从研究问题回到原文 · AI 原典问答

> 为什么工人创造出来的东西反过来支配他？

脚注①引了马克思的一句话：“工人对自己的劳动的产品的关系就是对一个异己的对象的关系。”它出现在《马克思恩格斯全集》第 3 卷第 268 页，对应 MEGA² I/2 第 365 页。点击圈号跳到出处，再选「展开原文对读」，就能在上下文中核对“异己的对象”如何表述，判断这段文字是否支持回答中的解释。

![原典问答用圈号连接解读、引句和出处，可展开核对德中段落](docs/screenshots/public-research-qa.png)

将上面的问题整句输入页码索引，找不到字面相同的句子。在「原典问答」里，模型会把问题转成德中检索词。程序从 1,236 组德中对应中查找相关段落，将至多八组的节选交给所选模型。每条解读都须附有能在候选原文中逐字找到的引句，版本和页码取自本地记录。

阅读时也可以划选原文，就那一句提问。沿着上例追问“这个说法在什么条件下成立？”，可以进一步核对马克思在同一节所写的限定：“在国民经济学假定的状况中”。

## 对读、定位与比较

**德中对读。** 选择一个专题，左右两栏按段落对应排出德文和中文。翻页时，一组对应的原文和译文始终留在一起。可以用方向键连续读，也可以在侧栏搜索当前专题。段落旁列出版本和印刷页，展开「引用与原页」即可复制引文或核对已配置的本地扫描件。

![德中对读工作区，左侧是专题目录，右侧是带版本与页码的双栏正文](docs/screenshots/public-reader.png)

**页码索引。** 手边只有半句引文时，可以用德文或中文检索整套语料。每个结果保留命中的上下文和原书页码，可以直接跳回对读位置。如果已知印刷页，也可以在「高级页码核验」查询对应的 PDF 页序。

![在页码索引中检索“对象化”，命中的段落列有各自的版本和印刷页](docs/screenshots/public-locator.png)

**版本比较。** 收录的 14 处比较样本中，12 处对照两个中文版本，另有 2 处对照 MEGA² I/2 的两种文本编排。例如，“劳动的对象化”这段在两个中文版本中措辞相同，编者注号却从 78、79 变成了 35、36。对照页用删除线和下划线将这些差异标在原处。

<details>
<summary>查看版本比较界面</summary>

![两种中文版本的“劳动的对象化”段落并排显示，标出两处注号差异](docs/screenshots/public-version-comparison.png)

</details>

**术语分布。** 选定语言、版本和专题后，可以比较几个词的出现次数，再回到每一处命中查看语境。逐条命中可导出为 CSV，查询条件、分布和原文可一并导出为 JSON。

<details>
<summary>查看术语分布界面</summary>

![Arbeit 在 14 个专题主读德文文本中的出现次数](docs/screenshots/public-term-distribution.png)

</details>

## 研究设计与我的贡献

我在研究青年马克思的辩证法思想及其与黑格尔的关系时，常从一段中译文出发，回到德文辨认用词，再去两种版本里找论文引用所需的页码。我据此确定了项目的文献范围、底本配对和德中对应规则，并把这套读法做成了工具的工作流程。阅读可以按屏幕分页，引文则始终回到所用版本的印刷页。

我也负责界面设计。我以 MEGA² 精装本的书脊为参照，把深靛、赭红和金色收在侧栏顶端的双册标记上。浅蓝灰底、宋体和小书签把侧栏排成目录，阅读空间留给右侧的德中正文。设计问答页时，我把各条引句的版本和页码集中到回答末尾，句后只留圈号。读者可以连续读完一段解释，也可以随时点开脚注，核对它依据的原话。

我人工核对了首批 24 组德中对应，扩充语料时又引入分层抽样，对疑点另行核查。Codex 协助完成数据整理、Python 和 Streamlit 实现、调试与自动化测试。

## 收录范围

三个 1844 年手稿的德文取自 MEGA² I/2，与《马克思恩格斯全集》第 3 卷对读。穆勒笔记取自 MEGA² IV/2，对读的是《1844年经济学哲学手稿》中文单行本所附的穆勒笔记。

| alpha48 语料 | 数量 |
| --- | ---: |
| 德中对应组 | 1,236（其中穆勒笔记 260 组） |
| 文本单元 | 2,472 个主读单元，另有 14 个比较单元 |
| 印刷页与 PDF 页序映射 | 347 条 |
| 研究专题 | 14 个 |

下一步计划先按卷扩充 MEGA² 的一个分部。长期目标是让四个分部都能这样对读和定位，进度取决于原卷和相应中文译本的可用情况。[语料范围与验收记录](docs/V04_ALPHA48.md)

## 本地运行

以下为 Windows PowerShell 命令，需 Python 3.11 或更新版本。也可以下载源码 ZIP，解压后在项目目录从创建虚拟环境的一步开始。[浏览源码](https://github.com/YangZhuo-KSM/MEGA-Tool/tree/codex/research-qa) · [下载源码 ZIP](https://github.com/YangZhuo-KSM/MEGA-Tool/archive/refs/heads/codex/research-qa.zip)

```powershell
git clone --branch codex/research-qa https://github.com/YangZhuo-KSM/MEGA-Tool.git
cd MEGA-Tool
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

在浏览器打开 [127.0.0.1:8501](http://127.0.0.1:8501)，在终端按 Ctrl+C 可停止服务。macOS 和 Linux 使用 `python3 -m venv .venv` 创建环境，后两行中的 Python 路径改为 `.venv/bin/python`。

**Windows 便携版。** Alpha49 已包含目录式阅读界面和原典问答。解压后双击 `Mega2.exe` 即可阅读，无需安装 Python。请保留完整解压目录和启动器窗口。[下载 Windows alpha49](https://github.com/YangZhuo-KSM/MEGA-Tool/releases/download/v0.4.0-alpha49/MEGA_Tool-Windows-alpha49.zip) · [回退到 alpha48](https://github.com/YangZhuo-KSM/MEGA-Tool/releases/tag/v0.4.0-alpha48)

**连接问答模型。** 打开「原典问答」，选择「连接模型」，填写自己的 API Key，选择支持 JSON 输出的模型。支持 DeepSeek、OpenAI、Google Gemini 和自定义 OpenAI 兼容服务。提问时，所选服务商会收到问题与相关原文节选，也可能收到选文和上轮问答摘要。对读、检索、比较和统计可离线使用。

**核对本地扫描件。** 使用自己持有的相应 PDF，按配置示例放入 `Asset_by_user/`，或将示例复制为 `local_sources.json` 并填写路径。页码映射对应具体扫描文件，同一版书的另一份扫描件可能需要重新建立映射。[来源配置示例](local_sources.example.json)

在上述源码分支中，设置 `MEGA_TOOL_DEVELOPER=1` 可额外打开「覆盖清单」和「审核与资料」。语料以带稳定文本标识的 UTF-8 JSON 保存。[数据模型](docs/DATA_MODEL.md) · [阅读与页码说明](docs/READER_RELEASE.md) · [验证记录](docs/VALIDATION.md)

## 许可

原创软件代码采用 MIT 许可。第三方文献、译文、学术版本和扫描页的权利归各自权利人所有。[MIT License](LICENSE)
