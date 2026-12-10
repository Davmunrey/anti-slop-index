# Review: LLM training header illustration

**Verdict: needs changes before publishing.** The concept is clear and the style is attractive, but there are visible errors that would look careless in a preview image.

## What works

- The dark navy and purple palette with bright accents looks modern and fits a technical blog.
- The left-to-right flow (text data, tokens, neural network, next-word prediction) tells the story at a glance.
- The coloured token chips and the bar chart of word probabilities explain next-word prediction well.
- The title is large, bold and high-contrast.

## Issues to fix

1. **"Text data" label collides with the arrow.** The dashed feedback arrow ends right on the label, and its arrowhead overlaps the word "data". This is the most visible error. Move the label or end the arrow above the document box.
2. **Feedback loop is cramped and unclear.** The dashed curve runs along the bottom edge, and its caption ("compare with the real next word, adjust weights, repeat") is very small and sits almost on the bottom edge of the image. It is hard to read at a share-preview size. Make the caption larger and give it more room from the edge.
3. **Arrow targets the wrong place.** The loop points back at the text data, but training adjusts the network's weights. The arrow should return to the neural network, since that is what changes. As drawn, it suggests the data is being modified.
4. **Neural network labelling and alignment.** The "Neural network" label is placed lower than the "Text data" label, and the two do not align. The network also has three layers of different node counts (4, 4, 3) with no input or output labels, and it does not clearly connect to the tokens and the output box. The arrows between the stages are sized differently and float rather than touching the elements.
5. **Tokens versus document.** The token column is vertically offset from the document and the network, so the flow reads a little loosely. The tokens ("The cat sat on") are not clearly connected to the text document.
6. **Small text.** The output labels ("mat", "sofa", "roof", "moon") and "Next word?" are small. At a typical preview size (around 500 px wide) they will be hard to read.
7. **Probability bars.** The bar colours match the token colours in a way that implies a link (for example, yellow for "mat" and yellow for "The"), which is confusing. The bars also lack values.
8. **Composition for sharing.** The title takes the whole top strip, and the diagram under it is dense. Social platforms often crop the preview image, so keep the important content inside a central safe area and leave more margin at the edges.
9. **Accuracy.** The picture shows only next-word prediction. That is fine for a header, but the title says "how large language models are trained", so consider a hint of scale, such as "billions of words", or the loss and weight-update step, so it does not oversimplify.

## Summary

Fix the label overlap, point the loop at the network, enlarge the small text and tidy the alignment. Then it will be ready to publish.
