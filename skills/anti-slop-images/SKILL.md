---
name: anti-slop-images
description: Use when writing a prompt for an image model, drawing a picture in code, or reviewing a generated image. Replaces quality tags and praise words with decisions about light, camera and material, keeps what the user fixed, and checks the picture by looking at it, crops and thumbnail included.
---

# Pictures that show a decision

A model fills gaps with familiar choices. Specify the subject, its surroundings and how light falls. Check the result.

## Before the prompt

1. Separate what must stay from what may change. The subject, a product's shape and label, a person's identity and a style the user named stay fixed. A style the user named overrides every default below. If two demands conflict, say so rather than drop one.
2. Use only the material you were given. Never invent a brand, a logo, a label, a sponsor or a number.
3. Give each reference image a number and one stated role: identity, clothing, composition or style. A style reference lends its technique or colour, never its subject, text or logo.
4. Ask only the questions whose answer would change the picture. List the choices you made for the user outside the prompt, so they can overrule them. The prompt holds only what the model should draw.

## The prompt

5. Write decisions, not praise. Quality tags (masterpiece, best quality, 8k, trending on ArtStation), praise words (stunning, epic) and labels (cinematic, professional photography) carry no decision. Name the light, the camera and the materials instead.
6. Light: one key source with a direction, a colour and a hardness, and shadows that agree with it. Fill and reflections are fine when the scene explains them.
7. Camera: framing, height and distance from the subject.
8. Material: what things are made of, how worn they are, and how each surface takes the light. One sheen on everything reads as plastic.
9. One subject the eye reaches first. Detail recedes away from it. A real scene can stay full; order it by position and light rather than emptying it.
10. People: visible age, expression, where they look and what their hands touch. Keep the texture of real skin without exaggerating it. Left to itself the model draws the same template face.
11. Weight: say what rests on what and where it touches, so nothing floats by accident.
12. One style family. Photograph, cartoon and 3D render pull against each other. If you mix them on purpose, say which leads.
13. A few colours, each with a role.
14. Negatives, where the model takes them: the two or three risks this picture has, after the description. Generic defects such as extra fingers belong in the check, not the prompt. A long list crowds out the description.
15. Lettering: quote the exact words in the prompt, with their position and size. When the image comes back, check every character. If any is wrong, or the text is long, set real type over the image.

16. Read the prompt back before sending it. The light, the camera, the action and the style must all be possible in one picture. Every line should be a decision; length adds nothing.

## Drawn in code

17. A style is a way of laying down marks: line weight, texture, how shapes are built. A new palette on the same shapes is the same style. Evenly scattered dots or grain added to fake a hand-made look read as machine-made.

## Defaults to justify

Each suits some brief. Keep one only if the brief asks for it or you can say why this picture needs it.

- Plastic or waxy surfaces, and fake HDR.
- Neon edges and glow.
- The topic's stock image or textbook example. Swapping one for another leaves the same problem. For an event, build the main shape or layout around a detail from the supplied place, name, audience or date. Cover all lettering. If the drawing fits another venue or occasion unchanged, redraw. For an explanation, show what changes, what causes it and what follows.
- A colour cast the scene does not explain.
- Everything equally sharp.

## Checking the picture

18. Look at the image, not the prompt. First the facts that must hold (the fixed points, the lettering, the count of fingers and legs), then the craft, then a verdict. A complete prompt is not a passed picture.
19. Look at full-size crops of faces, hands and the edges where things meet, and at the whole picture at the size it will be seen, a thumbnail included.
20. For work that matters, or a choice between several candidates, have a reviewer who did not write the prompt judge the images against the brief.
21. Fix the cause in the prompt. Do not hide a defect under blur, haze, smoothing, drained colour or added grain.
22. Revise one thing per round and restate what must stay. When a round makes it worse, go back to the last good version.

---
From Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), CC BY 4.0. Keep this line in copies and adaptations.
