<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> 本页由 AI 模型 Claude 根据[英文 README](../README.md) 翻译，尚未经过母语者审校。内容以英文版为准。如果你熟悉中文，可以[修正这份译文](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml)。

[审查拉取请求](../examples/pr-review/) · [试用交互式演示](https://davmunrey.github.io/anti-slop-index/#playground) · [复现示例或提交新案例](../examples/maintenance/#replay-a-business-rule)

这里有一份精选索引，收录能帮你避开千篇一律的 AI 输出的仓库；有一组从这些仓库中提炼出的简短技能；还有一个评分器，告诉你这些究竟有没有用。

内容涵盖写作、文档、代码、界面设计、智能体搭建界面时用的 UI 组件库、应用上线、图表、幻灯片、图像、视频、智能体的回复风格，以及度量或抵御 AI 垃圾内容的工具。

## 索引

每个领域都有单独的页面（英文），列出每个条目、它的用途和我们的评价。评价可能是批评性的，知名项目即使得到这样的评价也照样收录。

- [写作](../index/writing.md)
- [文档](../index/docs.md)
- [代码](../index/code.md)
- [界面设计](../index/design.md)
- [UI 组件库与设计系统](../index/ui-kits.md)
- [发布与上线](../index/shipping.md)
- [图表与示意图](../index/dataviz.md)
- [幻灯片](../index/slides.md)
- [图像](../index/images.md)
- [视频与动效](../index/video.md)
- [智能体回复风格](../index/chat-style.md)
- [度量](../index/measurement.md)
- [防御](../index/defences.md)

[索引概览](../index/README.md)说明了如何阅读条目，以及条目是怎样挑选的。

## 使用技能

技能用英文撰写。智能体用任何语言写作时都能遵循它们。

| 技能 | 何时使用 |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | 撰写或编辑给人阅读的文字 |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | 编写、修改或审查代码 |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | 编写或审阅开发者文档 |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | 设计或搭建网页、应用界面或组件 |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | 开发会有真实用户使用的应用，或判断它是否已经就绪 |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | 制作或审查图表、示意图 |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | 撰写或制作幻灯片 |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | 在聊天或智能体会话中回复 |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | 为图像生成模型编写提示词、用代码绘制图像，或审查生成的图像 |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | 制作视频或动画片，无论是用代码搭建，还是用提示词让视频生成模型生成 |

每个技能都是一个不超过 800 个单词的 Markdown 文件，旁边注明了来源。这些技能把做法放在禁令之前：只给一份禁用模式清单时，模型只是换到了它的下一个默认套路，所以每个技能都先讲该怎么做，最后以防止矫枉过正的检查收尾。

在 Claude Code 中，以插件形式安装全部技能：

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

在其他智能体中，把某个 `SKILL.md` 的正文粘贴到你的智能体读取的规则文件里，并保留末尾的署名行。

技能是智能体会照做的文本，所以安装前先读一遍，我们的也不例外。我们的技能不含任何命令，也没有指向本仓库以外的链接。

## 给你的作品打分

```bash
python3 scorer/slop_score.py draft.md
```

评分器只需要 Python 3.9 或更高版本，别无其他依赖。它只统计表层模式：分数低不代表作品好，任何分数也说明不了文本是谁写的。它有针对英文、西班牙语和另外 31 种语言的措辞规则。其他语言的文字只会接受在所有语言里都成立的检查，例如用表情符号当标题。为新语言制定规则需要两份用该语言写成的来源，你可以在[这个议题](https://github.com/Davmunrey/anti-slop-index/issues/11)里帮忙。

## 是否有效

我们在 Claude Sonnet 上对每个技能做了启用与不启用的对照，每个提示词运行三次，并公开了全部回复。分数更低，说明模型遵循了技能。这并不说明读者更喜欢这样的结果，目前也还没有做过人工盲测对比。读回复比看分数收获更多：没有写作技能时，只要提示词没给事实，模型就会自己编造；有了它，模型会留下明显的空缺等人填写。[评测页面](../evals/README.md)（英文）给出了结果及其局限。

## 为什么做索引，而不是全部合并成一份

规则集越长，就越难被严格遵循，成本也越高。各个来源互相矛盾，很多内容是彼此照搬的，许可证也各不相同。因此，本项目链接到各个来源，并对每个来源给出评价；从多个独立来源都认同的规则中，为每个领域提炼一个简短技能；再衡量这些技能带来了哪些改变。

阅读工作由 Claude 智能体在维护者的指导下完成，没有克隆或运行任何东西。[阅读笔记](../research/)已经公开，错误的评价算作 bug，你可以提交报告。

## 参与贡献

欢迎用英文贡献，具体做法见 [CONTRIBUTING.md](../CONTRIBUTING.md)。对这份译文的修正，欢迎用中文提交。

## 许可与署名

内容采用 [CC BY 4.0](../LICENSE) 许可，代码采用 [Apache 2.0](../LICENSE-CODE) 许可。两者都要求署名。如果你复制、翻译或改编这里的任何内容，请在读者看得到的地方附上下面这行署名，并按原文保留英文：

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

索引中的仓库归各自的作者所有，沿用各自的许可证。
