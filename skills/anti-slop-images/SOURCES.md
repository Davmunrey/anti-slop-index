# Sources for anti-slop-images

The skill is written in our own words. We read the projects below on 2026-12-09 and the two illustration guides on 2026-12-13. Each instruction draws on at least two independent sources. Jimmy-ai-studio/cinematic-image-prompt-skill adapts OSideMedia/higgsfield-ai-prompt-skill, so the two count once. The reading notes on both areas are in [research/thin-areas.md](../../research/thin-areas.md) and [research/other-media.md](../../research/other-media.md).

| Rules | Idea | Sources |
|---|---|---|
| 1 | Separate what must stay from what may change; a named style wins | threerocks/sweety-image-art-direction, qkgecn93/portrait-prompt-director-skill, wuyoscar/GPT-Image2-Skill, AgriciDaniel/banana-claude |
| 2 | Invent no brand, logo, label or number | yanliudesign/mono-color-skill, wuyoscar/GPT-Image2-Skill, threerocks/sweety-image-art-direction, second-line-labs/ai-slop-images |
| 3 | Each reference has a number and one role; a style reference lends technique, not subject | threerocks/sweety-image-art-direction, wuyoscar/GPT-Image2-Skill, qkgecn93/portrait-prompt-director-skill |
| 4 | Ask only what changes the picture; list the choices made for the user | qkgecn93/portrait-prompt-director-skill, threerocks/sweety-image-art-direction, second-line-labs/ai-slop-images, alexgreensh/anidoodle |
| 5 | Decisions instead of quality tags, praise and labels | Emily2040/nano-banana-image-skill, threerocks/sweety-image-art-direction, wuyoscar/GPT-Image2-Skill, OSideMedia/higgsfield-ai-prompt-skill, rakshazi/krea2-prompting |
| 6 | One key light, shadows that agree | threerocks/sweety-image-art-direction, second-line-labs/ai-slop-images, alexgreensh/anidoodle |
| 7 | Framing, height and distance | Emily2040/nano-banana-image-skill, wuyoscar/GPT-Image2-Skill, Jimmy-ai-studio/cinematic-image-prompt-skill |
| 8 | Material, wear and how each surface takes the light | threerocks/sweety-image-art-direction, wuyoscar/GPT-Image2-Skill, second-line-labs/ai-slop-images, ZD-AI-Lab/Tech-Article-Illustration-Master |
| 9 | One subject first; detail recedes; a real scene can stay full | yanliudesign/mono-color-skill, alexgreensh/anidoodle, qkgecn93/portrait-prompt-director-skill, threerocks/sweety-image-art-direction, wuyoscar/GPT-Image2-Skill |
| 10 | People: age, expression, gaze, hands, real skin; the template face | qkgecn93/portrait-prompt-director-skill, threerocks/sweety-image-art-direction, second-line-labs/ai-slop-images, Jimmy-ai-studio/cinematic-image-prompt-skill |
| 11 | Weight and contact | threerocks/sweety-image-art-direction, alexgreensh/anidoodle, second-line-labs/ai-slop-images |
| 12 | One style family, or say which leads | Emily2040/nano-banana-image-skill, threerocks/sweety-image-art-direction, wuyoscar/GPT-Image2-Skill, ZD-AI-Lab/Tech-Article-Illustration-Master |
| 13 | A few colours, each with a role | threerocks/sweety-image-art-direction, qkgecn93/portrait-prompt-director-skill, yanliudesign/mono-color-skill, second-line-labs/ai-slop-images |
| 14 | Negatives for this picture's risks; generic defects go to the check | threerocks/sweety-image-art-direction, wuyoscar/GPT-Image2-Skill, Jimmy-ai-studio/cinematic-image-prompt-skill, kiana-liang/universal-video-prompt-skill |
| 15 | Quote lettering exactly, check it, set real type when it fails | yanliudesign/mono-color-skill, second-line-labs/ai-slop-images, threerocks/sweety-image-art-direction, wuyoscar/GPT-Image2-Skill, AgriciDaniel/banana-claude |
| 16 | Read the prompt back: everything possible in one picture; length adds nothing | Jimmy-ai-studio/cinematic-image-prompt-skill, Emily2040/nano-banana-image-skill, wuyoscar/GPT-Image2-Skill |
| 17 | A style is marks, not a palette; even scatter reads as machine-made | alexgreensh/anidoodle, threerocks/sweety-image-art-direction, yanliudesign/mono-color-skill |
| Defaults to justify | Plastic surfaces and fake HDR; neon; the topic's stock metaphor; an unexplained colour cast; everything equally sharp | threerocks/sweety-image-art-direction, ZD-AI-Lab/Tech-Article-Illustration-Master, qkgecn93/portrait-prompt-director-skill, second-line-labs/ai-slop-images, yanliudesign/mono-color-skill, alexgreensh/anidoodle, Jimmy-ai-studio/cinematic-image-prompt-skill, AgriciDaniel/banana-claude |
| Drawing for a particular brief | Use local or event details and show what an action changes | [GOV.UK, Illustration principles](https://brand.design-system.service.gov.uk/illustration/illustration-principles/), [The Open University, Creating a brief for illustration](https://brand.open.ac.uk/designer-brand-guidelines/creating-a-brief-illustration.php) |
| 18 | Judge the image, not the prompt: facts, then craft, then verdict | AgriciDaniel/banana-claude, threerocks/sweety-image-art-direction, second-line-labs/ai-slop-images |
| 19 | Full-size crops and the size it will be seen | alexgreensh/anidoodle, yanliudesign/mono-color-skill, second-line-labs/ai-slop-images, threerocks/sweety-image-art-direction |
| 20 | A reviewer who did not write the prompt, for work that matters | AgriciDaniel/banana-claude, alexgreensh/anidoodle |
| 21 | Fix the cause; do not hide a defect under an effect | threerocks/sweety-image-art-direction, yanliudesign/mono-color-skill |
| 22 | One change per round; restate what stays; go back when a round is worse | threerocks/sweety-image-art-direction, OSideMedia/higgsfield-ai-prompt-skill, wuyoscar/GPT-Image2-Skill |

## Drawing for a particular brief

GOV.UK recommends recognisable local details and showing the steps of a process. The Open University asks the illustrator to choose a subject for the audience and the moment in the story. In our [December 10 examples](../../evals/results/2026-12-10-drawing-film-review/README.md) a change of instrument left the poster generic. Our [follow-up](../../evals/results/2026-12-13-specific-drawings/README.md) tests whether the main shape or layout still fits a different event when the lettering is covered. We devised this check.

## Where the sources disagree, and what we chose

| Topic | What the sources say, and what we chose |
|---|---|
| Lens numbers | higgsfield's linter suggests focal lengths, and wuyoscar writes "lens feel". Jimmy-ai-studio and sweety say not to write millimetres or gear. Rule 7 asks for framing, height and distance, which every source accepts. |
| Render flags | wuyoscar recommends an 8K render flag. Four sources drop resolution tags. We kept the majority. |
| Negatives | higgsfield adds one shared block of negatives to every prompt, ZD-AI-Lab a fixed tail, and portrait-prompt-director a list to attach always. sweety, wuyoscar and Jimmy-ai-studio keep negatives short and specific. We chose specific, because a long list crowds out the description. |
| Age | higgsfield fails any age label, because video services flag them. For images, portrait-prompt-director and sweety ask for a visible age, so rule 10 keeps it. |
| Background | Early drafts said "simple background". sweety, Jimmy-ai-studio and wuyoscar warn against emptying real scenes, so rule 9 says detail recedes instead. |
| Lettering | wuyoscar and portrait-prompt-director trust newer models to set quoted text. mono-color, ai-slop-images and sweety treat generated text as a draft. Rule 15 asks for a check either way. |
| Neon and colour grades | wuyoscar and higgsfield treat neon as an ordinary choice, and higgsfield recommends teal and orange. They stay in the list as defaults to justify, not bans. |
| Self-review | ai-slop-images lets the maker review its own image. banana-claude asks for an independent critic for work that matters, and rule 20 follows it for that case only. |

## Cut for lack of a second source

Changing at least four features from a template (mono-color only). Lens flare, oversharpening, glass panels and a gradient sky with a disc sun (one source each). Figures built from ellipses and capsules (anidoodle only). Not presenting a generated image as a photograph, and not claiming that someone else's image was generated (one source each).
