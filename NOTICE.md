# 许可与资源来源

Copyright © 2026 阿昌。v1.3.0，2026-12-02。

- `scripts/`、阅读器HTML/CSS/JavaScript程序：GNU Affero General Public License 3.0 only，全文见 `LICENSE`。分发修改版及提供网络程序服务时请遵循该许可的源码提供要求。
- `SKILL.md`、`references/`中的自有说明、原创文学正文及原创SVG美术：Creative Commons Attribution 4.0 International，全文见 `licenses/CC-BY-4.0.txt`。署名“阿昌｜《姓名之书》”，提供许可链接并说明修改。被引用的历史文献、第三方方法及资源仍属于各自权利人；本授权不覆盖其原著。
- 孙书悦案例公开范围：作者于2026-12-01明确表示“孙书悦成品里的信息都可以公开”。正式示例仅含该案例完整54页阅读器及独立内容稿；测试案例不随包分发。

## 字体

CSS字体家族别名不等于内嵌字体原名。所有内嵌字体均为子集，分发修改版内部名已改为 `AcNameBook…`，不使用原许可保留名称作为修改字体名。子集/改名是2026-12-01的分发修改；主线思源字形轮廓未重画。

| 用途 | 字体来源与修改 | 许可全文 |
| --- | --- | --- |
| 主线重宋体与“未”字补充 | 用户确认HTML中的Source Han Serif SC Heavy子集；仅内部改名，保留原字形与指标。[Adobe Source Han Serif](https://github.com/adobe-fonts/source-han-serif) | `licenses/SourceHanSerif-LICENSE.txt`，OFL 1.1 |
| 细宋体后备 | [Google Fonts Noto Serif SC](https://github.com/google/fonts/tree/main/ofl/notoserifsc)，固定400轴、子集、内部改名 | `licenses/NotoSerifSC-OFL.txt`，OFL 1.1 |
| 无衬线后备 | [Google Fonts Noto Sans SC](https://github.com/google/fonts/tree/main/ofl/notosanssc)，固定400轴、子集、内部改名 | `licenses/NotoSansSC-OFL.txt`，OFL 1.1 |
| 拉丁斜体后备 | [Tinos](https://github.com/googlefonts/tinos)，Italic子集、内部改名 | `licenses/Tinos-OFL.txt`，OFL 1.1 |

不分发STSong、Microsoft YaHei、Georgia的字体二进制。CSS的local引用只调用设备已有字体，缺失时使用上述开源后备。[Microsoft字体分发FAQ](https://learn.microsoft.com/en-us/typography/fonts/font-faq)说明了本机使用与网页字体分发的区别。

HTML自带相应资源许可全文，另存单文件时仍保留许可。生成新书如提供其他字体，应同时在 `config.license_texts` 放入实际字体许可及署名；不能沿用后备字体的许可去覆盖其他字体。

## 笔画、纹理与图形

参考案例逐笔SVG来自用户确认成品，数据来源链为Hanzi Writer Data / Make Me a Hanzi / 文鼎字形。保留现有路径，以Arphic Public License分发；全文见 `licenses/ARPHICPL.TXT`。[Hanzi Writer Data](https://github.com/chanind/hanzi-writer-data)不随包附带全库。新姓名需另行核验具体字的来源、许可与笔顺。

封皮纸纹为用户确认成品内嵌的PNG显示资源，保留用于完整呈现封面与封底；同一HTML中的重复数据已合并，它不是可移除的逐页导出PNG附件。线条及物件SVG随用户批准的成品保留。MQ及魏老师等方法只以项目自行归纳的规则和书目来源出现，不分发用户上传的方法原文资料包，不宣称拥有第三方原著版权。

## 外部运行依赖

本包仅列出依赖，没有捆绑其运行时或安装包。PyMuPDF使用其AGPL版本（也有商业授权），详见[官方许可](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright)。pypdf、fonttools、Playwright、lxml、Pillow、Brotli、Chrome/Chromium与Poppler分别遵循自身许可。安装依赖及分发合成应用时，应保留其适用的许可与源码义务。运行本程序生成的原创书籍内容不因此自动改为AGPL授权；其中第三方资源仍受各自许可约束。
