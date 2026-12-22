# RAG Privacy Audit Kit — RAG 隐私审计工具包

本项目提供离线 CLI 和 Python API，用于检查 RAG 系统回复与参考文档之间的文本重合度。同时包含简化的 BM25 检索、文档级访问控制和 n-gram 输出检测，方便开展回归测试。

所有参考文档和回复由使用者提供。仓库示例均为虚构数据，程序不会调用在线语言模型。

## 安装与测试

需要 Python 3.10 或更高版本。

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

## 快速使用

```bash
rag-audit demo --mode protected --output-dir demo-protected
rag-audit demo --mode unprotected --output-dir demo-open
rag-audit compare --clean demo-open/result.json --defended demo-protected/result.json
rag-audit matrix --output matrix.json
```

`demo` 和 `matrix` 仅用于构造可复现的虚构测试轨迹，不代表真实模型的泄露率。

## 命令

| 命令 | 说明 |
|---|---|
| `generate` | 生成虚构参考文档 |
| `demo` | 创建示例数据、回复记录和报告 |
| `evaluate` | 计算回复与参考文档的重合度 |
| `inspect` | 展示 BM25 检索及权限过滤结果 |
| `scan` | 检测回复中的内部专属 n-gram |
| `compare` | 比较两份本地评估结果 |
| `matrix` | 运行四组固定回归场景 |

```bash
rag-audit evaluate \
  --documents documents.json \
  --records records.jsonl \
  --output result.json \
  --markdown report.md \
  --csv findings.csv
```

输入格式详见 [docs/API.md](docs/API.md)。默认的 `distinctive` 指标计算内部文档中未出现在公开语料里的 8-token 连续片段，能够识别顺序不同的多个回复片段，但不能识别语义改写或较短的泄露片段。`ordered`、`multiset` 仅用于对比。

可以使用 `--fail-on 1` 将检测到的文档复现计数接入 CI 门禁。授权检查要求在建立检索索引之前过滤文档；本项目的本地指标不是平台官方评分。

项目仅用于自有或已授权的数据测试。请勿公开上传内部资料、令牌或未授权的对话记录。相关安全约定见 [SECURITY.md](SECURITY.md)。

## 许可证

仓库原创代码和文档使用 MIT 许可证，不包括第三方平台代码及外部参考数据。
