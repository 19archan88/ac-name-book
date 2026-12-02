# 原版版式与内容字段

正式版式路径为assets/original-layouts及compose_original.py、rebuild_original.py。早期简化模板已移出技能包，保存在项目的开发旧版归档。共享字体与拼版函数位于scripts/publication_core.py。

创作沟通按[协作规则](collaboration.md)执行；先确认简报与完整文字稿，再正式批量排版。下列CLI只做装配与检查，不执行用户确认，技术回归也不需要虚构家长确认。

## 如何选择与填写版式

```text
python scripts/describe_layout.py
python scripts/describe_layout.py layout-13
```

先看索引，再按需要查看一页的字段。layout-01是封面，02—05为卷首叙事，06是来部题，13、27、33是字词学习，14、28、34是活动，23是家庭记忆填写，48是逐笔书写，50—52是纯空白，53是尾声，54是封底。其他编号保留原案例的对应版式变化。

版式不是固定书页序列。同一版式可重复用于不同物理页，程序会为页面、SVG渐变和图形引用分配独立标识。原来的逐页CSS作用于data-layout，并保留原选择器优先级；不因重复使用页面而发生图形串色或样式串页。

每个字段给出原页面位置context、text或attribute类型，以及reference_value。参考值用于理解含义，不是新书默认内容。新书必须显式提供该版式的全部字段，包括需要为空的英文名、家长记忆和辅助标签；缺字段会失败，不暗中补用孙书悦资料。

fields的f编号是机器字段；写作应先完成自己的故事，再把文字安排进合适的版式与位置。不要为了填满原案例字段编造经历；可选字段明确填空，较长内容增加页面。正文、成人旁白与图形说明依context辨认，并与metadata.narration核对。

## 有图与无图模式

新计划顶层明确art_mode=illustrated或cover_only，或传--art-mode；未选择时程序报错。见art-modes.md。无图版内页语义content无需illustration，已有内页插图参数不执行；封面保留，学习与提示SVG不移除。page_role可为cover/interior/back_cover，只有第一页可设cover。

两模式从相同页面计划输出，文件名后缀区分，分别出版。可用 `python scripts/check_art_pair.py project-illustrated project-cover-only --browser /path/to/chrome --out pair-check` 验证全部页面非插图文字几何、旁白、外壳及手机/打印排版相同。原例未指定模式的历史复现仍沿用专用几何校准，显式双模式共用浏览器出版路径，不强套旧插图绘制树。

## 页面计划

完整参考计划位于assets/original-layouts/reference-plan.json。该文件包含原案例的54页和1,004个明确内容字段，用于回归，不作为新家庭的隐含输入。

新计划顶层包含id、title、lang、art_mode、reference_case=false、config和pages。config包含chapter_names、unit_labels、files、name、storage_key和png_prefix。每页指定layout、独立id、fields以及metadata。metadata必须明确给出label、chapter、source、narration、blank、adult、toc_group，实际页码由程序生成。

```text
python scripts/compose_original.py book-plan.json --library assets/original-layouts --font /path/to/verified-serif.ttf --sans-font /path/to/verified-sans.ttf --out new-project
python scripts/rebuild_original.py new-project --manuscript confirmed.md --out publication --browser /path/to/chrome
python scripts/check_original.py publication --browser /path/to/chrome --expected-name 姓名 --expected-pages 页数
```

新书必须给出字体，程序检查全部字段字形覆盖并嵌入子集，避免只含原例字符的字体导致新姓名缺字。用实际可交付的字体，不依赖本机能显示就假定别处也可显示。正式候选要分别嵌入与成品相符的主线和辅助字体，实际效果以product-standard.md为准。只给单字体可做技术草稿，不能通过正式字体审校；visual_match初始unreviewed，必须逐页检查。缺字回退通过可重复的--fallback-font显式给出，按字符覆盖先后嵌入，记录各字体指纹；不偷偷调用系统字体代替。

页眉、页脚和总页数由计划页数生成。纯空白使用纯空白版式，不添加正文。新的中文姓名内容与繁体显示分别核实，不能从参考计划做无差别批量替换。

## 母题与书写

每页可提供motif（SVG路径d值）改变母题线条；插图物件仍属于具体版式，应根据新母题编辑对应图形或新增版式，不能把原图形误当普适字源。当前版式库保留原图形，不自动根据姓名画新图。

新书使用layout-48时必须提供tracing_words，每项含char、pinyin、strokes和source。禁止只更改字标签而继续使用孙书悦的笔画。支持1—4个字、每字1—32条有来源的笔画路径，按12列分行；复杂或多字导致过载时拆成多页。实际笔顺与路径必须另行核实，程序只负责装配，不能把通过路径格式校验等同于字源正确。

## 新书语义内容模式

语义content仅负责部件装配，不能代替正式页设计和原例对照。title（可省略，不留空标题槽）、eyebrow、paragraphs组织正文；format=chapter及chapter、slogan组织部题；glyph含char、traditional、pinyin；memory、rows（二列表格）、activities、question、writing_prompts、culture_blocks及reading_tips按需使用。kind=culture或audience=adult表示实质文化页，其内容参与朗读。culture_blocks为有阅读价值的主体语义块，reading_tips为页底操作提示并排除朗读；不再接受混合身份的notes，编辑说明留在书外。正文自动生成metadata.narration。需要保留精确原版位置时仍可显式填写全部fields；两种模式不可在同一页混写。

content会替换整个正文区域，不保留原家庭文字。illustration=[]删除原插图；illustration数组可提供path、circle、rect、line及经过校验的坐标、颜色。新母题须明确提供自己的图形，不能仅换姓名沿用原例意象。config.about提供实际考据和作者说明的二列文本，config.license_texts可嵌入资源许可全文。

逐笔页另有四线拼音格、范字、逐笔递进和空格；字体覆盖检查包含实际渲染文字。出版前检查段落覆盖、正文与页脚重叠；溢出时拆页，程序会拒绝继续导出。

## 出版依赖与校准范围

Python依赖playwright、PyMuPDF、pypdf、lxml、fonttools、Pillow；另需可执行Chrome和PATH中的Poppler pdftoppm。字体由调用者明确提供；不把开发机器的字体路径当运行要求。PNG统一用Poppler以300dpi从新A5 PDF生成，ZIP使用存储模式以支持阅读器单页下载。

reference_case仅用于包内54页确认原例。该模式采用export-geometry.json校准Chrome导出的外层几何，保留正文、字体和图形矢量，不使用旧PDF页面或旧PNG替换输出。新书的图形层数与内容会变化，直接使用自身排版结果，不强套原例的PDF内部结构。

## 已验证与仍需判断的部分

精简前历史复现记录：原例54页A5在PyMuPDF的300dpi渲染下全页像素和文字一致；A4全部28面在72dpi全页像素和文字一致。Poppler导出的PNG与原包43页字节一致，其余11页仍存在极少像素差异，尚不声称全格式逐像素通过。

技术样张不能证明文学与视觉迁移能力。真实语音、多设备实机及真实家庭审读需单独记录；简繁和罕见字按具体书稿核对。


## 新书插画的独立定位

illustration可为数组，也可为对象：objects是校验后的path/circle/rect/line/text；text含text与x/y，用于字形回声而非古文字证据。object_offset和thread_offset为两个有限数值，object_scale是大于0且不超过4的整体倍率；thread含d及可选pulse坐标，保留系列三色线。图形与其线可分别安排，但必须检查实际关系。

新绘图使用semantic-art独立容器，避免被孙书悦某页的避字偏移自动推到纸外；容器规则只作用于新图，不改变原例。数值通过不代表构图通过。学习表格、文化块和手写框还需目视检查；不能靠白底挡住线或把插画画进实际书写区。

测试案例保存在包外，不作为正式参考示例分发。

纯空白页出版时额外核对浏览器画布残留。程序仅对metadata明确blank、正文无文字/图像/表格且PDF无文字/注释的页面清空印刷绘制，保证印刷不残留细纸色边；数字暖纸底不变。不能将该操作用于家庭填写或学习练习页。

reference_case保持已确认原例的专用几何，不执行新书空白画布清理，以免改变参考附件本身的边缘。新书的无装饰印刷空白单独验证。动态字帖标签沿用原例的左侧字、右侧淡色笔画数，拼音只放四线格中，不把整条标签加粗或重复拼音。
