# Review: LLM training header illustration

Verdict: good concept, but fix the label and arrow problems before publishing.

## What works
- The flow is clear and reads left to right: text data, tokens, neural network, next-word prediction, with a loop back for training.
- The "Next word?" panel with bars for mat, sofa, roof and moon explains the idea well and is easy to grasp.
- Consistent dark palette, with colour used purposefully. The token colours link to the bars.
- The title is large, bold and legible, and works as a thumbnail headline.

## Issues to fix
1. **"Text data" label collides with the loop arrow.** The arrowhead lands on top of the label and overlaps the word "data", making it hard to read. Move the label or end the arrow at the document's edge.
2. **Arrow does not connect cleanly.** The dashed feedback line starts below the output panel and ends at the text box with an awkward angle. The loop is hard to follow, and it is not clear that it points to the network weights. It would be more accurate for the feedback to point at the network, since weights are adjusted there, not in the text data.
3. **Small text at share size.** The caption "compare with the real next word, adjust weights, repeat" is tiny and sits close to the bottom edge. In a social preview at about 500 px wide it will be unreadable. The labels "Text data" and "Neural network" are also small and low contrast, with pale lilac on dark. The bar labels (mat, sofa) are small monospace.
4. **Tight bottom margin.** The caption is about 15 px from the bottom edge and risks cropping in previews.
5. **Layout balance.** The title is left-aligned but the diagram fills the width, leaving the title area crowded against the top of the diagram. The text box at the left is empty space with filler bars, while the right panel is smaller. Spacing between the elements is uneven: the tokens are squeezed between the document and the network.
6. **Network diagram is generic.** The connections are not consistent: some nodes seem to skip links, and the hidden layer has 4 nodes versus 4 input and 3 output, with no labels for layers. It reads as decoration rather than explanation.
7. **Misleading simplification.** The picture shows only next-word prediction, with no mention of scale, data size or the later stages (fine-tuning, human feedback). That is acceptable for a header, but the title says "how trained" so keep the caption honest, for example "pre-training".
8. **Token arrow.** The two large arrows are plain triangles without shafts, which looks unfinished next to the thin dashed line.
9. **Accessibility.** Check colour contrast for the small text, and provide alt text for the image.

## Before publishing
- Fix the overlap at "Text data".
- Enlarge the captions or cut them.
- Check the image at a thumbnail size of about 600 x 315.
