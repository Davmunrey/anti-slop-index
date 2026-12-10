# Review: LLM training header

Verdict: do not publish yet. The idea is clear and the diagram is largely sound, but there is one visible collision, one wrong-direction arrow and small text that will not survive the share preview.

## Facts that must hold

- Title text "How large language models are trained" is spelled correctly. Size 1200 by 630 matches the brief.
- The labels "Text data", "Neural network", "Next word?", the tokens "The cat sat on", the candidates "mat, sofa, roof, moon" and the caption "compare with the real next word, adjust weights, repeat" are all spelled correctly.
- The data is consistent: the sentence "The cat sat on" leads to the candidates, with "mat" given the longest bar and "moon" the shortest, which is a sensible picture of next-word prediction.

## Must fix

1. The "Text data" label collides with the feedback arrow. The arrowhead lands on the word "data" and the dashed line crosses it, so the label is partly covered. Move the label away from the arrow's end, or end the arrow at the edge of the document box.
2. The caption "compare with the real next word, adjust weights, repeat" is tiny, thin and sits at the very bottom edge, about 14 px from the bottom, with the dashed curve running through the same band. In a shared preview, which is often under 500 px wide, it will be unreadable. It is the step that actually explains training, so it deserves a larger size and more room.
3. The feedback loop returns to the text data. In training, the error adjusts the network's weights, not the data. As drawn, the arrow runs from "Next word?" back to the document, which suggests the model rewrites its input. Point it to the neural network, and keep the caption "adjust weights".

## Should fix

- The three sizes of label ("Text data", "Neural network", the caption) have no clear logic. "Text data" and "Neural network" are pale lavender on dark with fairly low contrast, and both are small beside the title. Raise their size and brightness.
- The two big blue arrows between stages are the same blunt triangle as default shapes, and they are not aligned with the stage centres: the first sits level with the tokens, the second with the middle of the network, so the flow reads loosely.
- The tokens "The cat sat on" are four different colours (yellow, green, pink, blue) with no stated meaning. The same four colours return in the output bars, which suggests a link, but only "mat" and "sofa" match the output side, and the key is never given. Either use colour to carry a meaning or use one colour.
- The network has three layers of purple, blue and yellow nodes and many crossing lines. It is a generic stock picture of a neural network, which is the topic's usual metaphor. It is acceptable for this subject, but it is the same weight as everything else, so no single element is reached first. Make the loop or the network the focal point and let the document recede.
- The left document box and the right "Next word?" box have the same border, fill and size, which flattens the story of input versus output.

## Craft notes

- The title is large, white and clean. Good contrast and a good left alignment. It will hold at thumbnail size.
- Dark navy to purple gradient, with yellow, mint, pink, lavender and blue accents. That is five accent hues with weak roles. Cut it to two or three.
- Most of the content sits between 70 and 1140 px. The left margin is 70 px but the right box ends near 1140, so the layout is slightly left heavy.
- Nothing is cropped, nothing floats without support, and the lines are consistent in weight.

## Do next

Fix the label and arrow collision, redirect the feedback arrow to the network, enlarge the caption and labels, reduce colour, then check at 600 by 315 as the share preview will show it.
