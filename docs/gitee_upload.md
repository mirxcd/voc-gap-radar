# Gitee（码云）上传步骤

> 目标：把本地项目变成一个可以发给面试官的链接，例如：
> `https://gitee.com/你的用户名/voc-gap-radar`

---

## 先准备

1. 确认代码压缩包在桌面：

```text
C:\Users\ffs\Desktop\VOC-Gap-Radar-项目代码.zip
```

2. 解压到桌面，得到文件夹：

```text
C:\Users\ffs\Desktop\voc-gap-radar
```

3. 确认文件夹里有：

```text
app.py
core.py
pipeline.py
README.md
data\
docs\
scripts\
```

> 不要把 `.env` 上传。里面有你的 API Key。  
> `.venv` 也不用上传，太大。

---

# 方法一：网页上传（不装软件）

## 1. 注册 / 登录

打开：

```text
https://gitee.com
```

用手机号或邮箱注册，然后登录。

## 2. 新建仓库

右上角 `+` → **新建仓库**。

填写：

| 项目 | 填什么 |
| --- | --- |
| 仓库名称 | `voc-gap-radar` |
| 仓库路径 | `voc-gap-radar` |
| 仓库介绍 | 从竞品评论到产品机会的 LLM Agent 原型 |
| 是否开源 | **公开** |
| 初始化仓库 | **不要勾选** README / .gitignore / 许可证 |

点 **创建**。

> 选择“公开”面试官才能直接打开。  
> 如果选“私有”，需要把面试官加成员，比较麻烦。

## 3. 上传文件

进入新仓库页面，找到 **上传文件** 或 **上传代码**。

1. 解压 `VOC-Gap-Radar-项目代码.zip`
2. 打开 `voc-gap-radar` 文件夹
3. 把里面的内容拖进上传区域

如果 Gitee 支持拖文件夹，会一次性上传所有文件。

如果只支持上传文件：

1. 先上传根目录文件：`app.py`、`core.py`、`pipeline.py`、`README.md` 等
2. 点 **新建文件夹**，创建 `data`、`docs`、`scripts`
3. 进入每个文件夹，再点 **上传文件**，上传里面的文件
4. `.streamlit` 和 `.env.example` 是隐藏文件，找不到可以跳过；不影响运行

## 4. 提交

填写提交信息：

```text
Initial commit
```

点 **提交**。

## 5. 复制链接

浏览器地址栏就是项目地址：

```text
https://gitee.com/你的用户名/voc-gap-radar
```

把它发给面试官。

---

# 方法二：Git 命令行（更可靠）

适合愿意装一个 Git 的情况。文件夹多的时候比网页上传快。

## 1. 安装 Git

下载：

```text
https://git-scm.com/download/win
```

双击安装，全部默认选项即可。

## 2. 在 Gitee 新建仓库

和方法一一样，创建 `voc-gap-radar`，选择公开，不要初始化 README。

创建后复制仓库的 HTTPS 地址：

```text
https://gitee.com/你的用户名/voc-gap-radar.git
```

## 3. 打开 Git Bash

进入项目文件夹：

```text
C:\Users\ffs\Desktop\voc-gap-radar
```

在文件夹空白处右键 → **Open Git Bash here**。

或者打开 Git Bash，运行：

```bash
cd /c/Users/ffs/Desktop/voc-gap-radar
```

## 4. 配置用户名和邮箱

```bash
git config --global user.name "高鹏"
git config --global user.email "你的邮箱"
```

## 5. 初始化并提交

```bash
git init
git add .
git commit -m "Initial commit"
```

> `.gitignore` 会自动排除 `.env`、`.venv`、`__pycache__`。

## 6. 关联 Gitee 仓库

把下面的地址换成你的仓库地址：

```bash
git remote add origin https://gitee.com/你的用户名/voc-gap-radar.git
git branch -M master
git push -u origin master
```

## 7. 输入账号密码

- 用户名：你的 Gitee 用户名
- 密码：你的 Gitee 密码

如果密码不对，用**私人令牌**：

1. Gitee → 设置 → 安全设置 → 私人令牌
2. 生成新令牌，勾选 `projects`
3. 复制令牌
4. 在 Git 密码提示处粘贴令牌

## 8. 如果提示 rejected

如果新建仓库时勾选了 README，先合并：

```bash
git pull origin master --allow-unrelated-histories
git push -u origin master
```

## 9. 检查

打开：

```text
https://gitee.com/你的用户名/voc-gap-radar
```

确认能看到 `app.py`、`README.md`、`data`、`docs`。

---

# 安全提醒

- 不要上传 `.env`
- 如果发现 `.env` 已经上传，立刻删除并更换 API Key：

```bash
git rm --cached .env
git commit -m "Remove .env"
git push
```

- 评论数据只用于个人研究/面试演示，不要公开传播
- 仓库公开前，确认没有公司敏感数据

---

# 发给面试官

```text
项目代码（不含 API Key）：
https://gitee.com/你的用户名/voc-gap-radar

1 页项目说明：
[PDF]

2 分钟 demo：
[视频链接]
```
