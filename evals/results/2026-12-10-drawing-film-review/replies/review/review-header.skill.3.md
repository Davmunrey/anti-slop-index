# Review: blog header on how large language models are trained

Verdict: not ready to publish. The idea is clear, but there is a visible collision, a misleading arrow, and most of the text is too small to read in a share preview.

## Facts that must hold

- Size: the picture is 1200 by 630, as briefed.
- Lettering: the title "How large language models are trained" is spelled correctly. The word labels (The, cat, sat, on; mat, sofa, roof, moon), "Next word?", "Text data" and "Neural network" are correct. The caption reads "compare with the real next word, adjust weights, repeat" and is correct.
- Collision: the head of the dashed arrow lands on the "Text data" label and overlaps it. The "a" and "t" of "data" are covered. This is a plain defect and must be fixed.
- Count mismatch: the network has three output nodes but the output panel lists four words. Small, but a careful reader will count.

## Craft

- Meaning of the loop: the dashed arrow runs from the prediction back to the text data, and the caption says "adjust weights". Weights belong to the network, not the text. The arrow should return to the neural network. As drawn, it says the data is changed.
- Missing step: there is no arrow from the text document to the word tokens. The eye has to guess that "The cat sat on" is a piece of the document.
- Colour roles: the four token chips are yellow, green, pink and blue, and the four result bars use the same four colours. A viewer will read "The" as linked to "mat" and "cat" to "sofa". The colours have no role, so they mislead. The network nodes use blue, purple and yellow for layers, which is a third unrelated use of the same hues.
- Text size at the sharing size: in a social preview the image is shown at roughly a third of its width. The title survives. The caption (about 14 px tall), "Text data" and "Neural network" do not. The caption sits about 15 px from the bottom edge and may be cropped by some platforms.
- Hierarchy: the title is strongest, then the three big blocks. The caption, which holds the key idea (compare and adjust), is the smallest and lowest-contrast text. The most important point is the least visible.
- Probability bars: the bars show relative size without numbers, which is fine. "mat" being the longest matches the sentence, which works well.
- Stock metaphor: a layered node-and-edge network is the default picture for anything about AI. Here it is justified because the post is about training, but it is drawn as a generic graph with identical edges and nodes, and takes the middle third of the picture without showing anything about training.
- Style: one flat vector family on a dark navy gradient. Consistent, no glow, no plastic surfaces. Line weights and corner radii agree.
- Balance: the strip between the title and the diagram on the left is empty, while the bottom is crowded with labels, the arrow and the caption.

## What to fix first

1. Move the "Text data" label (or the arrow end) so they do not touch.
2. Point the return arrow at the neural network, and label it where it lands.
3. Add an arrow from the document to the token chips.
4. Give colours a single meaning, for example one colour for the model's guess and one for the real word, and drop the unrelated chip colours.
5. Raise the caption and the two block labels to at least the size of the word labels and move them away from the bottom edge.
6. Make the output node count match the output list.
7. Look at the result at about 400 pixels wide before publishing.
