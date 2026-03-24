#!/usr/bin/env python3
"""ReportHub 后端启动入口"""

import os
import argparse
from app import create_app

app = create_app()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='ReportHub 后端服务')
    parser.add_argument('-p', '--port', type=int, default=None,
                        help='服务端口 (默认: 5000)')
    parser.add_argument('--host', type=str, default='0.0.0.0',
                        help='监听地址 (默认: 0.0.0.0)')
    parser.add_argument('--debug', action='store_true', default=None,
                        help='启用调试模式')
    args = parser.parse_args()

    # 优先级：命令行参数 > 环境变量 > 默认值
    port = args.port or int(os.environ.get('PORT', 5000))
    debug = args.debug if args.debug is not None else \
            os.environ.get('FLASK_DEBUG', 'true').lower() == 'true'

    print(f"启动 ReportHub 服务: http://{args.host}:{port}")
    app.run(host=args.host, port=port, debug=debug)
