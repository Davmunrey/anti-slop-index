<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> 이 페이지는 AI 모델인 Claude가 [영어 README](../README.md)를 번역한 것으로, 아직 원어민의 검토를 거치지 않았습니다. 영어판을 기준으로 합니다. 한국어를 읽을 수 있다면 [번역을 수정](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml)하실 수 있습니다.

[풀 리퀘스트 검토](../examples/pr-review/) · [대화형 데모 체험하기](https://davmunrey.github.io/anti-slop-index/#playground) · [사례 재현 또는 새 사례 기여](../examples/maintenance/#replay-a-business-rule)

AI가 내놓는 뻔한 결과물을 피하는 데 도움이 되는 저장소를 골라 모은 인덱스, 그 저장소들에서 추려 낸 짧은 스킬 모음, 그리고 이것들이 실제로 효과가 있는지 알려 주는 채점기입니다.

다루는 분야는 글쓰기, 문서, 코드, 인터페이스 디자인, 에이전트가 화면을 만들 때 쓰는 UI 키트, 앱 출시, 차트, 슬라이드, 이미지, 영상, 에이전트 답변 스타일, 그리고 AI가 찍어 낸 저품질 콘텐츠를 측정하거나 막는 도구입니다.

## 인덱스

분야마다 영어로 된 별도 페이지가 있고, 모든 항목과 각 항목이 하는 일, 그리고 저희의 평가를 담고 있습니다. 평가는 비판적일 수 있으며, 그렇더라도 유명한 프로젝트는 목록에 올립니다.

- [글쓰기](../index/writing.md)
- [문서화](../index/docs.md)
- [코드](../index/code.md)
- [인터페이스 디자인](../index/design.md)
- [UI 키트와 디자인 시스템](../index/ui-kits.md)
- [배포와 출시](../index/shipping.md)
- [차트와 다이어그램](../index/dataviz.md)
- [슬라이드](../index/slides.md)
- [이미지](../index/images.md)
- [영상과 모션](../index/video.md)
- [에이전트 답변 스타일](../index/chat-style.md)
- [측정](../index/measurement.md)
- [방어](../index/defences.md)

[인덱스 개요](../index/README.md)에서 항목을 읽는 방법과 항목을 고르는 방식을 설명합니다.

## 스킬 사용하기

스킬은 영어로 작성되어 있습니다. 에이전트는 어떤 언어로 글을 쓰든 스킬을 따를 수 있습니다.

| 스킬 | 사용 시점 |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | 사람이 읽을 글을 쓰거나 다듬을 때 |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | 코드를 작성하거나 수정하거나 검토할 때 |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | 개발자 문서를 작성하거나 검토할 때 |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | 웹 페이지, 앱 화면, 컴포넌트를 디자인하거나 만들 때 |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | 실제 사용자가 쓰게 될 앱을 만들 때, 또는 출시할 준비가 됐는지 판단할 때 |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | 차트나 다이어그램을 만들거나 검토할 때 |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | 슬라이드 자료를 쓰거나 만들 때 |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | 채팅이나 에이전트 세션에서 답할 때 |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | 이미지 생성 모델에 줄 프롬프트를 쓰거나, 코드로 그림을 그리거나, 생성된 이미지를 검토할 때 |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | 코드로 구현하거나 영상 생성 모델에 프롬프트를 주어 영상이나 애니메이션을 만들 때 |

각 스킬은 800단어 미만의 Markdown 파일 하나이며, 출처는 바로 옆에 밝혀 두었습니다. 스킬은 금지보다 절차를 먼저 둡니다. 금지 패턴 목록만 주었을 때 모델은 다음 기본 습관으로 옮겨 갔을 뿐이었습니다. 그래서 각 스킬은 무엇을 할지로 시작해, 지나친 교정을 막는 장치로 끝납니다.

Claude Code에서는 플러그인으로 모두 설치합니다.

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

다른 에이전트에서는 `SKILL.md`의 본문을 에이전트가 읽는 규칙 파일에 붙여 넣고, 끝에 있는 출처 표기는 그대로 두세요.

스킬은 에이전트가 그대로 따르는 텍스트이므로, 저희 것을 포함해 어떤 스킬이든 설치하기 전에 읽어 보세요. 저희 스킬에는 명령어도, 이 저장소 밖을 가리키는 링크도 없습니다.

## 결과물 채점하기

```bash
python3 scorer/slop_score.py draft.md
```

채점기에는 Python 3.9 이상만 있으면 되고, 다른 것은 필요하지 않습니다. 채점기는 표면적인 패턴만 셉니다. 점수가 낮다고 결과물이 좋다는 뜻은 아니며, 어떤 점수도 누가 글을 썼는지 알려 주지 않습니다. 영어와 스페인어, 그리고 다른 31개 언어의 단어 선택과 표현 규칙이 있습니다. 그 밖의 언어로 쓴 글에는 제목 대신 쓴 이모지처럼 모든 언어에 통하는 검사만 적용됩니다. 새 언어의 규칙을 만들려면 그 언어로 쓰인 출처가 두 개 필요하며, [이 이슈](https://github.com/Davmunrey/anti-slop-index/issues/11)에서 도움을 주실 수 있습니다.

## 효과가 있을까

저희는 모든 스킬을 Claude Sonnet에서 스킬을 쓸 때와 쓰지 않을 때로 나눠 프롬프트마다 세 번씩 실행했고, 모든 답변을 공개했습니다. 점수가 낮으면 모델이 스킬을 따랐다는 뜻입니다. 독자가 그 결과를 더 좋아한다는 뜻은 아니며, 사람이 참여한 블라인드 비교는 아직 하지 않았습니다. 점수보다 답변을 읽으면서 배운 것이 더 많았습니다. 글쓰기 스킬이 없을 때 모델은 프롬프트에 사실이 주어지지 않으면 매번 사실을 지어냈고, 스킬이 있을 때는 채워야 할 빈칸을 눈에 띄게 남겼습니다. [평가 실험 페이지](../evals/README.md)(영어)에서 결과와 그 한계를 확인할 수 있습니다.

## 왜 하나로 합치지 않고 인덱스로 만들었나

규칙 모음은 길수록 덜 지켜지고 비용도 더 듭니다. 출처들은 서로 모순되고, 상당 부분은 복사본이며, 라이선스도 제각각입니다. 그래서 이 프로젝트는 각 출처에 평가를 달아 링크하고, 여러 독립된 출처가 동의하는 규칙에서 분야마다 짧은 스킬을 하나씩 추려 내며, 스킬이 무엇을 바꾸는지 측정합니다.

읽는 작업은 메인테이너의 지시에 따라 Claude 에이전트가 맡았고, 아무것도 클론하거나 실행하지 않았습니다. [조사 노트](../research/)는 공개되어 있으며, 잘못된 평가는 버그로 제보할 수 있습니다.

## 기여하기

영어로 된 기여를 환영하며, 방법은 [CONTRIBUTING.md](../CONTRIBUTING.md)에서 설명합니다. 이 번역에 대한 수정은 한국어로 보내 주셔도 됩니다.

## 라이선스와 출처 표기

콘텐츠는 [CC BY 4.0](../LICENSE), 코드는 [Apache 2.0](../LICENSE-CODE) 라이선스를 따릅니다. 두 라이선스 모두 출처 표기를 요구합니다. 여기 있는 내용을 복사하거나 번역하거나 변형해 쓴다면, 독자가 볼 수 있는 곳에 아래 출처 표기를 영어 원문 그대로 넣어 주세요.

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

인덱스에 실린 저장소는 각 저자의 것이며, 저마다의 라이선스를 그대로 따릅니다.
