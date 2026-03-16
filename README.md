# ReportHub

将 Word 测试记录转换为 Excel 问题单的单机 Web 服务工具。

## 功能特性

- 上传 Word 文档（.docx, .doc）
- 自定义模板管理
- 自动转换为 Excel 格式
- 历史记录查看与下载

## 技术栈

- **后端**: Flask 2.x + SQLite
- **前端**: Vue 3 + Vite + Naive UI
- **文档处理**: python-docx, openpyxl

## 快速开始

### 环境要求

- Python 3.8+
- Node.js 18+ (仅开发时需要)

### 安装依赖

```bash
# 后端依赖
cd backend
pip install -r requirements.txt

# 前端依赖（开发时）
cd ../frontend
npm install
```

### 运行

```bash
# 开发模式
cd backend
python run.py

# 访问 http://localhost:5000
```

## 项目结构

```
ReportHub/
├── backend/                # Flask 后端
│   ├── app/
│   │   ├── __init__.py     # 应用工厂
│   │   ├── config.py       # 配置
│   │   ├── models/         # 数据模型
│   │   ├── routes/         # API 路由
│   │   └── services/       # 业务逻辑
│   ├── instance/           # SQLite 数据库
│   ├── uploads/            # 上传文件
│   ├── outputs/            # 输出文件
│   └── run.py              # 启动入口
├── frontend/               # Vue 3 前端
│   ├── src/
│   │   ├── views/          # 页面组件
│   │   ├── api/            # API 封装
│   │   └── main.js         # 入口
│   └── dist/               # 构建产物
└── README.md
```

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/templates | 模板列表 |
| POST | /api/templates | 创建模板 |
| GET | /api/templates/:id | 模板详情 |
| PUT | /api/templates/:id | 更新模板 |
| DELETE | /api/templates/:id | 删除模板 |
| POST | /api/upload | 上传文件 |
| POST | /api/convert | 执行转换 |
| GET | /api/history | 历史记录 |
| GET | /api/download/:filename | 下载文件 |

## 兼容性

- 支持 KylinV10（国产 Linux）
- Python 3.8+ 兼容
- 纯 Python 依赖，无需系统级安装

## License

MIT
