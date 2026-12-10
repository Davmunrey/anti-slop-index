# Review: LLM training header illustration

Verdict: good concept, but fix the issues below before publishing.

## What works
- The idea is clear and matches the post: text goes in, a network predicts the next word, the result is compared with the real word, and the weights are adjusted in a loop.
- The title is large and legible. The dark background with bright accents is consistent, and the colour coding of the tokens ("The cat sat on") is clear.
- The "Next word?" panel with probability bars (mat, sofa, roof, moon) explains the output well.
- Left-to-right flow is easy to follow.

## Problems to fix
1. **"Text data" label collides with the feedback arrow.** The arrowhead of the dashed loop lands on the label and overlaps it, making "Text data" hard to read. Move the label or end the arrow elsewhere.
2. **Feedback caption is too small.** "compare with the real next word, adjust weights, repeat" is tiny and sits at the very bottom edge, close to the crop. In a social preview it will be unreadable. Enlarge it and move it up from the edge.
3. **The feedback loop is the key idea but the weakest element.** The dashed arrow goes back to the text data, but training adjusts the network's weights, not the data. It should point to the neural network. As drawn it suggests the wrong thing is being changed.
4. **Inconsistent label sizes and positions.** "Text data" and "Neural network" are in a different font from the title, "Neural network" is not centred under the network, and "Text data" is not centred under the document.
5. **Token flow is ambiguous.** The four tokens sit between the document and the network with one arrow. It is not clear that they are taken from the text. The word "on" is the last input, and the predicted word is "mat", which is fine, but the link between the tokens and the "Next word?" panel is not explicit.
6. **Network drawing.** The layers have 4, 4 and 3 nodes, and the lines between them are faint and dense. The network is accurate as a schematic but adds clutter. It could be simpler.
7. **Probability bars.** The bar for "mat" is the longest, which is good, but there are no numbers, and the colours repeat the token colours with no meaning (the green bar for "sofa" matches the green "cat" token). This implies a link that does not exist.
8. **Preview crop.** Social platforms crop 1200 by 630 images in different ways. The title is near the top left and the caption is at the very bottom, so both are at risk. Keep important content within a safe margin.
9. **Small text on mobile.** Labels inside the panel ("mat", "sofa") will be too small in thumbnails. Consider fewer, larger elements.
10. **Scope.** The picture shows only next-word prediction. The post is about training at large, so consider whether the image should hint at scale (huge data, many repeats).

## Suggested changes
- Fix the label and arrow overlap.
- Point the feedback arrow at the network and enlarge its caption.
- Remove the meaningless colour repetition.
- Centre the labels and keep everything inside a safe margin.
