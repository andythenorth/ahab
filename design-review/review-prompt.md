# Prompt for an agent running a mesh review

> Review **[gestalt / hull ID / size / heading]** against **[reference]**. Focus on **[fixed structure or other named feature]**. Treat all other parts as controls. Read any relevant decisions in `design-review/cases/` and check their conditions before applying them.
>
> Verify the hull and freeboard against the reference first. Name what makes the current render read differently at native size. Choose one hypothesis you can test by editing the mesh recipe. Generate a challenger using Ahab's renderer and check that the intended difference survives projection and rasterisation. If it doesn't, revise the challenger before asking me.
>
> Show one comparison at a time with the reference and the two candidate sprites at 1×. Offer integer zoom. Make the sprites visible inline when possible. Use the same heading, registration, palette and unrelated equipment for both. Keep a recipe for each image.
>
> Reject equivalent renders and clear geometry failures yourself. Ask one question about the difference that matters. Allow either candidate or neither. If I prefer one but still reject it, record both judgments. Ask what condition would change my answer, then test that condition in the next comparison.
>
> For each round, state the strongest visual argument against the current winner. Use measurements to check concrete claims about the sprite, such as relative heights or gaps. Advance a candidate when it solves the stated visual problem. Stop when we have an acceptable result or the remaining question needs a different reference or geometry.
>
> Record the decision, where it applies and any exceptions. Keep experimental recipes separate from production assets until adoption is requested.
