<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> 本頁由 AI 模型 Claude 根據[英文版 README](../README.md) 翻譯，尚未經母語人士校對。內容以英文版為準。如果你熟悉中文，可以[修正這份譯文](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml)。

[審查提取要求](../examples/pr-review/) · [試用互動式示範](https://davmunrey.github.io/anti-slop-index/#playground) · [重現範例或提供新案例](../examples/maintenance/#replay-a-business-rule)

這裡有一份精選索引，收錄能幫你避開千篇一律的 AI 產出的儲存庫；有一組從這些儲存庫提煉出的簡短技能；還有一個評分器，告訴你這些究竟有沒有用。

內容涵蓋寫作、技術文件、程式碼、介面設計、AI 代理打造介面時用的 UI 元件庫、應用程式上線、圖表、投影片、圖片、影片、AI 代理的回覆風格，以及量測或防範粗製濫造 AI 內容的工具。

## 索引

每個領域都有獨立的頁面（英文），列出每個條目、它的用途，以及我們的評價。評價可能是批評，知名專案即使得到這樣的評價也照樣收錄。

- [寫作](../index/writing.md)
- [技術文件](../index/docs.md)
- [程式碼](../index/code.md)
- [介面設計](../index/design.md)
- [UI 元件庫與設計系統](../index/ui-kits.md)
- [發布與上線](../index/shipping.md)
- [圖表與示意圖](../index/dataviz.md)
- [投影片](../index/slides.md)
- [圖片](../index/images.md)
- [影片與動態效果](../index/video.md)
- [AI 代理回覆風格](../index/chat-style.md)
- [量測](../index/measurement.md)
- [防禦](../index/defences.md)

[索引總覽](../index/README.md)說明如何閱讀條目，以及條目是怎麼挑選的。

## 使用技能

技能以英文撰寫。AI 代理以任何語言寫作時，都能依循這些技能。

| 技能 | 使用時機 |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | 撰寫或編輯給人閱讀的文字 |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | 撰寫、修改或審查程式碼 |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | 撰寫或審閱開發者文件 |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | 設計或建構網頁、應用程式畫面或元件 |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | 開發會有真實使用者使用的應用程式，或判斷它是否已經準備好 |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | 製作或審查圖表、示意圖 |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | 撰寫或製作簡報 |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | 在聊天或 AI 代理工作階段中回覆 |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | 為圖片生成模型撰寫提示詞、用程式碼繪製圖片，或審查生成的圖片 |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | 製作影片或動畫片，無論是用程式碼建構，還是用提示詞讓影片生成模型生成 |

每個技能都是一個不超過 800 個單字的 Markdown 檔案，旁邊註明了來源。這些技能把做法放在禁令之前：只給一份禁用模式清單時，模型只是換到它的下一個預設套路，所以每個技能都先講該怎麼做，最後以防止矯枉過正的檢查收尾。

在 Claude Code 中，以外掛形式安裝全部技能：

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

在其他 AI 代理中，把某個 `SKILL.md` 的內文貼到你的 AI 代理讀取的規則檔裡，並保留結尾的署名行。

技能是 AI 代理會照做的文字，所以安裝前先讀一遍，我們的也不例外。我們的技能不含任何指令，也沒有指向本儲存庫以外的連結。

## 為你的作品評分

```bash
python3 scorer/slop_score.py draft.md
```

評分器只需要 Python 3.9 或更新版本，不需要其他任何東西。它只計算表層模式：分數低不代表作品好，任何分數也無法說明文字是誰寫的。它有針對英文、西班牙文和另外 31 種語言的措辭規則。其他語言的文字只會套用在所有語言中都成立的檢查，例如把表情符號當成標題。為新語言制定規則需要兩份以該語言寫成的來源，你可以在[這個 issue](https://github.com/Davmunrey/anti-slop-index/issues/11) 中幫忙。

## 是否有效

我們在 Claude Sonnet 上對每個技能做了啟用與不啟用的對照，每個提示詞執行三次，並公開所有回覆。分數較低，代表模型遵循了技能。這並不代表讀者比較喜歡這樣的結果，目前也還沒有進行過人工盲測比較。閱讀回覆比看分數學到更多：沒有寫作技能時，只要提示詞沒給事實，模型就會自行編造；有了它，模型會留下明顯的空缺等人填寫。[評估頁面](../evals/README.md)（英文）列出了結果及其限制。

## 為什麼做索引，而不是全部合併成一份

規則集越長，就越難被嚴格遵循，成本也越高。各個來源彼此矛盾，很多內容是互相照抄的，授權條款也各不相同。因此，本專案連結到各個來源，並對每個來源給出評價；從多個獨立來源都認同的規則中，為每個領域提煉一個簡短技能；再量測這些技能帶來哪些改變。

閱讀工作由 Claude 代理在維護者的指導下完成，沒有複製或執行任何東西。[閱讀筆記](../research/)已經公開，評價有誤就算是 bug，你可以回報。

## 參與貢獻

歡迎以英文貢獻，具體做法請見 [CONTRIBUTING.md](../CONTRIBUTING.md)。對這份譯文的修正，歡迎以中文提交。

## 授權與署名

內容採用 [CC BY 4.0](../LICENSE) 授權，程式碼採用 [Apache 2.0](../LICENSE-CODE) 授權。兩者都要求署名。如果你複製、翻譯或改編這裡的任何內容，請在讀者看得到的地方附上下面這行署名，並照原文保留英文：

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

索引中的儲存庫屬於各自的作者，並沿用各自的授權條款。
