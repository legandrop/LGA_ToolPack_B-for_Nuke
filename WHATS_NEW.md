# What's new in LGA ToolPack-B

## v1.13 (2026-12-02)

- **Fixed:** AMF aplica bien los shots que traen dos CDL: cada uno carga su propio .cdl, en vez de repetir el primero.
- **Fixed:** Si falta un archivo que pide el .amf, AMF ya no aplica dos veces el LMT en su lugar: saltea ese paso y te avisa qué archivo falta.

## v1.12 (2026-11-30)

- **Improved:** AMF arma el CDL con los valores que trae adentro el .amf cuando no llegó el .cdl, y te avisa para que lo compares con el EditRef.
- **Fixed:** AMF ajusta el colorspace del Read del plate al espacio que dice el EXR (ACES2065-1 o ACEScg) y te avisa: antes el look no coincidía con los dailies aunque el CDL estuviera bien.

## v1.11 (2026-10-20)

- **Improved:** AMF loads a .csp LUT from the shot's Look_Files folder before anything else: when there is one, it applies only that LUT, with linear interpolation in ACEScg.

## v1.10 (2026-10-08)

- **Improved:** AMF now applies a .cube LUT from the shot's Look_Files folder: without an .amf it applies the shot's loose .cdl (if any) and then the .cube, or the .clf when there is one.
- **Fixed:** AMF applies its look correctly with the OCIO v2 configs that ship with Nuke 17, and warns when a look file can't be loaded.
- **Fixed:** TimeClip -> Write now copies the output frame range, including start at or offset, so the Write renders the correct frames when the clip has been shifted.

## v1.09 (2026-10-04)

- **New:** AMF (NODE BUILDS) builds the shot's color chain from its .amf file, asks which .amf to use when the shot has more than one, and can also leave a copy as the Viewer's Input Process.
- **Improved:** Animation Maker is updated to version 1.5, with Nuke 16 support.
- **Improved:** Enable Tools has a new look: larger text, rounded checkboxes, a clickable config path that opens your default file manager, and a window that opens at the height it needs.
- **Improved:** CopyCat Cleaner, Update Folder Favs, Media Missing Frames and the pack's message dialogs share a unified dark look, and Update Folder Favs now puts its action button last.
- **Fixed:** CDL -> CC Input Process no longer uses a node left selected inside a gizmo when nothing is selected in the Node Graph, and says so when no valid node is selected.
- **Fixed:** Animation Maker opens again from its right-click menu, and the buttons it adds to a node's tab work again, instead of failing with a name error.
