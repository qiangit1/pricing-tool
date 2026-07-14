# 📋 每日报价存档

## 使用方式

### 方式一：本地模式（双击 HTML）
直接双击 `index.html`，数据存在浏览器的 IndexedDB 中，仅本机可用。

### 方式二：本地服务器（局域网）
双击 `启动服务.bat` 或运行 `python server.py`。

- 本机: `http://localhost:8000`
- 局域网手机: 同一 WiFi 下，`http://你电脑IP:8000`

### 方式三：Railway 云部署（推荐，手机在外也能用）
将应用部署到 Railway 免费云，电脑关机也不影响，手机随时随地访问和编辑。

#### 部署步骤

**1. 准备 GitHub 仓库**
把 `pricing-tool` 目录推送到 GitHub：

```bash
# 在 pricing-tool 目录下执行
git init
git add .
git commit -m "报价存档工具"
# 去 GitHub 新建一个仓库，然后：
git remote add origin https://github.com/你的用户名/pricing-tool.git
git push -u origin main
```

**2. 在 Railway 部署**

1. 打开 https://railway.app
2. 用 GitHub 账号登录
3. 点击 **New Project** → **Deploy from GitHub repo**
4. 选择刚推送的仓库
5. Railway 会自动检测 Python 项目，安装依赖并启动
6. 项目启动后，Railway 会自动提供一个 `*.railway.app` 域名
7. **添加 PostgreSQL 数据库**：
   - 在项目页面点击 **New** → **Database** → **Add PostgreSQL**
   - Railway 会自动设置 `DATABASE_URL` 环境变量
   - 重启一次项目让它连上数据库
8. 打开分配的域名，报价工具已上线

**3. 数据迁移**
如果本地已有数据，先在本地启动服务器，进入 **管理 → 导出数据**，拿到 JSON 文件，然后在新部署的线上版本中 **管理 → 导入数据**。

#### 更新部署
修改代码后推送到 GitHub，Railway 自动重新部署。

## 本地开发

```bash
pip install -r requirements.txt
python server.py
```

## 文件说明

| 文件 | 说明 |
|------|------|
| `index.html` | 主应用 |
| `server.py` | Flask 后端（支持 SQLite 和 PostgreSQL）|
| `requirements.txt` | Python 依赖 |
| `Procfile` | Railway 部署配置 |
| `启动服务.bat` | 本地一键启动 |
| `prices.db` | 本地 SQLite 数据文件 |
