# 测试文档

## ceshi_test.docx

用于测试 Word 文档识别和转换功能的示例文档。

### 文档结构

该文档包含以下层级结构：
- 1级标题：测试项
- 2级标题：测试模块
- 3级标题：测试点
- 4级标题：具体问题（包含字段提取内容）

### 字段识别

文档内容包含以下可识别字段：
- 问题位置
- 问题描述
- 测试结果
- 风险等级

### 使用方式

1. **前端测试**：访问 http://localhost:5000/preview，上传此文档
2. **API 测试**：
   ```bash
   # 上传文档
   curl -X POST http://localhost:5000/api/upload \
     -F "files=@ceshi_test.docx"

   # 预览文档结构
   curl -X POST http://localhost:5000/api/preview \
     -H "Content-Type: application/json" \
     -d '{"file_path": "ceshi_test.docx", "split_level": 4}'
   ```
