# Imported book, ticket page and paper boat — R01

Acquired and inspected on 2026-12-11. These assets are available for integration;
their appearance in the final R01 renderer still requires native image/motion review.
Acquisition used the published thumbnails, license records and actual Blender
mesh import/bounds. No local render was made for these three assets.

## Book — Quaternius, CC0 1.0

- Source title/author: **Book**, **Quaternius**.
- Source: https://poly.pizza/m/Qkvcgg5tpj
- License: https://creativecommons.org/publicdomain/zero/1.0/
- Download: https://static.poly.pizza/3b802cb1-60a9-4407-a9d1-fa0da66186f7.glb
- File: `book_quaternius.glb`, 40,448 bytes.
- SHA256: `4864229ae887a6f50e97d389c1c397a843240a47658cd3e397565e52e7449ea2`.
- Original downloaded bytes are unchanged. The source page identifies the work
  as Public Domain (CC0); its embedded page metadata says `CC0 1.0`.
- Optional descriptive credit: “Book by Quaternius, CC0 1.0, https://poly.pizza/m/Qkvcgg5tpj.”

The inspected thumbnail shows a closed teal book with dark bands and red corner
pieces. Actual import has one mesh `Book4_Closed`, 1,316 imported vertices and
668 triangles, with Teal, Beige, DarkTeal and DarkRed materials; no texture files.
This is a decorative closed book, not an exact reproduction of the source's
school notebook. Recoloring and scaling are permitted; native source-match
review must judge the result.

After Blender's default glTF import, dimensions XYZ are
`0.207405984 × 0.602803946 × 0.806768268`: thickness is X, width is Y and the long
cover direction is Z. Bounding-box center is
`(-0.002260640, -0.010721743, -0.003686890)`. The closed cover planes face ±X and
the spine is on +Y. A Y rotation of +90 degrees lays the cover in the XY plane,
with its long direction along X. Recenter before fitting/placing.

## Ticket — existing imported paper component from that CC0 book

- File: `ticket_page_quaternius.glb`, 2,312 bytes.
- SHA256: `36649e6bdee4738cddc7410bfd71168b1743af2285a39e7f2dc0b849f5c69546`.
- Source/license: the same Quaternius Book and CC0 1.0 links above.
- This is a derivative extraction, not a newly constructed box or plane.

Exactly one existing Beige paper component was separated from `Book4_Closed`:
24 imported vertices and 12 imported triangles. No vertices or faces were added.
Other components were removed from a mesh copy; the retained page was recentered
and its axes permuted from original world XYZ to YZX. The original source book
file remains unchanged. Vertex coordinates after this rigid reorientation match
the imported subset to seven decimal places; the reimported exported GLB retains
24 vertices, 12 triangles and one component.

The normalized page lies in the XY plane. Its exact reimported dimensions are
`0.407098338 × 0.314237118 × 0.004038077`, origin at its center within float
precision. X is the long edge; Y is the short edge; ±Z are the page faces. Fit
these axes to the existing ticket anchor. A ticket graphic may be applied to
this imported page; the acquisition step has not added text or other geometry.

The source component's precise vertex/triangle index lists and extraction script
are in the acquisition audit: `TICKET_PAGE_EXTRACTION.json` and
`extract_imported_ticket_page.py`.

## Origami Paper Boat — vinish.dev, CC BY 4.0

- Source title/author: **Origami Paper Boat**, **vinish.dev**.
- Source: https://vinish.dev/free-3d-models/papercraft#origami-paper-boat
- License: https://creativecommons.org/licenses/by/4.0/
- Download: https://vinish-models.pages.dev/papercraft/origami-paper-boat.glb
- File: `paperboat_vinish.glb`, 38,408 bytes.
- SHA256: `550f02c7462b564cfcfa2cdf7d84f19168dd63eb295080bcfd9b224502528f56`.
- Original downloaded bytes are unchanged. The page license, download catalog
  record, GLB `asset.copyright` and `asset.extras.license` all identify CC BY 4.0.

Credit for the delivered video/project description:

> “Origami Paper Boat” by vinish.dev (https://vinish.dev/free-3d-models/papercraft#origami-paper-boat), licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).

Append the actual changes made during integration (for example “recolored and
scaled for R01”) to this credit. At acquisition, no geometry or material change
has been made. Retain the creator, source, license and change notice when
distributing the modified asset; do not imply creator endorsement.

The thumbnail shows a blue folded hull with pointed ends and a tall white
central folded sail. The author describes it as a stylized paper model, not a
printable folding pattern. Actual default import has one mesh
`Origami_Paper_Boat`, 203 imported vertices, 74 triangles and two disconnected
components (hull 42 triangles; central fold 32). Two 256×256 images are embedded
(`paper`, `paper_normal`), with materials `Paper_White` and `Paper_Blue`; no
external texture file is required.

After Blender's default glTF import, +Z is up, the hull long axis is Y, width is
X, and the keel rests at Z=0. Bounds are
`(-0.023357289, -0.082054727, 0)` to
`(0.023357289, 0.082159281, 0.106571019)`; dimensions are
`0.046714578 × 0.164214008 × 0.106571019`.
A ±90-degree Z rotation puts the hull long axis along X if that matches the
existing paper-boat anchor. Keep both original components attached. Native
review must assess the sail height, color/printed-paper appearance and support
against the source.

## Audit evidence

The acquisition audit under `audit_20261211/final_v7/assets/` contains the
downloaded page snapshots, published thumbnails, GLB metadata, per-object and
per-component bounds, exact hashes and the ticket extraction record. The source
thumbnails were actually opened. Import/bounds are technical evidence and do
not mark final image quality or user approval as passed.
