# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

ReportHub is a standalone web service that converts Word test records to Excel issue sheets. It targets single-machine/air-gapped environments (e.g., KylinV10, a Chinese domestic Linux distribution) with performance constraints.

## Commands

### Development

```bash
# Start backend (from project root)
cd backend && python run.py
# Access at http://localhost:5000

# Frontend development (optional, backend serves built frontend)
cd frontend && npm run dev

# Build frontend for production
cd frontend && npm run build
```

### Production

```bash
# Build frontend first
cd frontend && npm run build

# Run with gunicorn
cd backend && gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"
```

## Architecture

### Backend (Flask)

- **Application Factory**: `backend/app/__init__.py` - Flask app creation with SQLAlchemy, CORS, and logging
- **Routes**: `backend/app/routes/` - REST API endpoints:
  - `main.py` - SPA serving and fallback routing
  - `template.py` - Template CRUD operations
  - `conversion.py` - Word→Excel conversion and download (with ZIP packaging for images)
  - `preview.py` - Document structure preview and field extraction
  - `history.py` - Conversion history listing and details
  - `lock.py` - Document locking for concurrent editing
  - `shared.py` - Shared document collaboration
- **Services**: `backend/app/services/` - Business logic:
  - `converter.py` - Core Word→Excel conversion with field extraction and image handling
  - `structure_parser.py` - Parses document hierarchy, builds heading trees
  - `heading_parser.py` - Recognizes headings by style/numbering/custom patterns
  - `image_extractor.py` - Extracts images from Word documents to independent directories
  - `excel_reader.py` - Reads/writes Excel files for shared document editing
  - `rule_generator.py` - Generates parsing rules from user-marked samples
- **Models**: `backend/app/models/models.py` - SQLAlchemy models (Template, ConversionRecord, DocumentLock, SharedDocument)

**Dependencies**: Flask, Flask-SQLAlchemy, Flask-CORS, python-docx, openpyxl, Werkzeug

### Frontend (Vue 3)

- **Entry**: `frontend/src/main.js` - Vue app with naive-ui and vue-router
- **Views**: `frontend/src/views/` - Page components:
  - `Preview.vue` - Multi-step wizard: upload → configure → preview → map fields → convert
  - `Home.vue` - Landing page with quick actions
  - `Templates.vue` - Template management UI
  - `History.vue` - Conversion history browser
  - `Shared.vue` - Shared documents collaboration
- **API Layer**: `frontend/src/api/index.js` - Axios wrapper for backend API calls
- **Router paths**: `/`, `/templates`, `/history`, `/preview`, `/shared`

### Data Flow

**Conversion Flow:**
1. Upload Word files → `POST /api/upload` → stored in `backend/uploads/`
2. Preview structure → `POST /api/preview` → returns hierarchy tree with `extractedFields`
3. Configure: split level, title level mapping (配置项名称/漏洞名称), field mappings
4. Convert → `POST /api/convert` with `mappingConfig`
5. Download → Excel with images packaged in ZIP

**Key mappingConfig structure:**
```json
{
  "splitLevel": 4,
  "titleLevelConfig": {
    "configItemLevel": 3,
    "vulnerabilityLevel": 4
  },
  "fieldExtraction": {"enabled": false, "splitByField": "问题位置"},
  "problemFilter": {"enabled": true, "pattern": "-问题", "mode": "include"},
  "fieldMappings": [{"sourceField": "问题位置", "targetColumn": "软件问题位置"}]
}
```

## Important Patterns

### Null-safe dict access

**Always use `or` pattern instead of default argument** - `.get(key, default)` returns `None` if key exists with `None` value:

```python
# Wrong - returns None if key exists with None value
data.get('field', {})
data.get('items', [])

# Correct - handles None values properly
data.get('field') or {}
data.get('items') or []
```

### Field extraction consistency

**Preview and conversion must use the same field extraction logic.** The `_extract_fields_chinese()` function in `converter.py` extracts `{字段名: 值}` from content. This is called:
- In `preview.py` to populate `node['extractedFields']`
- In `converter.py` `_build_row_v2()` - **must always run**, not conditionally

### Image directory structure

Each conversion creates an independent image directory to avoid mixing images from different documents:

```
backend/outputs/
├── 文档A.xlsx
├── 文档B.xlsx
└── images/
    ├── 文档A/          ← Independent directory
    │   ├── 图片-001.png
    │   └── 图片-002.png
    └── 文档B/          ← Independent directory
        └── 图片-001.png
```

### Time handling

Use `datetime.now()` (local time) consistently. Do not use `datetime.utcnow()`.

## File Locations

- SQLite database: `backend/instance/reporthub.db`
- Uploads: `backend/uploads/`
- Outputs: `backend/outputs/`
- Images: `backend/outputs/images/{filename_stem}/`
- Max upload size: 50MB
- Supported formats: .docx, .doc

## Known Issues & Workarounds

### Edge 浏览器闪烁和无法最小化问题

**修复位置：** `frontend/src/main.js` - 在 vue-router 初始化前拦截 `visibilitychange` 事件

**注意事项：**
- 不要在前端代码中监听 `visibilitychange` 事件并调用 `history.replaceState`
- 不要在 App.vue 或其他组件中添加 visibilitychange/blur/focus 事件处理来"修复"浏览器问题
