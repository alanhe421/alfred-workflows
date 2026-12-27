# Git Code
> 腾讯工蜂与 CNB 仓库检索


## Requirement

brew install node

## Feat

1. gc+关键词进行模糊检索
2. ⌃ 拷贝HTTP Repo链接/ ⌘ 拷贝SSH Repo链接
3. ⏎ 浏览器打开Repo地址
4. 支持多个工蜂或 CNB 服务进行环境变量配置`无限制`，如果不需要第二个，只需要配置`_1`的对应信息即可
5. ⌥ ⏎ 选择MR，再⌥ ⏎，显示repo打开的 Merge Request，同时支持关键词检索
6. 增加score权重设定，比如设置score_2=1，这样第二个服务项目可以优先排在前面，不设定，则默认为第一个项目列表在前
7. 一键拷贝所有MR链接
8. 支持查看分支/提交/Tag列表/AI设置
9. 支持选中文本唤起universial action-Git Code进行repo检索

### CNB 配置与使用

CNB 搜索结果使用随工作流分发的 [CNB 官方图标](https://cnb.cool/images/favicon.png)。

在 Alfred 的工作流环境变量中，将任一 `base_url_N`（例如 `base_url_1`）设为 `https://cnb.cool/` 或 `https://cnb.cool`，在同编号的 `access_token_N` 中填写个人访问令牌。仅使用 CNB 时只需这一组。与工蜂混用时各用一个编号，可选的 `score_N` 越大，该来源排序越靠前。

令牌需要 `account-engage:r`，使用范围须覆盖希望搜索的私有仓库。搜索覆盖当前账号以 Guest 或更高角色参与、且令牌可访问的仓库，跨组织搜索，默认显示每个来源的前 20 条，可用 `per_page` 调整。结果过多时可补全仓库名。

例如输入 `gc mes`、`gc mes-ai` 或 `gc mes-ai-studio`，选中 `shanhaizhihang/mes-ai-studio` 后按回车打开仓库，Ctrl+回车复制 HTTPS 克隆地址。访问私有仓库网页需要在浏览器登录有权限的账号。Cmd 复制 SSH 和 Alt 详情仅适用于工蜂。

整体设计，⏎均是浏览器打开对应URL，⌥为进一步操作。



[![](https://img.shields.io/badge/version-v1.23-green?style=for-the-badge)](https://img.shields.io/badge/version-v1.23-green?style=for-the-badge)
[![](https://img.shields.io/badge/download-click-blue?style=for-the-badge)](https://github.com/alanhe421/alfred-workflows/raw/master/git-code/Git%20Code.alfredworkflow)




<!-- more -->
![](screenshots/screenshot.gif)

## Configuration

![screenshot1.png](screenshots/screenshot1.png)
![screenshot2.png](screenshots/screenshot2.jpg)
