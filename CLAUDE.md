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

- **Application Factory**: `backend/app/__init__.py` - Flask app creation with SQLAlchemy and CORS
- **Routes**: `backend/app/routes/` - REST API endpoints (main, template, conversion, history)
- **Services**: `backend/app/services/` - Business logic, notably `converter.py` for Word→Excel conversion
- **Models**: `backend/app/models/models.py` - SQLAlchemy models (Template, ConversionRecord)
- **Configuration**: `backend/app/config.py` - SQLite path, upload/output folders, 50MB max upload

**Dependencies**: Flask, Flask-SQLAlchemy, Flask-CORS, python-docx, openpyxl, Werkzeug

The backend serves the built Vue frontend from `frontend/dist/` at the root route.

### Frontend (Vue 3)

- **Entry**: `frontend/src/main.js` - Vue app with naive-ui and vue-router
- **App Shell**: `frontend/src/App.vue` - Layout with collapsible sidebar navigation
- **Views**: `frontend/src/views/` - Home (file conversion), Templates, History
- **API Layer**: `frontend/src/api/index.js` - Axios wrapper for backend API calls

**Dependencies**: Vue 3, vue-router, naive-ui, axios, @vicons/ionicons5

### Data Flow

1. User uploads Word files via frontend → `POST /api/upload`
2. Files stored in `backend/uploads/`
3. User triggers conversion → `POST /api/convert` with file list and optional template
4. `converter.py` parses Word, generates Excel in `backend/outputs/`
5. Conversion record saved to SQLite, user downloads result

### Key Files

- `backend/app/services/converter.py`: Core Word→Excel logic using python-docx and openpyxl
- `backend/app/routes/main.py`: Serves Vue SPA and handles fallback routing
- `frontend/src/api/index.js`: All API calls centralized here

## Configuration

Environment variables (optional):
- `SECRET_KEY`: Flask secret key (default: dev key)
- `DATABASE_URL`: Database URL (default: SQLite)

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /api/templates | List templates |
| POST | /api/templates | Create template |
| GET | /api/templates/:id | Get template details |
| PUT | /api/templates/:id | Update template |
| DELETE | /api/templates/:id | Delete template |
| POST | /api/templates/export | Export templates |
| POST | /api/templates/import | Import templates |
| POST | /api/upload | Upload Word files |
| POST | /api/convert | Execute conversion |
| GET | /api/download/:filename | Download converted file |
| GET | /api/history | List conversion history |
| GET | /api/history/:id | Get history detail |
| GET | /health | Health check |

## Notes

- SQLite database: `backend/instance/reporthub.db`
- Uploads: `backend/uploads/` (auto-created)
- Outputs: `backend/outputs/` (auto-created)
- Max upload size: 50MB
- Supported formats: .docx, .doc
- Template columns define Excel headers; `rules` field reserved for future parsing customization

## Known Issues & Workarounds

### Edge 浏览器闪烁和无法最小化问题

**问题：** vue-router 在 `visibilitychange` 事件中调用 `history.replaceState` 保存滚动位置，这在 Edge 浏览器中会触发闪烁和无法最小化的异常行为。

**修复位置：** `frontend/src/main.js` - 在 vue-router 初始化前拦截 `visibilitychange` 事件

**注意事项：**
- 不要在前端代码中监听 `visibilitychange` 事件并调用 `history.replaceState`
- 不要在 App.vue 或其他组件中添加 visibilitychange/blur/focus 事件处理来"修复"浏览器问题
- 此修复会禁用 vue-router 的滚动位置恢复功能，但对单页应用影响很小
