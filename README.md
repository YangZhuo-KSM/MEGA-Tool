# Mega2

[中文说明](README_zh.md) · [Run the current source](#run-locally) · [Windows download](https://github.com/YangZhuo-KSM/MEGA-Tool/releases/tag/v0.4.0-alpha48)

**Mega2 is a German–Chinese reader for the Marx-Engels-Gesamtausgabe (MEGA²), the historical-critical edition of Marx and Engels.** It links passages to their translations and to the printed pages of both editions. The corpus covers Marx’s three *Economic and Philosophic Manuscripts of 1844* and his notes on James Mill. You can read straight through or ask about a sentence and follow the answer’s footnotes back to the text.

## AI-native reading with the source text

> Why does the thing a worker produces come to exercise power over the worker?

In the answer below, footnote ① points to the passage where Marx describes the product of the worker’s labour as an alien object. It appears on p. 365 of MEGA² I/2 and p. 268 of volume 3 of the Chinese collected works. Follow the footnote and expand the source to see the German phrase in context, compare its Chinese translation and judge how far the passage supports the answer.

![Research Q&A with numbered quotations and a footnote that opens the parallel source passages](docs/screenshots/public-research-qa.png)

Searching the page index for the reader’s full question in Chinese gives no literal match. In Research Q&A (原典问答), the model proposes German and Chinese terms for the ideas in the question. Mega2 searches 1,236 aligned passage groups locally and sends the model excerpts from up to eight groups. Each claim must quote a retrieved excerpt verbatim. Edition and page references come from the local records.

You can also select a phrase in the reader and ask about it in place. A follow-up such as “Under what conditions does this hold?” leads back to a qualification in the same section, where Marx specifies the conditions assumed by political economy.

## Reading, locating and comparing passages

**Parallel reading.** Choose a topic to read the German and Chinese in facing columns. Each group of corresponding passages stays together when you turn the page. Use the arrow keys to keep reading, or search within the topic from the sidebar. Each side gives its own edition and printed page. Expand the source details to copy a citation or consult your local scan.

![Parallel reader with a topic sidebar and facing German and Chinese passages, each labelled with its edition and printed page](docs/screenshots/public-reader.png)

**Page index.** If all you have is part of a quotation, search the corpus in either language. Each result shows the words in context, identifies the printed page and links back to the reading position. If you already know the printed page, the advanced index can look up its corresponding PDF page.

![A search for 对象化 in the page index, with matching words highlighted and printed-page references beside the results](docs/screenshots/public-locator.png)

**Edition comparison.** Twelve samples pair passages from two Chinese editions. Two more compare the two presentations of MEGA² I/2. In the passage on the objectification of labour, for example, the Chinese wording is identical, but editorial note numbers 78 and 79 appear as 35 and 36 in the other edition. The comparison marks those differences where they occur.

<details>
<summary>View the edition comparison</summary>

![Two Chinese editions of the passage on objectification, with both changes in note numbering marked](docs/screenshots/public-version-comparison.png)

</details>

**Term distribution.** Choose a language, then compare word or phrase counts across the topics and editions you select. Open individual hits to inspect their context. Export them as CSV, or save the search settings, distribution and source passages together as JSON.

<details>
<summary>View the term distribution</summary>

![Occurrences of Arbeit across fourteen topics in the German base text](docs/screenshots/public-term-distribution.png)

</details>

## Research design and my role

In my undergraduate research on the young Marx’s dialectics and his relationship to Hegel, I often started with a phrase in Chinese, returned to the German to check a word, then looked up both printed pages for a citation. That sequence shaped the tool. I chose the sources, defined how passages should be paired and designed the workflow from reading to verification. I kept each group of corresponding passages together when the reader turns a page, and tied each citation to the printed page of its edition.

I also designed the interface. The indigo, russet and gold of a bound MEGA² set appear in the small two-volume mark at the top of the sidebar. Song-style Chinese lettering and a bookmark on a pale blue-grey ground make the sidebar read like a table of contents, leaving room for the two texts. On the Q&A page, I moved edition and page references to footnotes at the end of the answer. A circled number after each quotation lets the reader follow the explanation and open the source at the point where a claim needs checking.

I checked the first 24 German–Chinese alignments by hand. As the corpus grew, I introduced stratified sampling and targeted review of doubtful passages. Codex assisted with data preparation, Python and Streamlit implementation, debugging and automated testing.

## Corpus

The three 1844 manuscripts pair the German text in MEGA² I/2 with volume 3 of the Chinese collected works. The Mill notes pair MEGA² IV/2 with the notes printed as an appendix to the Chinese standalone edition of the *1844 Manuscripts*.

| alpha48 corpus | Coverage |
| --- | ---: |
| German–Chinese alignment groups | 1,236, including 260 for the Mill notes |
| Text units | 2,472 for parallel reading, plus 14 for comparison |
| Printed-page to PDF-page mappings | 347 |
| Research topics | 14 |

I plan to cover one MEGA² division volume by volume. My longer-term aim is to extend parallel reading and page indexing to all four divisions as source volumes and corresponding Chinese translations become available. [Corpus scope and validation](docs/V04_ALPHA48.md)

## Run locally

**For the interface shown here, including Research Q&A, run the current source branch.** The commands below use Windows PowerShell and Python 3.11 or newer. If you download the source ZIP, extract it and start with the virtual-environment command inside the project directory. [Browse the source](https://github.com/YangZhuo-KSM/MEGA-Tool/tree/codex/research-qa) · [Download the source ZIP](https://github.com/YangZhuo-KSM/MEGA-Tool/archive/refs/heads/codex/research-qa.zip)

```powershell
git clone --branch codex/research-qa https://github.com/YangZhuo-KSM/MEGA-Tool.git
cd MEGA-Tool
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open [127.0.0.1:8501](http://127.0.0.1:8501) in your browser. Press Ctrl+C in the terminal to stop the server. On macOS or Linux, create the environment with `python3 -m venv .venv` and use `.venv/bin/python` in the last two commands.

**Windows portable edition.** The alpha48 download contains the same corpus and predates the redesigned interface and Research Q&A. Extract the ZIP, keep the folder intact and double-click `MEGA_Tool_Windows.exe`. Leave the launcher window open while reading. No Python installation is required. [Download Windows alpha48](https://github.com/YangZhuo-KSM/MEGA-Tool/releases/download/v0.4.0-alpha48/MEGA_Tool-Windows-alpha48.zip)

**Connecting a model.** Open Research Q&A (原典问答), choose Connect model (连接模型), enter your API key and select a model that supports JSON output. Providers include DeepSeek, OpenAI, Google Gemini and custom OpenAI-compatible services. The selected provider receives your question and relevant excerpts. A selection or a short summary of the previous exchange may also be included. Reading, search, comparison and term counts work offline.

**Using your own scans.** Place the corresponding PDFs in `Asset_by_user/` under the filenames in the example, or copy the example to `local_sources.json` and enter your paths. Mappings refer to a specific scan. Another scan of the same edition may need a new page map. [Source configuration example](local_sources.example.json)

In the source branch above, setting `MEGA_TOOL_DEVELOPER=1` also enables coverage tracking and data review. The corpus is stored as UTF-8 JSON with stable text identifiers. [Data model](docs/DATA_MODEL.md) · [Reader and page guide](docs/READER_RELEASE.md) · [Validation](docs/VALIDATION.md)

## License

The original software is released under the MIT License. Third-party texts, translations, scholarly editions and scans retain their respective rights. [MIT License](LICENSE)
