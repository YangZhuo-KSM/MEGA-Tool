# Mega2

[中文说明](README_zh.md) · [AI reader source](https://github.com/YangZhuo-KSM/MEGA-Tool/tree/codex/research-qa) · [Run locally](#run-locally) · [Research design](#research-design-and-my-role)

**A German–Chinese research reader for MEGA², the historical-critical edition of the works of Karl Marx and Friedrich Engels.** Read the three manuscripts that make up Marx’s *Economic and Philosophic Manuscripts of 1844* alongside his notes on James Mill. Compare editions, ask a question, and follow the answer back to the text.

> **Why does the thing a worker produces come to exercise power over the worker?**

Ask in your own words. Mega2 searches **1,236 aligned German–Chinese passage groups** and asks the model to explain the passages it finds. Click a numbered footnote in the answer to see the edition and printed page. Expand it to read Marx’s German alongside the Chinese translation and judge the interpretation for yourself.

![Research Q&A showing an answer grounded in Marx’s text, with numbered references to the printed sources](docs/screenshots/ai-research-qa.png)

In this exchange, the reader finds the passage where Marx describes how the worker produces more objects yet possesses fewer. The paired passage is on p. 365 of MEGA² I/2 and p. 268 of volume 3 of the Chinese collected works.

### How the AI-native reader works

1. **Start with a question or a phrase.** Open Research Q&A (原典问答), or select words in the bilingual reader and ask about them in place. Follow up in the same field, for example by asking under what conditions Marx’s claim holds.
2. **Find the language of the text.** The model proposes German and Chinese search terms. Mega2 ranks matches in the local corpus and sends excerpts from up to eight alignment groups to the selected model.
3. **Read the evidence.** Each point in an answer must include a verbatim quotation that the app can match to a retrieved passage. Footnotes use the local edition and page records. If the passages offer insufficient evidence, the reader reports that.

## Why I built this

Mega2 grew out of my undergraduate research on the development of the young Marx’s dialectical thought and the Hegel–Marx relationship.

While working on the *Paris Manuscripts*, I found myself repeatedly moving between MEGA², Chinese editions, different textual arrangements, printed page numbers, PDF pages, and secondary literature. This became more important as I began reading the three 1844 manuscripts together with Marx’s notes on James Mill.

Ordinary PDF search can find a word or phrase, but it does not preserve the research relation between a passage, its translation, its place in another edition, its printed page, the source scan, and the citation I eventually need in a paper.

Mega2 is my attempt to turn that research process into a reusable workflow.

## Core research workflows

### Parallel reading

Read aligned German and Chinese passages continuously in a bilingual reading view. Correspondence groups remain intact even when one passage maps to several passages on the other side.

![Parallel German–Chinese reading in the Mega2 interface preview](docs/screenshots/mega2-reader-preview.png)

*Mega2 interface preview.*

### Search and source locating

Search with a German or Chinese word, phrase, or passage; inspect contextual candidates; locate the relevant printed page; and return directly to the corresponding reading position.

### Citation and source verification

Generate source-specific academic citations and, when the corresponding local PDF is available, open the source page for direct verification.

![Passage locating and page references in the Mega2 interface preview](docs/screenshots/mega2-locator-preview.png)

The public edition includes cross-version comparison and term-distribution analysis. In a repository checkout, set `MEGA_TOOL_DEVELOPER=1` or create a local `mega.local.json` containing `{"developer": true}` to enable coverage tracking and the review interface.

## Research design and my role

I designed the project around problems that emerged from my own research.

I defined the research questions, documentary scope, edition selection and source pairing, German–Chinese text and alignment rules, page conventions, citation standards, transcription principles, feature requirements, and scholarly review criteria. I also designed the reading workflow: continuous bilingual reading → phrase search → printed-page locating → source-page verification → citation.

A few design decisions are central to the project:

- **Edition-specific sources.** The first corpus pairs the 1844 manuscripts from MEGA² I/2 and the Mill notes from MEGA² IV/2 with selected Chinese editions.
- **Traceable alignment.** German–Chinese relations are stored explicitly and can be 1:1, 1:N, or N:1. Reading-page layout must not break those correspondence groups.
- **Different kinds of pages have different jobs.** Software reading pages support continuous reading; printed page numbers support research and citation; PDF page indices support local source retrieval and verification.
- **Citation follows the edition.** Citation templates are tied to the source edition and kept separate from PDF navigation.
- **Source evidence comes before contextual guesswork.** If a scanned source is legible, the transcription follows the visible source. Uncertain readings are marked as such instead of being silently normalised.

I manually checked the initial German–Chinese correspondences and later introduced stratified sampling and targeted review when expanding the dataset. These checks are part of the research workflow: they are used to find transcription, alignment, and source-location problems and to feed corrections back into the tool.

## A research decision in practice

During manual checking of Marx’s notes on James Mill, I found a case where the visible source reading `trete` had been normalised to `freie` in an earlier data-processing step.

I identified the error, requested its correction, and used the incident to tighten the project’s transcription rule: visible source evidence takes priority, while contextual conjecture must remain explicit. The interface now marks semantically questionable readings retained from the source and shows the reason for retaining them. The correction and its evidence are documented in the [transcription review](docs/TRANSCRIPTION_REVIEW.md).

This is the kind of problem the tool is meant to make easier to detect and trace.

## Current release

**v0.4.0-alpha48 — Complete Text Edition**

In this release, “Complete Text Edition” refers to the continuous body text of the three 1844 manuscripts and Marx’s notes on James Mill in the selected editions. It includes **1,236 German–Chinese alignment groups, 2,486 text units, and 347 page mappings** across **14 research topics**, with 260 alignment groups for the Mill notes.

The repository is intended both as a working research tool and as a record of how textual, bibliographical, and interface decisions are translated into a reproducible digital workflow.

## Roadmap

The next goal is to build systematic coverage of one MEGA² division, volume by volume. Each volume will use the same approach to linking German passages with Chinese translations, printed pages, and edition-specific citations.

From there, I plan to explore adding volumes from other divisions, with the long-term goal of comprehensive German–Chinese coverage across all four. The [MEGA² edition is still being published](https://www.bbaw.de/en/research/marx-engels-gesamtausgabe-the-complete-works-of-marx-and-engels), so the corpus will grow as source volumes are published and Chinese translations suitable for inclusion become available.

## Technical overview

Release data (2026-10-26): **v0.4.0-alpha48**. All 52 corpus batches are complete, with 2,472 bilingual reading units and 14 comparison units. The release includes the alpha48 corpus, source code, Windows portable application, and a review workflow with 470 sampling recommendations. See the [release scope and validation](docs/V04_ALPHA48.md).

The application is built with **Python** and **Streamlit**. Research data are stored in UTF-8 JSON with stable text IDs, source metadata, alignment relations, page mappings, and review state.

Core modules separate corpus loading, reading-page generation, search, page locating, citation generation, comparison, statistics, and review logic. Automated tests cover data integrity and the main reading/search/page workflows.

## Run locally

**For the AI reader**, run the source from the `codex/research-qa` branch with Python 3.11 or newer. The application has been tested on Windows with Python 3.14.

Clone the branch below or [download the AI reader source ZIP](https://github.com/YangZhuo-KSM/MEGA-Tool/archive/refs/heads/codex/research-qa.zip). If using the ZIP, enter the extracted folder and start at the virtual environment command.

```powershell
git clone --branch codex/research-qa https://github.com/YangZhuo-KSM/MEGA-Tool.git
cd MEGA-Tool

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Then open [http://127.0.0.1:8501](http://127.0.0.1:8501). After the first installation, launch with `start.ps1` or repeat the final command. Press **Ctrl+C** in the terminal to stop the server. Once dependencies are installed, reading works offline.

On macOS or Linux, create the environment with `python3 -m venv .venv` and use `.venv/bin/python` instead of the Windows interpreter path.

**For the earlier Windows portable reader**, extract the alpha48 ZIP and double-click `MEGA_Tool_Windows.exe`. Keep the extracted folder intact and the launcher window open while reading. This release predates Research Q&A. [Download Windows alpha48](https://github.com/YangZhuo-KSM/MEGA-Tool/releases/download/v0.4.0-alpha48/MEGA_Tool-Windows-alpha48.zip)

### Connect a model

Open **原典问答 → 连接模型** (Research Q&A → Connect a model). Choose DeepSeek, OpenAI, Google Gemini or a custom OpenAI-compatible endpoint and enter your API key. Select a model that supports JSON output from the provider’s list, then click **使用此模型**. The interface and explanations are in Chinese. Local DeepSeek users can also set `DEEPSEEK_API_KEY` and optionally `MEGA_QA_MODEL`.

Reading, literal search and citations work offline. For Q&A, the provider receives the question, selected text or candidate excerpts, and a short summary of the preceding turn when available to resolve follow-ups. Local PDFs and personal review records stay on the machine. API usage is billed to the configured account. On a local installation, **在本机记住** optionally saves the connection in the operating system’s credential store.

## Using local source PDFs

The repository can be used for reading, search, comparison, and statistics without local PDFs.

For source-page preview and page verification, place your own corresponding source files in `Asset_by_user/`, keeping the filenames listed in [local_sources.example.json](local_sources.example.json), or copy that file to `local_sources.json` and enter your own absolute or project-relative paths. Full source PDFs are supplied by the user.

Page mappings are tied to the indexed PDFs by file hash and page count. A different scan of the same edition may require new mappings.

## Documentation

- [Reader and page workflow](docs/READER_RELEASE.md)
- [Data model](docs/DATA_MODEL.md)
- [Code guide](docs/CODE_GUIDE.md)
- [Transcription review](docs/TRANSCRIPTION_REVIEW.md)
- [Validation](docs/VALIDATION.md)
- [Current release scope and validation](docs/V04_ALPHA48.md)

## Development note

I am responsible for the research questions, documentary scope, edition selection, text and alignment rules, page conventions, citation standards, transcription principles, feature requirements, and scholarly validation.

Codex was used as an implementation assistant for data organisation, Python/Streamlit development, debugging, and automated testing.

## License and source materials

Original software code in this repository is released under the [MIT License](LICENSE). Third-party texts, translations, scholarly editions, and source-page content retain their respective rights and are not relicensed by the software license.
