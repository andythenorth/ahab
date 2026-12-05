# Ahab mesh decisions from the Trondheim SW study

Scope: fixed structures on larger Gen 3 Palette Carriers. Judgments below are for the 128 px Trondheim comparison in SW at native size. Cargo and handling gear were hidden in the house comparisons.

- Use continuous freeboard as the Trondheim baseline. The dropped-freeboard collier was the wrong match. Do not treat this as a universal rule for all vessels.
- A large regular white cuboid obscures ship scale. Break the house into progressively smaller readable masses. Avoid adding both a height step and a width step at the same junction by default.
- Hull context changes the decision: the drop-only house (C) won on the stepped hull, the inset-only house (D) had the stronger silhouette on the continuous hull.
- On the continuous hull, E improved on D: three legible storeys including the bridge, then two and one aft. A shallow bridge-wing slab does not carry the visual weight of a full middle storey.
- Put a smaller machinery/service room immediately behind the bridge, roughly half as wide as the supporting floor. It breaks up the mass, supports the bridge compositionally, and indicates which way it faces. F and G are viable; G is clearer.
- Carry the room aft and down to meet the floor below so the structure reads as connected. H is preferred over G in SW at 1×. Carrying the room aft and down to the lower floor ties the house together.

Evidence: [F and G recipes](room-variants.json), [connected recipe](connected-room.json), and [G versus connected comparison](service-room-comparison.png). SW judgments on these dimensions do not establish a rule for other headings, hull lengths or families.

## SW openings and running light

- The first-storey companionway has windows and doors on a recessed wall. Shade the entire inset wall as one plane. Struts align with the bulwark and read as nearer through shading.
- The second-storey windows are small so the floor reads as enclosed accommodation beneath the bridge, and so the red port running-light marker has its own space on the wall. Keep that space clear when placing windows.

- The widened first storey is approved for this 128 px continuous hull in SW. Its footprint follows the deck edge to the bulwark, making the house read as part of the hull. Upper floor and service room widths are retained. See [the wide-base recipe](wide-base.json).
- I and J were both rejected. Bridge glazing needs a readable rhythm and stronger value contrast with the wall. Shade the service room and lower house roofs as distinct planes, add sparse vents on the lower roof, and test the first-storey companionway as a decal.
- O and P used suitable roof colours but painted the wrong area. Apply deck brown to the wider exposed first-storey roof aft of the upper house. Keep the narrow ledge under the second-storey windows white. Leave a white edge at the house face and put roof vents within the brown area.
- Q is significantly closer than R in SW. Use the visible top-face mask of the wider aft first-storey roof. Fill its full interior with deck brown and retain the white perimeter. R's near-half brown band was less accurate. Keep the narrow ledge below the second-storey windows white.

## Wheelhouse and decals

- W's upper two storeys are the preferred direction in SW. Vary the wheelhouse face and the glazing together. W gives the panes a longer face and retains the service-room shoulder. See [the mesh variants](wheelhouse-variants.json) and [the W paint trial](W-SW.png).
- The first-storey companionway and the distribution of fittings on the walkable roof still fail visual review. Preserve the accepted roof paint and test the placement of its fittings separately.
- The port running light usually sits near the forward end of the house. Paint black pixels adjacent to the red marker so it reads as a light and has a distinct shape from the windows. Reserve that space before laying out the openings.

## Companionway study

Treat a companionway as an optional local treatment of a supported lower-house face. Select it only where an upper floor or roof can read as shelter, with an outer edge at the bulwark and a solid wall return to end the run. Project the span from the recipe, clip paint to the visible wall and fixtures, and suppress the decal when the floor projects too small. Try a single shaded wall plane with few openings and struts before adding details. If the base render lacks a readable overhead edge or wall return, vary those masses together with the decal.

In the SW study on W, the artist accepted [3A](companionway-3A-SW.png) as adequate: a short, moderately shaded recess with one pale post and a visible deck sill. This supersedes the agent's preference for 2B, which omitted the separate sill. The long dark recess read as a stripe. The result is scoped to this hull, house and heading.
