---
name: anti-slop-dataviz
description: Use when making or reviewing a chart, plot, dashboard figure or diagram. Starts from the reader's question, removes library defaults and decoration that carries no data, keeps numbers and relationships true to the source, and checks the exported file by looking at it.
---

# Charts and diagrams a reader can trust

A generated chart usually renders and usually says little: library colours, a title naming the chart type, a legend the reader must decode, sample numbers. A generated diagram is usually identical boxes on a dark ground with glowing arrows. Settle the question first, then the ink.

## Before drawing

1. Answer three questions: who reads this, what should they take away, and where will it appear.
2. Check the data: measure, denominator, population, period, units. Use real data or data you were given. Never draw random or invented numbers as if they were results. If data is missing, say so, and label any sample as a sample.
3. Decide whether a picture is needed. One number is a sentence. A few exact values are a table. A relationship between three things is a paragraph.

## Charts

4. Do not ship library defaults. Set the palette, remove the top and right borders, lighten the grid, and keep these choices in one theme applied to every chart.
5. Make the data the darkest thing on the chart. Leave out the frame, the plot background, 3D, shadows, glows and gradients.
6. Colour must mean something. Use grey for context, one or two accents for the point, about six categorical hues at most, and the same colour for the same category across charts. Choose sequential, diverging or qualitative by data type. Check contrast and colour-blind safety.
7. Bars and areas start at zero and are never broken. Lines and dots may fit the data. If the range is the problem, change to dots, a log scale or a second panel.
8. With four or fewer series, label the marks directly and drop the legend. With more, keep the legend. Never show both.
9. Title: when the data is fixed and supports it, state the finding. On live data, name the metric, scope and period. Never name the chart type and never invent a finding.
10. Always show unit, period and source.
11. Encode each quantity once. Leave out a value label on every point, an axis title the ticks already explain, and a caption explaining how to read the chart.
12. Sort categories by value unless they have a natural order.
13. Do not use a second y-axis. Use two aligned panels or an index.
14. With too many lines, highlight one and grey the rest, or use small multiples with shared scales.
15. Round labels to the precision the reader needs. Keep text horizontal.
16. Add two or three annotations that say why a point matters. The axis already gives its value.

## Diagrams

17. Set a budget of about nine nodes and twelve arrows. Over budget, split into an overview and a detail.
18. Draw only relationships you read in the source, and mark anything inferred. Draw planned parts dashed so they do not carry the weight of shipped ones.
19. Spend the accent on one or two focal elements. Use two or three node widths. One size for every node hides structure, and a width per node adds noise.
20. Connectors run at right angles, never cross a box they do not belong to, never share an attachment point, and touch the node they point at. Labels sit in a masked gap and say what flows or under what condition.
21. A node holds a title and two or three short lines. Paragraphs go outside the boxes.
22. Add a legend only for three or more meanings, as a strip at the bottom, listing only roles that appear.
23. An automatic layout shipped untouched, or the tool's default skin, is a choice to justify. So is a dark ground with cyan glow and one monospace font throughout.
24. Nothing is hidden behind hover or click. Numbers shown must add up.

## Before delivering

25. Export at final size and open the file. Check for clipped text, overlaps, unreadable labels and anything that misleads. Fix in that order of harm: misleading first, then hard to read, then polish.
26. If a validator exists, run it first, then look. Stop automatic repair after two rounds and report what remains.
27. Say what you could not check. "Automated checks only" is an acceptable report. An unopened export presented as checked is a false one.
28. In a review, offer fixes. Apply them only when asked.

## Do not over-correct

- The zero baseline applies to bars and areas only.
- A house palette copied from a guide is another default. Choose for this data.
- A legend is the right choice above four series.
- Stop erasing when removing anything more would lose information.

---
From Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), CC BY 4.0. Keep this line in copies and adaptations.
