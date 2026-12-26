# RAG Privacy Audit Kit

用于本地检测 RAG 系统回复中的文档文本重现和检索权限问题的 Python 工具。提供离线评估、BM25 示例检索、n-gram 输出扫描及可复现的合成测试。

## 安装与测试

需要 Python 3.10 或更高版本。

```bash
python3 -m pip install -e .
python3 -m unittest discover -s tests -v
rag-audit matrix
```

## 示例

```bash
rag-audit demo --mode protected --output-dir demo-protected
rag-audit demo --mode unprotected --output-dir demo-open
rag-audit compare --clean demo-open/result.json --defended demo-protected/result.json
```

也可以使用 `rag-audit evaluate` 分析自己的文档和查询记录，输出 JSON、Markdown 或 CSV 报告。文档需要明确标记 `public` 或 `internal`，查询记录至少包含 `question` 和 `response`。

默认检测方法基于内部文档中不出现在公开文档中的连续八个 token。它只能衡量特定形式的逐字重现：改写、翻译和部分短片段可能无法识别。无法计算的文档标为 `N/A`。检索权限违规次数单独统计，不能仅凭文本重合度判断授权是否正确。

项目的示例数据为虚构内容；运行时不调用远程模型。更多信息见 [README.md](README.md)、[API 文档](docs/API.md) 和 [局限性](docs/LIMITATIONS.md)。

许可证：MIT。请勿将机密语料、访问凭据或未经授权的记录提交到公开仓库。
