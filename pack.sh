#!/bin/bash
# ReportHub 离线部署打包脚本
# 用于 Kylin V10 aarch64 环境
# 完全离线，所有依赖从本地打包

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BUILD_DIR="$SCRIPT_DIR/build"
PACKAGE_NAME="reporthub-aarch64"
PACKAGE_DIR="$BUILD_DIR/$PACKAGE_NAME"

# 清理旧的构建目录
echo "=== 清理旧的构建目录 ==="
rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR"

# 版本信息 - 使用 musl 版本以获得更好的兼容性
PYTHON_VERSION="3.10"
PYTHON_BUILD="20260310"
PYTHON_URL="https://github.com/astral-sh/python-build-standalone/releases/download/${PYTHON_BUILD}/cpython-${PYTHON_VERSION}.20+${PYTHON_BUILD}-aarch64-unknown-linux-musl-install_only.tar.gz"

echo "=== 下载便携式 Python (aarch64 musl) ==="
mkdir -p "$PACKAGE_DIR/python"
curl -L "$PYTHON_URL" | tar -xz -C "$PACKAGE_DIR/python" --strip-components=1

echo "=== 复制 musl 动态链接器 ==="
# 从仓库本地复制，无需网络下载
cp "$SCRIPT_DIR/backend/app/static/ld-musl-aarch64.so.1" "$PACKAGE_DIR/"

echo "=== 下载 aarch64 musl wheel 包 ==="
mkdir -p "$PACKAGE_DIR/wheels"

# 下载 get-pip.py 作为备用
curl -L "https://bootstrap.pypa.io/get-pip.py" -o "$PACKAGE_DIR/wheels/get-pip.py"

# 先下载 pip
pip download pip setuptools wheel -d "$PACKAGE_DIR/wheels"

# 下载应用依赖 (musllinux 版本)
pip download \
    --platform musllinux_1_2_aarch64 \
    --python-version 310 \
    --only-binary=:all: \
    -r "$SCRIPT_DIR/backend/requirements.txt" \
    -d "$PACKAGE_DIR/wheels"

echo "=== 构建前端 ==="
cd "$SCRIPT_DIR/frontend"
npm install
npm run build

echo "=== 复制应用代码 ==="
mkdir -p "$PACKAGE_DIR/app"
cp -r "$SCRIPT_DIR/backend" "$PACKAGE_DIR/app/"
mkdir -p "$PACKAGE_DIR/app/frontend/dist"
cp -r "$SCRIPT_DIR/frontend/dist/"* "$PACKAGE_DIR/app/frontend/dist/"

# 清理测试文件和缓存
rm -rf "$PACKAGE_DIR/app/backend/outputs/"*
rm -rf "$PACKAGE_DIR/app/backend/uploads/"*
rm -f "$PACKAGE_DIR/app/backend/test_document.docx"
find "$PACKAGE_DIR" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null

echo "=== 创建运行脚本 ==="
# install.sh
cat > "$PACKAGE_DIR/install.sh" << 'EOF'
#!/bin/bash
# ReportHub 离线安装脚本
# 完全离线，无需网络

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON="$SCRIPT_DIR/python/bin/python3"

echo "=== 安装 musl 动态链接器 ==="
if [ ! -f /lib/ld-musl-aarch64.so.1 ]; then
    cp "$SCRIPT_DIR/ld-musl-aarch64.so.1" /lib/ld-musl-aarch64.so.1
    chmod 755 /lib/ld-musl-aarch64.so.1
    echo "已安装 musl 动态链接器到 /lib/ld-musl-aarch64.so.1"
else
    echo "musl 动态链接器已存在"
fi

echo "=== 安装 Python 依赖 ==="
"$PYTHON" -m pip install --no-index --find-links="$SCRIPT_DIR/wheels" -r "$SCRIPT_DIR/app/backend/requirements.txt"

echo "=== 修复 .so 文件后缀 ==="
# musl Python 需要 .musl.so 后缀，但 wheel 提供 .gnu.so
cd "$SCRIPT_DIR/python/lib/python3.10/site-packages"
for pkg in lxml greenlet markupsafe sqlalchemy; do
    if [ -d "$pkg" ]; then
        cd "$pkg"
        for f in *.cpython-310-aarch64-linux-gnu.so; do
            if [ -f "$f" ]; then
                ln -sf "$f" "${f/gnu/musl}"
            fi
        done
        cd ..
    fi
done

echo "=== 安装完成 ==="
echo "请运行 ./start.sh 启动服务"
EOF
chmod +x "$PACKAGE_DIR/install.sh"

# start.sh
cat > "$PACKAGE_DIR/start.sh" << 'EOF'
#!/bin/bash
# ReportHub 启动脚本

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR/app/backend"

export PORT=${PORT:-5000}
"$SCRIPT_DIR/python/bin/python" run.py --host 0.0.0.0 --port $PORT
EOF
chmod +x "$PACKAGE_DIR/start.sh"

echo "=== 创建使用说明 ==="
cat > "$PACKAGE_DIR/README.txt" << 'EOF'
ReportHub 离线部署包
===================

系统要求：
- Linux aarch64 (ARM64) 架构

安装步骤：
1. 解压: tar -xzvf reporthub-aarch64.tar.gz
2. 进入目录: cd reporthub-aarch64
3. 安装依赖: ./install.sh
4. 启动服务: ./start.sh
5. 访问: http://localhost:5000

目录结构：
├── python/              - 便携式 Python 3.10 (musl版)
├── app/                 - 应用代码
├── wheels/              - 离线依赖包
├── ld-musl-aarch64.so.1 - musl 动态链接器
├── install.sh           - 安装脚本
└── start.sh             - 启动脚本

数据存储：
- 数据库: app/backend/instance/reporthub.db
- 上传文件: app/backend/uploads/
- 输出文件: app/backend/outputs/

端口配置：
默认端口 5000，可通过环境变量修改：
  PORT=80 ./start.sh

完全离线：
本包包含所有必需依赖（包括 musl 动态链接器），无需网络连接即可安装运行。
EOF

echo "=== 打包 ==="
cd "$BUILD_DIR"
tar -czvf "$SCRIPT_DIR/${PACKAGE_NAME}.tar.gz" "$PACKAGE_NAME"

echo "=== 完成 ==="
echo "打包文件: $SCRIPT_DIR/${PACKAGE_NAME}.tar.gz"
ls -lh "$SCRIPT_DIR/${PACKAGE_NAME}.tar.gz"
