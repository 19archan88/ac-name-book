# ac-name-book · 姓名之书

为孩子创作可共读、可珍藏的姓名故事书。将姓名字义、家庭记忆和父母心愿组织成“始—来—在—去—终”的完整故事，并制作离线阅读器与实体出版文件。

当前版本 **v1.3.0**。仓库：[19archan88/ac-name-book](https://github.com/19archan88/ac-name-book)；[下载正式安装包](https://github.com/19archan88/ac-name-book/releases/tag/v1.3.0)。正式包只含孙书悦参考案例：完整54页HTML阅读器和独立Markdown内容稿。参考HTML不内嵌可再生成的PDF、PNG、Markdown附件；阅读、目录、放大、书写演示、朗读及浏览器打印保留。新书的成套出版与下载能力仍保留。

## 安装与调用

将整个 `ac-name-book` 文件夹放入 Codex 的 `~/.codex/skills/`，保留目录层级。下一轮对话中使用：

> 请使用 $ac-name-book，为孩子创作《姓名之书》。已有资料如下……

先阅读 [SKILL.md](SKILL.md)。只阅读参考HTML无需安装Python；朗读取决于设备的语音服务。

## 创作中的沟通与确认

技能会先整理已有资料，主动合并询问必要缺项；姓名原字、姓/名划分与读音、共读年龄段和正文简繁是创作基础。家庭记忆与命名经历可略过，不会为凑故事补造事实。

默认在三个节点交付具体版本供确认：正式写故事前的“已知信息＋创作思路”简报、排版前的完整文字稿、全书自查后的完整HTML。每次都说明可随时提出修改意见，包括已确认部分。新母题或重大视觉变化时可增加代表页确认，约定PDF/PNG出版时验收对应成套文件；可合并审阅，不逐页反复问。

已确认内容沿用，重大修改只补审影响范围；用户明确要求直接完成或改变节奏时遵从，并保留真实确认状态。确认机制由调用技能的助手执行，出版脚本不会自行进行用户对话，也不会把自动检查写成用户接受。细则见[协作规则](references/collaboration.md)。

## 有图版与无图版

创作简报阶段会提醒选择。两版共用文字、排版和阅读器：有图版显示封面和内页叙事图形；无图版保留相同封面，移除内页插图、生命线、意象线条及光点，原位置留白，不移动文字或改变分页。文化竖线、提示线、字帖和笔顺等功能图形保留。未决定时可先看同页对照。

新书计划必须指定 `art_mode: illustrated`（有图）或 `art_mode: cover_only`（无图），也可通过 `--art-mode` 传入；无图版无需生成内页插图。每版PDF/PNG由本版重新生成，下载名带版本后缀。详见[两种插图模式](references/art-modes.md)。

## 制作环境

Python 3.11或更高版本；建议新建虚拟环境：

```text
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux：source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/preflight.py --browser /absolute/path/to/chrome
```

另需Chrome或Chromium浏览器，以及PATH中的Poppler `pdftoppm`。浏览器通过命令参数指定，不依赖作者的安装位置。也可运行 `python -m playwright install chromium` 安装浏览器后，将其实际可执行路径传入。未内置Python、浏览器、Poppler或全量字体数据库。

## 生成与核验

完整操作见 [版式与字段](references/original-layout-tools.md)。新姓名需要先写完整文学稿、设计自己的母题和分页、提供核验过且允许分发的字体与笔画数据；不能批量替换参考案例姓名充当新书。

```text
python scripts/describe_layout.py
python scripts/compose_original.py book-plan.json --library assets/original-layouts --art-mode illustrated --font /path/to/serif.ttf --sans-font /path/to/sans.ttf --out new-project
python scripts/rebuild_original.py new-project --manuscript confirmed.md --out publication --browser /path/to/chrome
python scripts/check_original.py publication --browser /path/to/chrome --expected-name 姓名 --expected-pages 页数
```

生成Markdown、带同版下载附件的离线HTML、A5 PDF、A4骑马钉PDF和300dpi逐页PNG。技术检查不能代替文学、字源、插画和逐页视觉审校；用户确认应另行记录。

包内原例可从字段与版式重新生成，不依赖旧PDF或PNG：

```text
python scripts/compose_original.py assets/original-layouts/reference-plan.json --library assets/original-layouts --out reference-project
python scripts/rebuild_original.py reference-project --manuscript "examples/sun-shuyue/《姓名之书——孙书悦的名字故事》_内容-成品.md" --out reference-publication --browser /path/to/chrome
```

## 字体、授权与公开范围

作者阿昌已明确允许公开孙书悦成品中的信息。本包不含其他家庭资料或测试成品。代码及阅读器程序采用AGPL-3.0-only；自有说明、文学内容和原创美术采用CC BY 4.0，署名“阿昌”。第三方字体和笔画分别遵循其原许可，详见 [NOTICE](NOTICE.md) 与 `licenses/`；这些许可不扩大至第三方原著。

主线字体保留原成品的思源宋体Heavy字形。原成品中的华文宋体、微软雅黑和Georgia字体二进制已移除，优先调用读者设备已安装的对应字体，内嵌Noto及Tinos开源子集作为离线后备。没有原字体的设备上细部字形和换行可能不同；不承诺跨设备逐像素一致。使用原字体制作网页时，应另行取得适用授权，不能因本机已安装就打包分发。

技术依据与实际限制见 [验证状态](references/validation-status.md)。正式源码与安装包发布于上述GitHub仓库和v1.3.0 Release；资源许可、协作流程和实际验证范围随包提供。
