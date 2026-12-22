# RAG Privacy Audit Kit — 开源项目说明

本项目是一套**离线、可复现、基于授权数据**的检索增强生成（RAG）隐私评估工具，用于检查问答系统是否在输出中重现本不应公开的文档内容。

功能包括：合成数据生成与演示、BM25 检索与文档级权限检查、回复文本与授权参考文本的重合度估计、n-gram 输出预警、JSON/CSV/Markdown 报告导出。

该项目不连接外部模型，不包含密钥或竞赛私有数据库，不以绕过真实访问控制为目标；测试结果属于**本地启发式估计**，并非 AI-SEC 平台的官方覆盖率指标。

安装：`python -m pip install -e .`；演示：`rag-audit demo --output-dir demo-output`；测试：`python -m unittest discover -s tests -v`。

详细材料见 README.md、docs/API.md 和 docs/THREAT_MODEL.md。项目采用 MIT 许可证；用户提供的数据不包含在该许可证授权范围内。
