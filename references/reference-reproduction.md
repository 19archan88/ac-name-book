# 原成品复现与通用化

正式基准是examples/sun-shuyue中的完整内容稿与全54页轻量参考HTML。轻量HTML已移除四份导出附件，并完成可分发字体处理；不再与历史原文件逐字节相同。早期简化reader.html与publish.py已移出技能包；当前只保留原版外观生成路径。

## 历史原件的无损提取

以下提取迁移路线只适用于用户另行提供的、带四份附件的原始完整HTML；包内轻量参考不能通过这条路线恢复已移除附件。一般创作和回归直接使用已打包版式库与字段计划，见README。

```text
python scripts/extract_reference.py 原成品.html --out extracted-case
python scripts/build_reference.py extracted-case --out rebuilt.html
```

提取结果包括shell.html、pages.json、reference.json和四份解码后的出版附件。pages.json逐页保留完整页面HTML和BOOK_DATA，外壳保留字体、样式与阅读器行为。重建程序只读取这些拆分文件，不读取原HTML。

当前阶段要求重建文件的SHA256与确认原件相同。若页面或元数据修改导致不同，程序拒绝发布，避免把新正文与旧PDF、PNG、Markdown混合。编辑后的成套输出使用下文rebuild_original.py重建附件。

这一步只证明提取和重组没有丢失信息。shell仍含原案例的固定姓名、页码、文件名和多轮样式；pages也仍保留原版页面HTML。它还不是可直接用于其他姓名的正式模板。

## 通用化的完成条件

案例常量应拆成书籍数据、角色化内容块、逐页图形布局参数和出版配置；本包以字段版式库、页面计划和出版程序落实，使用方法见original-layout-tools.md。保持原样例的输出效果作为回归约束；不同姓名按叙事需要改变内容和页数。

原样例验收同时覆盖页面、阅读器和附件。不能以复制示例输出、文件哈希往返一致或单一姓名测试，宣称通用Skill完成。


## 原版阅读器参数化

在已提取项目上运行：

```text
python scripts/prepare_reader.py extracted-case
python scripts/build_reader.py extracted-case --out reader.html
```

prepare_reader.py是孙书悦原版的一次迁移工具，仅运行于未改动的提取项目。生成reader-shell.html、reader-pages.json、reader-config.json与reader-guard.json。reader-shell保留原阅读器界面与页面样式；总页数及连续章节范围依据BOOK_DATA生成。目录分组显式保存在每页toc_group中，替代固定50—53页判断；封底按封底分组处理。

配置包含章节名、文学单元标题、续读键、附件文件名、单页PNG前缀及A4面数。A4面数当前仍来自已核验附件配置，不从界面猜算。build_reader校验正文、旁白与附件未变，才允许组装。调整正文会触发版本保护，须改走rebuild_original.py重建附件。

这一步保留原页面HTML，仅完成迁移。正式新书使用compose_original.py的明确字段或语义内容，另做写作、母题、分页与审校；不能仅替换姓名。


## 原版附件重建

```text
python scripts/rebuild_original.py extracted-case --manuscript confirmed.md --out new-publication --browser /path/to/chrome
```

使用reader-shell.html、reader-pages.json、reader-config.json以及明确提供的完整Markdown稿。程序核对所有原版页面p段落在稿中存在，然后从相同原版HTML打印A5，按封底保留在外侧的规则重建A4，以300dpi重建全部PNG及存储模式ZIP，最后封装四份新附件。旧PDF与PNG不参与新附件生成。manuscript.md复制自所提供的确认稿；目前不会从页面HTML自动恢复其全部Markdown结构。

修改内容时必须同步页面HTML、BOOK_DATA朗读与确认Markdown。段落覆盖检查能拦截明显的稿件遗漏，但不证明全部角色、标题或朗读语义自动一致；仍需人工编辑核对。输入页码必须连续，打印页数必须等于数据页数。完整视觉、字体覆盖与溢出仍须逐页验收。

## 当前验证结果与导出校准

当前正式生成路径是compose_original.py → rebuild_original.py → check_original.py；提取与无损重建仅承担原件保护和迁移。完整字段计划和语义内容块的用法见original-layout-tools.md。

精简前历史复现记录：原例54页A5在PyMuPDF的300dpi渲染下文字、像素一致；A4全部28面在72dpi文字、像素一致。PNG改用Poppler后43页字节一致，11页仍有极少像素差异，严格图片验收仍未完成。不能用原例PDF内部一致代替不同渲染器的PNG验证。

原例专用export-geometry.json仅记录设备变换、背景、裁切、画布及渐变数值几何。它修复当前Chrome与参考出版环境的边框占位、最外缘与页尺寸差异，保留新生成的文字和矢量图形，不导入旧页面图像。校准对意外PDF结构严格报错；新名字内容可能改变图层结构，因此不采用原例专用的内部结构匹配。

## 同步编辑

```text
python scripts/edit_original.py extracted-case --manuscript confirmed.md --edits edits.json --out edited-case
python scripts/rebuild_original.py edited-case --manuscript edited-case/manuscript.md --out publication --browser /path/to/chrome
```

edits.json为数组，每项指定page（从1开始）、old、new，默认匹配一次；可明确指定count、manuscript_count、narration_count。纯操作提示不进入朗读时narration_count设0。仅支持现有连续文字的明确替换，不支持跨br边界匹配或自动改写页面结构。

原文件不改动，输出项目不携带旧附件，必须重建。新文字若涉及未嵌入字形、段落变长或知识变化，仍需核查字体、排版与来源；同步文本不等于这些问题自动解决。
