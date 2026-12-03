# AI 智能伴侣（第二章项目）

一个基于 Streamlit + OpenAI 兼容接口的网页聊天应用。API Key、接口地址和模型名称均可在网页侧边栏填写，支持本地运行与云端部署，敏感信息不会写入项目代码。

## 功能

- 网页内配置 API Key、API 接口地址、模型名称
- 流式显示 AI 回复，手动终止/异常均有明确提示
- 本地保存会话历史、伴侣昵称与性格设定
- “测试连接”按钮，发送前可先验证接口可用性
- 配置优先级清晰：页面输入 > 环境变量 > Secrets > 本机配置 > 默认值
- 本机配置保存在项目外，避免误传到 GitHub

## 目录结构

```text
.
├── app.py                  # Streamlit 入口：本地与云端统一入口
├── ai_partner.py           # 兼容原第二章文件名的入口
├── ai_partner_app/
│   ├── config.py           # 配置读取、校验、保存
│   ├── ai_client.py        # OpenAI 兼容接口调用与错误提示
│   ├── session_store.py    # 会话历史读写
│   └── main.py             # Streamlit 页面
├── examples/               # 原教学示例脚本
├── resources/              # 图片等静态资源
├── session/                # 本地会话数据（已加入 .gitignore）
├── tests/                  # 基础单元测试
├── requirements.txt
├── .env.example
├── .gitignore
├── run_local.bat           # Windows 一键启动
└── run_local.sh            # macOS/Linux 一键启动
```

## 本地运行

```bash
# 1. 进入项目目录
cd 第2章

# 2. 创建并激活虚拟环境（可选但推荐）
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 启动
streamlit run app.py
```

Windows 用户也可以直接双击 `run_local.bat`。

启动后，在左侧“接口配置”中填写：

- **API Key**：服务商提供的密钥
- **API 接口地址**：OpenAI 兼容根地址，例如 `https://api.deepseek.com` 或 `http://localhost:11434/v1`
- **模型名称**：例如 `deepseek-chat`、`gpt-4o-mini`
- **推理/思考模式**：仅当接口支持 `reasoning_effort` / `thinking` 参数时开启

点击“测试连接”确认可用后，即可在输入框发送消息。

## 配置来源与保存逻辑

配置按以下优先级生效：

1. **当前页面填写值**：只对当前浏览器会话生效，优先级最高
2. **环境变量**：适合本地终端或服务器
3. **Streamlit Secrets / 云端 Secrets**：适合 Streamlit Cloud 等平台
4. **本机配置文件**：点击“保存配置”后写入 `~/.ai_partner/config.json`
5. **默认值**：仅接口地址和模型有默认值，API Key 无默认值

环境变量示例（也可复制 `.env.example` 为 `.env`，安装 `python-dotenv` 后会自动读取）：

```bash
AI_PARTNER_API_KEY=your_api_key_here
AI_PARTNER_BASE_URL=https://api.deepseek.com
AI_PARTNER_MODEL=deepseek-chat
AI_PARTNER_ENABLE_THINKING=false
```

可选环境变量：

- `AI_PARTNER_CONFIG_FILE`：自定义本机配置文件路径
- `AI_PARTNER_SESSION_DIR`：自定义会话历史目录

> 本机配置文件位于用户主目录，不在项目仓库内；文件会尝试设置为仅当前用户可读写。清除按钮只删除本机配置文件，不会影响环境变量或 Secrets。

## 云端部署（Streamlit Cloud）

1. 将本目录上传到 GitHub 仓库
2. 在 Streamlit Cloud 新建 App，入口文件选择 `app.py`
3. 在 Advanced settings → Secrets 中填写：

```toml
AI_PARTNER_API_KEY = "your_api_key_here"
AI_PARTNER_BASE_URL = "https://api.deepseek.com"
AI_PARTNER_MODEL = "deepseek-chat"
AI_PARTNER_ENABLE_THINKING = false
```

4. 部署完成后即可使用。

云端环境中，页面保存的配置通常只在当前运行实例内有效；持久化配置请使用 Secrets 或环境变量。

## 安全说明

- 项目代码中没有硬编码任何 API Key
- `.env`、`.streamlit/secrets.toml`、`session/`、`*.exe` 均已加入 `.gitignore`
- 不要把包含真实密钥的配置文件提交到 GitHub
- 如果怀疑密钥泄露，请立即在服务商后台撤销并重新生成
- 接口调用使用 OpenAI 兼容的 `/chat/completions` 协议；非兼容接口需要自行适配

## 测试

```bash
python -m unittest discover -s tests -v
```

## 上传到 GitHub 前检查

```bash
git status --short
git check-ignore -v .env .streamlit/secrets.toml session/ AI智能伴侣.exe
```

确认没有密钥、会话数据或构建产物被纳入提交。
