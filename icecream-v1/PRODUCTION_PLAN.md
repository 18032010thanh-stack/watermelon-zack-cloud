# Ice cream — A–Z plan, round 1
## Goal
English, 9:16, 45–55s estimated, 1080x1920 30fps final. How far can you divide a scoop of ice cream? Example upper scoop 76 mm diameter. No literal cutting at molecular or smaller scale.
## Asset
Inspected zackd-skill.zip, zackd/engine/src/core/sets.js iceCream(): waffle ConeGeometry(.04,.13,32,1,true); strawberry scoop r=.046 at y=.14, vanilla r=.038 at y=.19. Both are original SDF mesh() with sphere, noise3, smooth union and capsule drip; material roughness .45, clearcoat .4, sheen .5. Port exact function with required SDF subset, no substitute sphere hero. Reuse original kit table and camera. In isolated scene use the upper vanilla scoop as subject.
## Visual
Muted violet-pink #DED1E9 / #917EA8; vanilla and strawberry, waffle browns. Local highlights, surface noise, no plastic gloss. Cone upright in small holder; tabletop unobtrusive. Macro schematic ice cream structure shows ice crystals, air pockets and fat droplets; not actual microscopy. No cutting cone or knife.
## Science
Ice cream is an emulsion/frozen foam containing ice crystals, air, water, sugars and fat; water molecules form ice crystals. Water H2O bent ~104.5 degrees, two H one O; schematic geometry. Oxygen-16 nucleus eight protons and eight neutrons (not carbon-12); proton 2 up and 1 down valence quark, gluons symbolic. Example .076m/2^112 < 1.616255e-35m (NIST CODATA). Planck scale not demonstrated minimum. 
## Shots (TTS exact timings)
0 hero cone, close orbit; 1 focus vanilla scoop, isolate as conceptual enlarged piece; 2 macro structure with air, fat and crystals; 3 ice crystals and water molecules; 4 H2O exact element counts and bent shape; 5 water molecule orbit; 6 oxygen electron cloud; 7 oxygen-16 nucleus 8p+8n; 8 proton and quarks; 9 mathematical reduction; 10 112 diameter halvings; 11 Planck caveat. 
## Implementation / QA
icecream-v1/{PRODUCTION_PLAN.md,REVIEW_ROUND_2.md,icecream.js,story.json,prepare.py}; independent workflow. Original bundle SHA verified. Preserve SDF noise and mesh surface nets. Reuse particle stations with 16 nucleons and replace carbon narration. Validate all subjects and count; source appearance, macro structure, molecule, particle stills, motion QA and benchmark before final. Title How Small Can Ice Cream Get? #IceCream #Science #3DAnimation #Shorts.