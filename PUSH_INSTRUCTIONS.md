# GitHub 推送说明（权限待开通）

## 当前状态
- GitHub 账号：`carelesshops`（已连接，读权限可用）
- 创建仓库 / 推送文件：均返回 `403 Resource not accessible by integration`
- 原因：GitHub App 的 integration token 只有只读权限，未授予仓库写权限
- 这是授权范围问题，不是登录过期（reconnect 不能解决）

## 用户需做的（一次性）
1. 打开 GitHub → Settings → Applications（或 WorkBuddy 连接器管理页的 GitHub 项）
2. 找到 WorkBuddy / 对应的 GitHub App，进入授权配置
3. 勾选仓库权限：`Contents: read and write`、`Metadata: read`（建库还需 `Administration: read and write` 或直接在 GitHub 网页手动建一个空仓库）
4. 保存后重新连接连接器

## 开通后一键推送
权限开通后，可在任意有 git 的环境执行（仓库需先建好，或改用有建库权限的方式）：

```bash
cd gh_repo
git init
git add .
git commit -m "Add 2026-12-07 football odds reproducibility archive"
git remote add origin https://github.com/carelesshops/<repo-name>.git
git push -u origin main
```

或告诉我"权限开了"，我用连接器的推送工具直接推。

## 本地已验证
`python verify.py` → 断言 55/55，退出码 0（从原始赔率重跑，逐字段一致）。
