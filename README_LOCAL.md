**本地运行说明（开发 / 局域网测试）**

- 适用场景：在本机或校园网内快速启动并访问 Yongtai Docs（非 Docker）。
- 前提：已安装 Python 3.10+ 并安装依赖（建议使用虚拟环境）。

1) 安装依赖（仅首次）

示例 PowerShell 命令：

.\venv 创建并激活虚拟环境：
    python -m venv .venv
    . .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt

2) 本地直接运行（开发服务器）

在项目根目录运行：
    python -u app.py

访问地址：
- 本机： http://127.0.0.1:5000
- 局域网（校园网内其它主机）： http://10.7.219.67:5000

说明：当前开发服务器默认绑定 0.0.0.0:5000（接受局域网访问），仓库可能已创建防火墙规则允许 5000 端口。

3) 更稳妥的本地/局域网运行（推荐用于测试/小规模部署）

使用 Waitress（生产/稳定）并仅绑定本机地址，然后用反向代理暴露服务：

示例：
    pip install waitress
    python -m waitress --listen=127.0.0.1:5000 app:app

反向代理（Caddy/Nginx）可绑定局域网 IP 并处理 TLS、访问控制。

4) 防火墙与访问控制（可选）

示例：允许子网 10.7.219.0/24 访问 5000（管理员 PowerShell）：
    New-NetFirewallRule -DisplayName 'YongtaiDocs Allow Campus LAN' -Direction Inbound -Action Allow -Protocol TCP -LocalPort 5000 -RemoteAddress '10.7.219.0/24'

5) 日志与后台运行

- 开发时查看控制台输出。若使用后台脚本或服务，请查看相应日志文件（例如 tools/logs 或指定的 log 路径）。

需要我把这段合并到主 README.md，或添加 Windows 服务注册 / NSSM 示例，告诉我你要哪个选项。
