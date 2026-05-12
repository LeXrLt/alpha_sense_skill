# AlphaSense 搜索下载 Skill

让 AI Agent 帮你在 [AlphaSense](https://www.alpha-sense.com/) 上搜索关键词并自动下载研报、财报等文档（PDF格式）。

> 你不需要懂任何技术，全程用自然语言跟 Agent 对话即可完成。

---

## 🚀 安装

把下面这段话发给你的 Agent：

> 请帮我安装 AlphaSense 搜索技能。技能仓库地址是 https://github.com/LeXrLt/alpha_sense_skill.git ，请克隆到本地的 skills 目录下，然后运行 `setup_env.sh` 初始化环境。

Agent 会自动完成以下事情：
1. 把代码下载到本地
2. 检查系统是否安装了 Chrome/Chromium 浏览器和 ChromeDriver
3. 创建 Python 虚拟环境并安装依赖

---

## 🔑 配置账号

安装完成后，你需要告诉 Agent 你的 AlphaSense 账号。对 Agent 说：

> 请帮我配置 AlphaSense 的登录信息，我的邮箱是 xxx@example.com，密码是 xxx

Agent 会把你的账号信息写入 `.env` 文件（这个文件不会上传到网上，请放心）。

`.env` 文件中的配置项说明：

| 变量名 | 是否必填 | 说明 |
|--------|---------|------|
| `ALPHA_SENSE_EMAIL` | ✅ 必填 | 你的 AlphaSense 登录邮箱 |
| `ALPHA_SENSE_PASSWORD` | ✅ 必填 | 你的 AlphaSense 登录密码 |
| `ALPHA_SENSE_OUTPUT_DIR` | 可选 | 自定义下载目录（默认在 skill 目录下的 `output/`） |
| `ALPHA_SENSE_DEBUG` | 可选 | 设为 `true` 可开启截图调试模式 |

---

## 📖 使用方法

配置好账号后，直接用自然语言告诉 Agent 你想搜什么就行了。

### 示例对话

**搜索并下载：**

> 在 AlphaSense 上搜索"推特"

> 帮我在 AlphaSense 上搜索 Tesla，下载前 5 篇

> 搜一下百度最新的研报

> Search for Nvidia earnings on AlphaSense

**查看结果：**

> 刚才下载的文件在哪里？

Agent 会告诉你文件保存在 `output/关键词/` 目录下，都是 PDF 格式。

---

## ❓ 常见问题

### 首次使用需要登录吗？

第一次运行时会自动登录你的 AlphaSense 账号。之后会记住登录状态，不需要重复登录。

### 搜索没有结果怎么办？

AlphaSense 的内容取决于你的订阅范围。如果某个关键词没有结果，可以换一个试试。

### 登录失败了怎么办？

对 Agent 说：

> AlphaSense 登录失败了，请帮我重置登录状态

Agent 会清除旧的登录缓存，下次运行时重新登录。

### 想看运行过程的截图？

对 Agent 说：

> 请把 AlphaSense 的调试模式打开

Agent 会将 `ALPHA_SENSE_DEBUG` 设为 `true`，之后每次运行都会在 `screenshots/` 目录保存截图。

---

## 📁 文件说明

```
alpha_sense_skill/
├── search_and_download.py   # 核心脚本
├── skill.json               # Skill 描述文件（Agent 读取）
├── SKILL.md                 # 技术文档
├── setup_env.sh             # 环境初始化脚本
├── requirements.txt         # Python 依赖
├── README.md                # 本文件
├── .env                     # 你的账号配置（不会上传）
├── chrome_profile/          # 浏览器登录状态缓存
└── output/                  # 下载的文件
```

---

## 📜 许可

MIT License
