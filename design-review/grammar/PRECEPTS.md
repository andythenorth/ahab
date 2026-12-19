# Canonical naval design precepts

Captured from the owner on 12 December 2026. Identifiers are stable; qualifiers such as usually, generally, may and must are intentional. This is design intent, not a claim of existing implementation. No additional precepts have been adopted from the suggested omissions. All studies must use actual Ahab meshes and rasterisation, not generative imagery.

| ID | Precept |
|---|---|
| P001 | Target OpenTTD pixel art on a dimetric grid. Long shallow curves, especially hull curves, are poorly suited. |
| P002 | Most vessels share a naval plan and silhouette grammar parameterised by generation (historical trends) and type/role, e.g. passenger versus freight. Exceptional vessels such as hovercraft require distinct grammars. |
| P003 | Share base hull forms among similar types within a generation to reduce manual painting. Adapt by forecastle/bow rail, poop/stern rail and midships bulwark extensions for structures. Lower or notch bulwarks when needed; subtraction may require a copy of the base hull. |
| P004 | Typical hull: swept bow stations in plan and section, parallel-sided constant-section midbody, swept stern stations in plan and section. Optional transitions sweep the waterline while retaining bulwark width. Midsection deck/bulwark generally parallel to waterline. Approximate real convex/concave sheer with discrete raised forecastle, stern and/or midsection rather than shallow continuous curves. |
| P005 | Structures intruding into bow/stern sweep bounding boxes should have relevant sides curved or corner-cut in plan, appearing concentric with hull form. |
| P006 | House structures may be flush to hull sides or inset with at least one unit of exposed deck. |
| P007 | Funnel axis perpendicular to ground. Steam funnels circular in plan; diesel circular or more commonly flattened oval. Curve shading along full height, black top band. Ground by darkening supporting deck/roof within 1px radius; no shadow on neighbouring walls. |
| P008 | Native aperture dimensions x,y: windows 2x2, 2x1 or (amendment) 1x2; portholes 1x1; vents, slots and promenade cutouts 1x1, 1x2, 2x2, 2x1, 3x2. Group with strongly consistent internal rhythm and broadly consistent rhythm between nearby groups. See P024 for larger promenade compositions. |
| P009 | Weatherdecks use procedural checkerboard; default dark brown, alternatives dark red/pink, dark grey, dark green, possibly lighter brown. Consistent deck colour per ship except when grammar requires multiple; house-top weatherdecks may use deck or house colour. Darken edges and structure junctions. Meet hull shoulder with high-contrast hull-colour pixel on hull. Wheelhouse roofs are not weatherdecks: distinct treatments and colours may optionally extend to other structures; typically masts and greeble decals. |
| P010 | Most ships have masts; short/tall shape the silhouette. Usually render 1px wide, default yellow with parameterised alternatives; optional yellow riding light at top. Darken base; open-deck masts may use collar/plinth. May carry one or more derricks, usually 45 degrees rendered SW. H, twinned geared and T-crosspiece forms allowed when grammar requires. |
| P011 | Purple hull by default, usually red oxide waterline pixels. In shadow progress bright purple shoulder/bulwark to dark purple waterline. Sparse dither to break long bands, more freely on complex sweeps. Amendment: preview exceptions such as white reefers or charcoal barges are useful; final recolouring in GRF compilation. Future runtime flag outside current scope. |
| P012 | Greeble forecastle/bow with geometry or decals: masts, winch cubes, anchor handling, vents, lockers. |
| P013 | Holds/hatches maintain consistent size and placement rhythm, equalised or proportional. |
| P014 | Retain established bridge-wing/wheelhouse treatment from prior studies; recover detailed rules rather than invent them. |
| P015 | Structural massing critical. Usually forward stance; SW silhouette should appear to want to move right to left. No single geometric rule. |
| P016 | Counter near/far vs big/small ambiguity. Larger ships generally have more structures and complexity, not just scaled cuboids. Three tiered storeys convey scale better than a uniform three-storey cuboid. Situational tactics: more funnels, holds, masts, greeble and longer runs of repeated windows/doors. |
| P017 | One port/starboard navigation light set per ship unless space precludes. Default wing-bridge side or middle house storey, generally white. Must not clip or abut windows or doors. May use T-mast crossmember. Owner clarification (0.8.20): house, wheelhouse and wing lights are a fixed black–light–black stencil; an existing T-mast crossbar takes the single coloured pixel. Reject a wall mount when the complete stencil cannot fit; physical anchor and reserved-bay placement approved across the 14 reviewed RoPax architectures (0.6.59). Vessel-specific anchor refinements are permitted; preserve backing and aperture clearance. Seek owner review only for material appearance changes or precept exceptions; do not routinely prompt for placement refinement. |
| P018 | Holds light-to-dark from top to bottom. Coaming upright reinforcing ribs procedural shading, not geometry. Contrasting lip exactly one pixel thick, consistent. |
| P019 | If hold size constrained by symmetry or balancing across sizes, inset into forecastle or rarely abut house/mast plinth. Normally prefer 1px exposed deck beamwise between hold and adjoining structure, unless situation requires otherwise. Sloped bulwark fillets must occlude holds appropriately. |
| P020 | Bow sweep varies with LOA to convey big/strong or small/chibi/bluff, speed, usable deck area and rhythm. Avoid large empty forecastles but most bows cannot be too bluff. Freight weatherdeck beam generally consistent for same LOA/generation; pax/specialist beam may vary for speed/utility. Stempost vertical rake critical to speed, strength and generational distinction. |
| P021 | Future paddle steamers: add paddleboxes to broadly existing hull and grammar, not implemented now. |
| P022 | Optional white outline of one or more pixels at bow, midsection bulwark and/or stern. |
| P023 | Weatherdecks outlined with white rails by default, only where edge is a descending wall. Recover detailed RoPax study rules. |
| P024 | Promenade decks large cutout decals with support posts and decalled doors/windows behind. |
| P025 | Door decals wherever they fit. |
| P026 | Distinct funnel palette colours to facilitate manual overpainting. Owner-approved interim production body livery: bright red indices 180, 181, 182, 184; preserve black caps and neutral bands. The red ramp is reserved for funnels and can be replaced by later post-processing. Do not use waterline 178/179 or navigation-light 183. |
| P027 | Where house structures abut, relevant white rails collapse to single pixel, not doubled. Recover detailed RoPax study rules. |
| P028 | Structures white by default; Gen 2 may use brown wheelhouses. |
| P029 | White structures shaded grey according to lighting map. |
| P030 | When grammar uncertain, study real ship plans/profiles, profile/aerial photos, model photos, fictional/toy archetypes and freely available CGI meshes. |
| P031 | Understand actual function: wheelhouse, crew accommodation, passenger saloons, service rooms, steering gear, anchor handling, refrigeration/ventilation, winches/capstans, stairs/companionways, weather/shelter/promenade decks, holds/hatches, specialist cargo above/below deck, lifts/elevators/ramps, and below-deck machinery/holds/bunkers influencing above-deck structures. |
| P032 | Primarily ships found in British waters or built in British yards; Empire/Commonwealth and European exceptions, especially inland where Britain lacks very large river/lake systems. |
| P033 | Wheelhouse may be forecastle, amidships or directly ahead of bow (owner wording retained; confirm intended stern alternative before encoding). Almost always critical to silhouette; usually first item placed in procedural graph. |
| P034 | Plan and visually indicate clear storeys even when sides are sheer. |
| P035 | No open bridges in Ahab; historical open bridges represented diegetically by small enclosed wheelhouse. |

## Applicability and suppression

Defaults, permissions and preferences are not universal hard constraints. An exception must have evidence in the precept or a reviewed family study; otherwise obtain explicit owner approval. Temporary experiments may record a proposed deviation but must not promote it to a production exception. A validation failure is never sufficient evidence for suppression. Do not silently treat missing evidence as a pass. Software integrity and frozen asset checks are independent of design validation. See AUDIT.md for provisional rule mapping and limitations.
