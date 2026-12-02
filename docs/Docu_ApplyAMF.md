> **Regla de documentacion**: este archivo describe el estado actual del codigo. No es un historial de cambios, changelog ni bitacora temporal.
> **Regla de documentacion**: este archivo debe incluir una seccion de referencias tecnicas con rutas completas a los archivos mas importantes relacionados, y para cada archivo nombrar las funciones, clases o metodos clave vinculados a este tema.

# AMF (Apply AMF) — LGA ToolPack-B

Entrada `AMF` del menu NODE BUILDS (key `ApplyAMF`, modulo `LGA_ApplyAMF`). Crea en el Node Graph la cadena de color del shot a partir de lo que hay en `<shot>/_input/Look_Files`. Es la contraparte en Nuke del boton Apply AMF de HieroTools, que hace lo mismo con soft effects sobre los clips del timeline.

La tool NO es un toggle: cada corrida crea nodos nuevos debajo del nodo seleccionado y no reconoce ni saca los de corridas anteriores. El ciclo de poner y sacar (con la deteccion por la ruta de `Look_Files`) es de la version de HieroTools.

## Que archivos entiende

| Archivo | Nodo | De donde sale el working space |
|---|---|---|
| `.csp` | `OCIOFileTransform`, y nada mas | fijo: ACEScg, con `interpolation=linear` (ver abajo) |
| `.amf` | uno por cada `lookTransform` con `applied="false"` | del propio `.amf`; si no declara, ACES2065-1 |
| `.cdl` | `OCIOCDLTransform` | del `<cdlWorkingSpace>` del `.amf`; sin `.amf`, el default del nodo |
| CDL embebido en el `.amf` (sin `.cdl`) | `OCIOCDLTransform` con `read_from_file` apagado | del `<cdlWorkingSpace>` del `.amf` |
| `.clf` | `OCIOFileTransform` | ACES2065-1 (un LMT `.clf` entra y sale en AP0) |
| `.cube` | `OCIOFileTransform` | del nombre del archivo; sin pista, ACEScct (ver abajo) |

## Prioridad entre formatos

0. **Un `.csp` le gana a todo.** Si `Look_Files` trae un `.csp` (LUT de Cinespace), la cadena es ese archivo solo, en un `OCIOFileTransform` con working space `ACEScg` e `interpolation=linear`, y no se busca ningun `.amf`, `.cdl`, `.clf` ni `.cube`. Los dos valores son fijos por decision de Lega: los shows que mandan el look como `.csp` lo arman para correr en ACEScg, y el nombre del archivo no se usa para deducir nada (a diferencia del `.cube`). Con varios `.csp` se agrupan igual que los `.cube` (`parse_lut_name`) y, si queda mas de uno, pregunta el mismo cartel de eleccion. El resto de esta lista vale solo cuando NO hay `.csp`.
1. **El `.amf` manda.** Si hay uno, el plan sale de el: orden, `applied`, working space y archivos. Cada CDL toma el `.cdl` del plate que tiene sus mismos valores y, si no llego, el CDL sale de los valores embebidos en el `.amf` (ver abajo).
2. Sin `.amf`, plan fijo por extension: el `.cdl` suelto (si hay) y despues UN LMT. El LMT es el `.clf` si existe y, si no, el `.cube`. El orden en el arbol es el de siempre: CDL arriba, LMT abajo, cada uno colgado del anterior (el primero, del nodo seleccionado). Con varios `.cdl` o `.clf` se usa el primero, con aviso en el log.
3. **Nunca un `.clf` y un `.cube` juntos.** Los dos son el LMT del shot: aplicar los dos dobla el look. Si hay `.cdl` + `.clf` + `.cube`, salen el CDL y el CLF y el `.cube` se ignora (queda anotado en el log). Un `.cdl` suelto y un `.cube`, en cambio, se aplican LOS DOS: son capas distintas (grade y look), no el mismo eslabon.
4. **Con un `.amf` el `.cube` no entra**, aunque haya uno en la carpeta: apilarlo sobre la cadena del `.amf` aplicaria el look dos veces. Con un `.amf` cuyo plan queda vacio (todo ya aplicado en el plate) NO se cae al `.cube`; sale el cartel de "Nothing to apply". Un `.amf` que no se pudo parsear sigue cayendo al plan fijo de antes (`.cdl` + `.clf`, sin `.cube`).
5. Un `.cube` que un `.amf` nombra en su `<file>` entra por el camino del `.amf` (con ACES2065-1, el espacio de la cadena del `.amf`), no por este.

## CDL embebido en el `.amf`

Un AMF v2 lleva el grade entero adentro del `<lookTransform>` del CDL: `<cdl:SOPNode>` (Slope, Offset, Power) y `<cdl:SatNode>` (Saturation), junto al `<cdlWorkingSpace>`. El `.cdl` suelto es una copia de lo mismo redondeada a 4 decimales (medido en ERSO: `1.04151` en el `.amf`, `1.0415` en el `.cdl`).

`_cdl_spec` decide de donde sale el CDL:

Un `.amf` puede pedir **mas de un CDL** (dos nodos de grade en Resolve), y cada uno llega en su propio `.cdl`: en ERSO_1071_0100 vinieron `..._aPlate_v001.cdl` y `..._aPlate_v001_02.cdl`. `cdl_candidates` junta todas las correcciones de los `.cdl` del plate (el hermano exacto del `.amf` primero y despues los que empiezan con su nombre + `_`) y `_elegir_cdl` le da a cada CDL del `.amf` **el que tiene sus mismos valores** (`cdl_values_differ`, tolerancia 0.0005). Si ninguno coincide, toma el siguiente sin usar, en orden. Un `.cdl` ya asignado a un CDL anterior del mismo `.amf` no se reusa (`build_effect_plan` lleva el set `cdl_usados`): si se acaban los archivos, el CDL sale de los valores embebidos.

1. **Hay `.cdl` para ese CDL**: se usa el archivo, como siempre (`read_from_file` prendido, `cccid` del archivo). Si el `.amf` tambien trae valores y alguno difiere en mas de 0.0005 de la correccion de ese `cccid` (`cdl_values_differ`), se sigue usando el `.cdl` y un cartel de info lo dice: la cadena quedo bien armada, pero son dos grades distintos y hay que mirar contra el EditRef cual vale. Si el `.cdl` existe y no se puede leer, se usan los valores del `.amf`, tambien con aviso.
2. **No hay `.cdl` pero el `.amf` trae los valores**: `OCIOCDLTransform` con `read_from_file` apagado y slope, offset, power y saturation cargados en los knobs, en el working space del `.amf`. El nodo se rotula `CDL (from AMF)` y un cartel de info dice que el CDL salio del `.amf` y que hay que chequearlo contra el EditRef. Sin `SatNode` (o con el tag vacio) la saturacion es 1; con mas de un `SOPNode` se usa el primero; un valor que no es numero (o es NaN) descarta el CDL embebido. Como un nodo sin archivo nunca queda con `hasError`, `_cdl_knobs_coinciden` relee los knobs despues de cargarlos y, si alguno no tomo su valor, el motivo sube al cartel de "NOT correct": un CDL en identidad rotulado como del `.amf` seria el peor final.
3. **Ni `.cdl` ni valores**: el CDL no se crea y el motivo sube al cartel (antes quedaba solo en el log).

## Un LUT que el `.amf` nombra y no llego

El `<file>` de cada `lookTransform` se busca en `Look_Files`. Si no esta, `_lmt_de_reemplazo` acepta otro archivo de la misma extension **solo si hay exactamente uno que el `.amf` no nombre en ningun paso** (el caso de un LUT renombrado al entregarlo), y un cartel de info dice cual se uso. Un archivo que el `.amf` ya nombra es otro paso de la cadena: en ERSO_1071_0100 faltaba `J001C022_260401JM_0_CorrectorNode_ClipGraph_4.clf` y el respaldo viejo (cualquier `.clf` de la carpeta) cargaba el LMT del show, que entraba dos veces. Sin un candidato unico, el paso no se crea y el cartel de "NOT correct" dice `Missing file: <nombre>` para que se pida.

Medido en ERSO_3045_1200 (llego solo el `.amf`): la cadena que arma la tool, vista en ACES Rec.709 contra el EditRef, da 0.0029 de error medio (0 a 1, unos 0.7 niveles de 255), con 144 puntos en tres frames. El mismo CDL en ACEScg en vez de ACEScct da 0.062: el working space del `.amf` no es opcional.

## Colorspace del Read del plate

La cadena tiene que recibir el plate en el gamut en el que esta escrito. Un Read en su default `scene_linear` (en los configs ACES es ACEScg, AP1) lee un EXR AP0 como si fuera AP1, y al reves, un Read en ACES2065-1 lee un EXR ACEScg como si fuera AP0: en los dos casos los colores salen corridos antes del CDL y el look no matchea aunque el CDL este perfecto.

`exr_gamut` saca el gamut del header: **mandan las cromaticidades** (AP0 o AP1) y el `acesImageContainerFlag` solo decide si el header no las trae o trae otras que no son ACES (un Rec.709 escrito por default). No es un detalle: ERSO entrega EXR con cromaticidades AP1 y el flag en 1 (que por estandar significa AP0), y contra el EditRef leerlos como ACEScg da 0.0029 de error medio y como ACES2065-1 da 0.0078, con el rojo corrido +0.014. El flag es una etiqueta que pone el software de dailies; las cromaticidades describen los numeros. VLLF, en cambio, entrega AP0 con el flag, y ahi el Read va a ACES2065-1.

Antes de crear la cadena, `fix_read_colorspace` sube desde el nodo seleccionado por el input 0 (hasta 25 nodos: Dots, Reformats, Crops) buscando el primer Read, y corrige dos casos dentro del mismo Undo, avisando en un cartel de info:

- header AP0 y el Read en otra cosa: pasa a ACES2065-1.
- header AP1 y el Read en ACES2065-1: vuelve a ACEScg. Es lo que dejaba la version anterior de la tool en los shows con el flag mal puesto.

El nombre real del colorspace se resuelve con `match_colorspace_option`. No toca un Read en `raw`, uno cuyo header no permita saber el gamut (un `.mov` Rec.709), un EXR AP1 en cualquier espacio que no sea ACES2065-1 (el default ya es ACEScg), ni nada cuando no hay seleccion (NoOp temporal). Si el config no expone el espacio buscado, el motivo se suma al cartel de "NOT correct".

Ojo con el Input Process: la copia suelta de la cadena se aplica sobre lo que mire el Viewer. Mirar el nodo CDL del comp con el Input Process prendido aplica el CDL dos veces.

## Varios `.cube`

Se queda la version mas alta de cada LUT (`scan_look_entries`). A diferencia de un `.amf`, donde el token anterior a `_vNNN` es el plate, en un `.cube` ese token no identifica nada: `PROJA_Preview_LMT_v001.cube` y `PROJA_Final_LMT_v001.cube` son dos LUT distintos aunque los dos terminen en `LMT`. Por eso la clave de agrupado es el nombre ENTERO sin el `_vNNN` final (`parse_lut_name`): `X_LMT_v001.cube` y `X_LMT_v002.cube` son una sola entrada (la v002) y los dos anteriores son dos entradas. Los nombres sin `_vNNN` final son cada uno su propia entrada. Si queda una sola, se usa sin preguntar; si quedan varias, el cartel de eleccion de los `.amf` (`pick_plate`) se reutiliza con titulo "Select LUT". No hay ventana nueva. Esc cancela la corrida entera.

## Working space de un `.cube`

Un `.cube` es un LUT 1D/3D pelado: no trae metadata y no declara en que espacio espera su entrada. El knob `working_space` de `OCIOFileTransform` no dice "la entrada esta en", dice "aplicalo en": el nodo convierte de `scene_linear` a ese espacio, aplica el archivo y vuelve. Entonces hay que elegir un espacio, y se elige asi:

1. Si el **nombre** lo dice, ese: `ACEScct`, `ACEScc`, `ACEScg` (o `AP1`), `ACES2065` (o `AP0` o `Linear`, que se leen como lineal ACES). Sin distinguir mayusculas, con cualquier separador (`_`, `-`, `.`, espacio) y sin exigirlo antes de un numero (`ACEScct65` sirve). No matchea adentro de otra palabra: `acescc` no se encuentra dentro de `acescct` ni `linear` dentro de `nonlinear`.
2. Si el nombre menciona varios (`ACEScg_to_ACEScct`), gana el **primero**, que por convencion es el de entrada. Queda un aviso en el log.
3. Si no dice nada, **ACEScct**. Es la convencion de los LMT en ACES (el `OCIOFileTransform` del look del shot en los templates de comp corre en ACEScct) y por eso no se usa el ACES2065-1 de los `.clf`, que si declaran su espacio.

El nombre que sale de esa regla es **logico** (`ACEScct`). El nombre real del colorspace lo resuelve `match_colorspace_option` contra las opciones del knob del config OCIO activo, que cambian de config en config (en aces_1.2 es `ACES - ACEScct`). Nunca se hardcodea un string de colorspace.

Si el config activo no expone ese espacio (proyecto sin color management ACES), pasa lo mismo que hoy con un `.clf`: el nodo queda en el default `scene_linear`, el `OCIOFileTransform` se crea igual y sube un cartel que dice que la cadena NO es correcta porque el config no tiene ese colorspace. El mismo cartel avisa si un nodo no pudo cargar su archivo (`.cube` vacio, corrupto o que dejo de existir). Un look aplicado en el espacio equivocado, informado como exito, es el peor final.

## Que se puede equivocar la regla

Es una **convencion**, no una lectura del archivo. Un `.cube` hecho para ACEScg que no lo diga en el nombre corre en ACEScct y sale mal sin avisar. La salvaguarda es el log (`logs/DebugPy_LGA_ApplyAMF.log` dice `working space: X, segun nombre|default`) y que el nombre del LUT diga el espacio. Si un show tiene un LUT sin pista que no es ACEScct, la solucion es renombrarlo, no cambiar la tool.

El `OCIOFileTransform` queda con `interpolation=linear` (el default del nodo), igual que con un `.clf`.

## Trampas medidas

- **Las opciones del enum `working_space` traen campos separados por TAB, y solo el primero es el nombre del colorspace.** En aces_1.2 es `ACES - ACEScct<TAB>Colorspaces/ACES/ACES - ACEScct`; en los configs v2 de Foundry de Nuke 17 (`fn-nuke_cg-config-v2.2.0_aces-v1.3`, `fn-nuke_studio-config-v2.2.0...`, los v3.0.0 de ACES 2.0) es `ACEScct<TAB>Colorspaces/ACES/ACEScct<TAB><TAB>ACES - ACEScct,acescct_ap1`. El knob ACEPTA la cadena entera y hasta la lee de vuelta como `ACEScct`, pero el nodo queda con `hasError=True`, el LUT no se aplica (pixel 0.0) y no sale ningun aviso. Medido en v2.2.0 con la cadena entera: `hasError=True`; con el nombre corto: `False` y pixel 0.014609. `match_colorspace_option` matchea contra el nombre corto y devuelve ese. Afecta a los `.clf`, `.cdl` y al camino del `.amf`, no solo al `.cube`.
- **aces_1.2 trae una familia `Utility/Aliases`** (`acescct`, `acescg`, `acescc`, `acescct_ap1`...) en minuscula. Matcheando por nombre corto ganarian por igualdad exacta antes que `ACES - ACEScct`, y el nodo quedaria con `acescct` (funciona, pero cambia el nombre que ve el usuario). Los alias se dejan para la ultima pasada.
- **Un nodo con archivo vacio, corrupto o inexistente queda con `hasError=True` sin avisar**: el `setValue` del knob `file` sale bien igual. `configure_node` mira `node.hasError()` despues de configurar y suma un motivo al cartel "NOT correct". Para medirlo, ojo: despues de un nodo con error `nuke.sample` devuelve 0.0 dentro del mismo envio al host, asi que los casos con error y los sanos se miden en envios separados.

- **OCIO cachea el LUT por ruta.** Reescribir un `.cube` en el mismo path y volver a crear el nodo en la misma sesion de Nuke devuelve el LUT viejo (medido: identidad tras x0.5 sobre el mismo archivo dio 0.0146 en vez de 0.18). No es un problema de la tool, pero un bench que regenere el LUT tiene que usar nombres distintos o el boton `reload` del nodo.
- Con un `.cube` x0.5 en ACEScct sobre gris 0.18 el resultado es 0.014609 (calculo independiente: 0.014609); en ACEScg, 0.09. Sirve para confirmar de un vistazo en que espacio esta corriendo.

## El cartel final

Lo que quedo mal (`avisos`) y lo que hay que saber (`notas`) se juntan durante la corrida y salen en UN cartel al final, ya cerrado el Undo. `_cartel` lo arma en HTML con `_html_cartel`, en tres niveles y sin sangrias:

- **Cabecera** en `Color.TEXT_STRONG` y `semibold_css()`: "The color chain was created, but it is incomplete." con avisos, "The color chain was created." con solo notas, o "Nothing to apply." si el plan quedo vacio.
- **Cada aviso estructurado** (`aviso_estructurado(rotulo, dato, detalle)`, hoy solo el archivo faltante): el rotulo en `Color.WARNING_TEXT`, el dato (el nombre del archivo, lo que hay que pedir) en blanco semibold, y el detalle en el gris del cuerpo. Los avisos de una frase (un nodo con error, un Read corregido) y las notas van en el gris del cuerpo.
- **Pie** en `Color.TEXT_DIM`: que hacer despues.

El log y el fallback de `nuke.message` reciben el mismo contenido en texto plano (`_texto_plano`, `_aviso_plano`). Capturas de referencia: `TPB_ApplyAMF_MissingFile*.png` y `TPB_ApplyAMF_InfoNote.png` en `_LGA_Release/UI_Captures`, del fixture `tpb_applyamf_avisos.py` del harness.

## Referencias tecnicas

- `C:\Users\leg4-pc\.nuke\LGA_ToolPack-B\py\LGA_ApplyAMF.py`
  - `_main_interno`: flujo completo; busca primero el `.csp` (`pick_lut` + `csp_spec`) y, si no hay, sigue con `_plan_sin_csp`.
  - `_plan_sin_csp`: eleccion del `.amf` por plate o del `.cube`, y `build_effect_plan` (que junta en `notas` y `avisos` los textos para el cartel final).
  - `read_amf`, `_read_look_transform`: los `<lookTransform>` del `.amf` en orden, con `applied`, working space, `file` y los valores del CDL.
  - `_cdl_spec`, `_spec_cdl_embebido`, `_agregar`: el eslabon CDL, del `.cdl` del plate o de los valores embebidos; `_agregar` suma textos al cartel sin repetirlos.
  - `cdl_candidates`, `_elegir_cdl`: los `.cdl` del plate (hermano y sufijos `_02`...) con todas sus correcciones, y la asignacion por valores a cada CDL del `.amf`.
  - `_cartel`, `_html_cartel`, `aviso_estructurado`, `_texto_plano`, `_aviso_plano`: el cartel final con jerarquia y su version en texto plano para el log; `_aviso` queda para los carteles de una frase.
  - `_lmt_de_reemplazo`: el unico archivo que puede reemplazar a un LUT que el `.amf` nombra y no llego.
  - `find_look_file`, `read_cccid`: el archivo de una extension y el primer id de un `.cdl`, para el plan fijo sin `.amf` (`_fallback_plan`).
  - `_cdl_knobs_coinciden`: relee los knobs del `OCIOCDLTransform` sin archivo para confirmar que tomaron los valores.
  - `_read_embedded_cdl`, `read_cdl_file_values`, `cdl_values_differ`, `_CDL_TOLERANCIA`: lectura y comparacion de los valores del CDL.
  - `CSP_EXTENSION`, `CSP_WORKING_SPACE`, `CSP_INTERPOLATION`, `csp_spec`: el eslabon unico del `.csp`; `configure_node` setea `interpolation` cuando el spec lo trae.
  - `has_look_file`: decide si hay `.clf` (entonces el `.cube` no entra) o si hay que elegir un `.cube`.
  - `_fallback_plan`, `cube_spec`: el plan fijo sin `.amf` (`.cdl` + LMT) y el eslabon del `.cube`.
  - `scan_look_entries` / `scan_amf_entries`: agrupado por plate y version.
  - `pick_lut` (`.cube` o `.csp`), `cube_spec`, `cube_working_space`: eleccion del LUT y su working space (`_CUBE_SPACE_HINTS`, `CUBE_DEFAULT_SPACE`).
  - `match_colorspace_option`, `configure_node`: resolucion del nombre corto contra el config OCIO, carga del archivo o de los valores del CDL (`cdl_values`), chequeo de `hasError` y cartel de "NOT correct".
  - `parse_lut_name`: clave de agrupado de los `.cube`.
  - `fix_read_colorspace`, `find_upstream_read`, `exr_gamut` (`_AP0_PRIMARIES`, `_AP1_PRIMARIES`, `AP1_WORKING_SPACE`): deja el Read del plate leyendo el EXR en el gamut de su header.
  - `insert_chain`: ubicacion en el arbol (debajo del nodo seleccionado, reconecta lo que venia abajo).
- `C:\Users\leg4-pc\.nuke\LGA_ToolPack-B\py\LGA_ApplyAMF_Dialogs.py`
  - `pick_plate(parent, entries, extension)`, `_PickPlateDialog`: cartel de eleccion, textos segun `.amf`, `.cube` o `.csp`.
  - `ask_actions`: crear nodos / crear suelto como Input Process.
- Contraparte en HieroTools: `C:\Users\leg4-pc\.nuke\Python\Startup\LGA_HieroTools\LGA_NKS_Edit_Panel_py\LGA_NKS_ApplyAMF.py`.
