# 为什么选择 GPL-3.0-only

本项目希望允许商业复用，同时要求分发受许可约束的修改版或衍生程序时提供对应源码。因此自有代码选择 **GPL-3.0-only**，完整文本见 [LICENSE](../LICENSE)。`only` 表示版本 3，不自动授权未来版本。

| 选择 | 商用 | 分发修改版时的主要区别 |
|---|---|---|
| MIT / Apache-2.0 | 允许 | 一般可以闭源分发，但须保留要求的许可、声明等 |
| GPL-3.0-only（本项目） | 允许 | 对 GPL 覆盖的整体按 GPL 分发，并履行对应源码等义务 |
| AGPL-3.0 | 允许 | 在 GPL 式要求之外，对修改版通过网络供用户交互也有提供源码的要求 |
| 自定义非商用条款 | 限制 | 限制用途，不符合通常的开源定义，也不能等同于“必须开放衍生源码” |

GPL 不禁止收费。可以收费销售和提供服务，但不能剥夺接收者获得相应源码、修改与再分发等 GPL 权利。内部修改不要求向全世界公开；普通 GPL 不自动具备 AGPL 的网络交互要求。仅仅调用程序或生成工程文件，不意味着所有用户音频和输出自动成为 GPL。什么构成受覆盖的衍生程序，需要结合实际集成方式判断。

依据：[GNU GPL v3 正文](https://www.gnu.org/licenses/gpl-3.0.en.html)、[GNU GPL FAQ](https://www.gnu.org/licenses/gpl-faq.html)、[AGPL v3 第 13 节](https://www.gnu.org/licenses/agpl-3.0.en.html#section13)、[OSI 开源定义](https://opensource.org/osd)。实际义务以许可文本为准。

## 第三方材料单独保留

Apache-2.0 的 UtaFormatix 模板保留原许可和署名；Apache 官方确认其与 GPLv3 兼容，不能因此删除上游声明。[Apache 兼容性说明](https://www.apache.org/licenses/GPL-compatibility.html)。MIT 和 MulanPSL-2.0 组件也保留其适用文本，详见[第三方声明](../THIRD_PARTY_NOTICES.md)。

**最影响当前完整工作流使用范围的是 GAME 权重的 CC BY-NC-SA 4.0 非商业条件。** GAME 的 MIT 代码许可不是权重许可。让用户自己下载不能消除限制；主项目允许商业复用的声明只涵盖自己有权授权的代码。默认模型及限制见[模型说明](../MODEL_TERMS.md)。

首版不含示例歌曲、歌词、模型或用户输出。未来增加示例前必须取得相应再分发权，不能仅凭“只用于演示”认定可以公开。
