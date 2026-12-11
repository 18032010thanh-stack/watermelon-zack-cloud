# R01 imported prop integration changes

The original acquired GLB files remain byte-identical. Scene adapters apply the
following changes to imported objects; these are placement and appearance
changes, not replacements with newly generated prop geometry.

| Prop | Integration change |
| --- | --- |
| Backpack by J-Toastie, CC BY 3.0 | Rotated to face away from the character, fitted to the previous 1.55 × 0.72 × 1.7 envelope, recolored yellow with darker yellow trim. Original metal material retained. |
| Ticket page from Quaternius Book, CC0 | The separately documented extracted page is rotated into XZ and fitted to 1 × 0.03 × 0.5; a cream paper graphic with dark red “VÉ XE” typography is mapped to the imported page. The source's exact lettering could not be read reliably; this wording follows the story rather than claiming an exact transcription. The bottom remains the existing hand attachment anchor. |
| Book by Quaternius, CC0 | Reoriented flat and fitted to 1.3 × 1.7 × 0.16. This adapter branch is currently unused by the 103 source bakes. |
| Origami Paper Boat by vinish.dev, CC BY 4.0 | Rotated 90° around Z, fitted to 1.6 × 0.6 × 0.38 and recolored cream to match the newspaper prop. Both original hull and folded interior topology are retained. |
| Wooden Torch by Quaternius, CC0 | Fitted to 0.314384 × 0.287977 × 1.85, with original mesh and materials. Existing project flame animation is attached at its head. The same model replaces the fallen torch in the climax proof. |
| Padlock by Quaternius, CC0 | Fitted to 0.7 × 0.25 × 0.975 and translated down 0.325 to retain the earlier body-center attachment. Original mesh/materials remain. |

## Credits to accompany the delivered project/video

“Backpack” by J-Toastie, licensed under CC BY 3.0.
Source: https://poly.pizza/m/uRRsiIZKHG
License: https://creativecommons.org/licenses/by/3.0/
Changes: rotated, resized and recolored yellow for R01.

“Origami Paper Boat” by vinish.dev, licensed under CC BY 4.0.
Source: https://vinish.dev/free-3d-models/papercraft#origami-paper-boat
License: https://creativecommons.org/licenses/by/4.0/
Changes: rotated, resized and recolored cream for R01.

Other source/license/hash records remain in BACKPACK_SOURCE_CREDIT.md,
BOOK_TICKET_PAPERBOAT_CREDITS.md and TORCH_PADLOCK_V7_CREDITS.md.

Geometry was inspected without rendering locally. Actual image and motion
acceptance comes from the GitHub native Blender renders and remains a separate
review requirement.


## Festival stage fixtures

Motorised Spotlight by iPoly3D (CC0) is imported at height 2.4 studs in four positions on the stage edge. Folding Chair by vinish.dev (CC BY 4.0) is scaled and its seat/back materials recolored grey-blue. Fifteen chairs form the audience rows; two additional acquired chairs supply the visible fire props. The existing chair vertices supply a support convex hull for whole-object tipping, without adding a rendered replacement mesh. See STAGE_ASSET_CREDITS.md for source and license links.

The source-visible stage truss, three-opening dam, rough aperture and connected water are story-specific architecture/effects. Their geometry is constructed in the project scene adapter.
