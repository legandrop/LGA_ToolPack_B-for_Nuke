"""
____________________________________________________________________

  LGA_ApplyAMF v0.20 | Lega

  Crea en el Node Graph la cadena de color que declara el .amf del shot.

  Un .csp en Look_Files le gana a todo: si hay uno, se carga SOLO ese en un
  OCIOFileTransform (interpolation linear, working space ACEScg) y no se
  mira ningun .amf, .cdl, .clf ni .cube.

  Es la contraparte en Nuke del boton Apply AMF de HieroTools, que hace
  lo mismo con soft effects sobre los clips del timeline. Aca no hace
  falta seleccionar nada: el shot sale del .nk abierto.

  El .amf (ACES Metadata File) describe la cadena entera del plate y es
  la fuente de verdad. De ahi salen tres cosas:

    - QUE aplicar: cada <lookTransform> trae applied="true|false". Los
      que ya vienen horneados en el plate (IDT, Reference Gamut
      Compress) se saltean; solo se crean los que estan en false.
    - EN QUE ORDEN: los <lookTransform> vienen en orden de cadena. El
      primero del plan es el que se aplica primero, asi que queda ARRIBA,
      pegado al nodo del que cuelga la cadena. Es al reves que en el
      timeline de Hiero, donde el primero va al subtrack de mas abajo.
    - CON QUE PARAMETROS: la cadena corre en ACES2065-1, y el
      <cdlWorkingSpace> es la excepcion que saca al CDL a ACEScct.
      Ninguno de los dos es el scene_linear que trae el nodo por
      defecto. El <file> del LMT nombra el .clf a cargar, que entra
      y sale en ACES2065-1.

  Nodos que sabe crear:
    OCIOCDLTransform  <- el .cdl del plate (grade) o, si no llego, los
                         valores del CDL embebidos en el .amf
    OCIOFileTransform <- el .clf que nombra el .amf (LMT)
    OCIOFileTransform <- el .cube del shot, cuando no hay nada de lo anterior

  Si el shot no trae .amf se cae a un plan fijo por extension: un .cdl y
  un .clf, sin tocar el working space.

  Un .cube (LUT 1D/3D) es el LMT de los shows que no usan .amf ni .clf. Sin
  .amf, el plan fijo es: el .cdl suelto (si hay) y despues UN LMT, que es el
  .clf si existe y, si no, el .cube. Nunca un .clf y un .cube juntos: los dos
  son LMT y aplicarlos a la vez dobla el look. Con un .amf manda el .amf y el
  .cube no entra. Un .cube no trae metadata, asi que su working
  space sale del NOMBRE del archivo (ACEScct, ACEScc, ACEScg, AP1, ACES2065,
  AP0 o Linear) y, si no dice nada, es ACEScct, la convencion de los LMT en
  ACES. Con varios .cube se aplica el mismo criterio que con los .amf: se
  agrupan por plate y version, y si quedan varios un cartel pregunta. Detalle
  y motivos en docs/Docu_ApplyAMF.md.

  Flujo:
    1. Ruta del .nk abierto -> carpeta del shot (la que tiene _input).
    2. <shot>/_input/Look_Files/
    3. Barrido de .amf, agrupados POR PLATE. Un shot suele tener un .amf
       por plate y varias versiones de cada uno; se ofrece la version
       mas alta de cada plate.
    4. Cartel para elegir el plate (si hay mas de uno).
    5. Cartel para elegir que hacer con la cadena.
    6. Crear los nodos, setear sus knobs e insertarlos debajo del nodo
       seleccionado.

  Ejemplo de estructura esperada:
    T:/VFX-PROJA/101/PROJA_1013_0800_VND/_input/Look_Files/
        PROJA_1013_0800_VND_aPlate_v001.amf
        PROJA_1013_0800_VND_aPlate_v001.cdl
        PROJA_1013_0800_VND_cbPlate_v004.amf
        PROJA_1013_0800_VND_cbPlate_v004.cdl

  v0.20: Un .amf con dos CDL (dos nodos de grade en Resolve) carga cada uno
         de su .cdl: se buscan los .cdl del plate (el hermano y los
         '_02', '_03'...) y cada CDL toma el que tiene sus mismos valores.
         Antes los dos cargaban el .cdl hermano y el segundo grade quedaba
         igual al primero. Un .clf que el .amf nombra y no llego ya no se
         reemplaza por otro que el .amf nombra en otro paso (el LMT entraba
         dos veces): solo se reemplaza si hay exactamente un archivo de esa
         extension que el .amf no nombra; si no, el paso no se crea y el
         cartel dice "Missing file" con el nombre. El cartel final tiene
         jerarquia (_cartel, _html_cartel): cabecera en blanco semibold,
         cada aviso con rotulo en el color de warning, el nombre del archivo
         destacado y la explicacion en gris, y el pie atenuado; sin la
         sangria rara de antes.
  v0.19: Si el .amf pide un CDL y no llego el .cdl, se arma el
         OCIOCDLTransform con los valores embebidos en el .amf (slope,
         offset, power, saturation; read_from_file apagado), en el working
         space que declara el .amf, y un cartel avisa que salio del .amf y que
         hay que chequearlo contra el EditRef. Con .cdl y CDL embebido
         distintos se usa el .cdl y se avisa. Un CDL o un LUT que no se puede
         crear sube al cartel en vez de quedar solo en el log.
         El gamut del EXR sale de las CROMATICIDADES del header y el
         acesImageContainerFlag queda de respaldo: ERSO entrega EXR ACEScg
         con el flag en 1 y la v0.18 los pasaba a ACES2065-1, que matchea peor
         con el EditRef. Un EXR AP1 leido como ACES2065-1 vuelve a ACEScg.
  v0.18: Si el Read del que cuelga la cadena lee un EXR ACES2065-1 (AP0 en el
         header) con otro colorspace, lo pasa a ACES2065-1 dentro del mismo
         Undo y lo avisa en un cartel. Con el default scene_linear (ACEScg en
         los configs ACES) el plate entraba con el gamut equivocado y el CDL no
         matcheaba. No toca un Read en raw ni uno cuyo header no diga AP0.
  v0.17: Un .csp en Look_Files tiene prioridad sobre todo lo demas: si
         existe, la cadena es ese .csp solo, en un OCIOFileTransform con
         interpolation linear y working space ACEScg fijos, y no se busca
         .amf, .cdl, .clf ni .cube. Con varios .csp se agrupan por version y,
         si quedan varios, el cartel de eleccion pregunta, como con los .cube.
  v0.16: Con un .cdl suelto y un .cube se aplican LOS DOS (CDL arriba, LMT
         abajo). Antes el .cube solo entraba si Look_Files no tenia ningun
         .cdl, .clf ni .amf. Ahora el plan fijo sin .amf es .cdl + LMT, donde
         el LMT es el .clf y, si no hay, el .cube; nunca los dos. Con .amf no
         cambia nada.
  v0.15: Acepta un .cube en Look_Files como look del shot (LMT en un
         OCIOFileTransform), cuando el shot no trae .amf, .cdl ni .clf. El
         working space sale del nombre del archivo o, sin pista, es ACEScct.
         El cartel de "Nothing to apply" nombra tambien .cube.
         Dos .cube se agrupan por el nombre ENTERO sin el _vNNN final (no por
         el token anterior, que no es un plate): Preview_LMT_v001 y
         Final_LMT_v001 son LUT distintos. match_colorspace_option devuelve
         el nombre corto del colorspace (lo anterior al TAB del enum) y no la
         cadena entera: con la entera, en los configs OCIO v2 de Foundry el
         nodo quedaba con error y el look sin aplicar (tambien .clf y .cdl);
         los alias de aces_1.2 quedan al final. Un nodo que queda con error
         (archivo vacio, corrupto o inexistente) sube al cartel de "NOT
         correct" en vez de pasar en silencio.
  v0.14: Sin nada seleccionado en el Node Graph ya no cuelga la cadena de un
         nodo seleccionado adentro de un grupo o gizmo, que nuke.selectedNode()
         devolvia: crea el NoOp en el cursor (LGA_ToolPackB_Selection).
  v0.13: Los textos visibles dicen "AMF" y no "Apply AMF", como la
         entrada del menu. Incluye el nombre del undo, que es lo que se
         lee en el Edit del host. El nombre del modulo y el key del menu
         NO cambian: el key es el que mira Enable Tools contra el
         Enabled.ini, y renombrarlo daria la tool por deshabilitada en
         toda instalacion que ya la tenga configurada.
  v0.12: El .clf del LMT pasa a procesarse en ACES2065-1. El nodo quedaba
         con su default `scene_linear`, que no es un espacio sino un ROL
         del config OCIO, y en los configs ACES apunta a ACEScg (AP1); el
         .clf entra y sale en AP0, asi que recibia el gamut equivocado. La
         cadena de un .amf corre en ACES2065-1 y el <cdlWorkingSpace> del
         CDL es la EXCEPCION, no la regla. Ademas el matcheo contra el enum
         del knob deja afuera los ROLES, y si el config no expone el espacio
         pedido eso sube a un cartel en vez de quedar en un WARN del log.
         Mismo criterio que Apply AMF de HieroTools.
  v0.11: La cadena se INSERTA en el stream en vez de quedar suelta al
         costado. Antes se creaban los nodos desconectados y ademas
         apilados hacia arriba, que en Nuke es al reves del sentido del
         flujo. Ahora sigue la convencion de las otras tools de build del
         pack (LGA_build_Grade): cuelga del nodo seleccionado, apila hacia
         abajo, le reconecta el input al nodo que venia debajo en la misma
         columna, y centra la cadena en el hueco. Sin seleccion crea un
         NoOp temporal en la posicion del cursor, como hace esa tool. La
         cadena de Input Process sigue yendo suelta, que es lo que
         corresponde: no cuelga del arbol del comp.
  v0.10: Version inicial.
____________________________________________________________________

"""

import math
import os
import re
import xml.etree.ElementTree as ET

import nuke
from LGA_ToolPackB_Selection import selected_node as graph_selected_node

# ============================
# Configuracion
# ============================

DEBUG = False

# Nombres de carpeta donde viven los archivos de look, colgando del shot.
INPUT_DIR_NAME = "_input"
LOOK_DIR_NAME = "Look_Files"

# El espacio en el que corre la cadena de un .amf.
#
# La pipeline ACES que describe un .amf opera en ACES2065-1, y por eso el CDL
# necesita declarar su <cdlWorkingSpace>: salirse a ACEScct es la EXCEPCION,
# no la regla. Un lookTransform que no declara nada corre en ACES2065-1.
#
# Sin esto, el nodo se queda con su default `scene_linear`, que es un ROL del
# config OCIO y no un espacio: en los configs ACES apunta a ACEScg (AP1). Un
# .clf de LMT entra y sale en AP0 -lo declara en su propio InputDescriptor y
# arranca con una matriz AP0 a AP1-, asi que alimentarlo con AP1 le mete una
# conversion de gamut de mas y corre la LUT sobre datos que no le corresponden.
#
# El knob no dice "la entrada esta en", dice "aplicalo en": el nodo convierte
# de scene_linear a este espacio, aplica el archivo y vuelve. Por eso pedir
# ACES2065-1 es correcto sea cual sea el working space del script.
AMF_WORKING_SPACE = "ACES2065-1"

# Plan de respaldo, para cuando el shot no trae .amf. Mismo orden que el .amf
# de referencia: primero el grade, despues el LMT.
FALLBACK_EFFECTS = (
    {"type": "OCIOCDLTransform", "extension": ".cdl"},
    {"type": "OCIOFileTransform", "extension": ".clf"},
)

# Un .cube es un LUT 1D/3D pelado: no trae metadata, ni siquiera dice en que
# espacio de color espera su entrada. Se deduce del nombre del archivo y, sin
# pista, se asume ACEScct, que es la convencion de los LMT de ACES (un LMT en
# un OCIOFileTransform con working space ACEScct es la forma en que el estudio
# arma el look del shot). El nombre que se pide es el LOGICO ('ACEScct'): el
# nombre real del colorspace lo resuelve match_colorspace_option contra el
# config OCIO activo, porque cambia de config en config ('ACEScct' a secas o
# 'ACES - ACEScct').
CUBE_EXTENSION = ".cube"
CUBE_DEFAULT_SPACE = "ACEScct"

# Pista del nombre -> espacio logico. 'linear' se lee como lineal ACES (AP0),
# no como cualquier lineal: el .cube de un LMT de ACES que dice 'Linear' habla
# de ACES2065-1. Los lookahead evitan que 'acescc' matchee adentro de
# 'acescct' y que 'linear' matchee adentro de 'nonlinear'.
_CUBE_SPACE_HINTS = {
    "acescct": "ACEScct",
    "acescc": "ACEScc",
    "acescg": "ACEScg",
    "ap1": "ACEScg",
    "aces2065": "ACES2065-1",
    "ap0": "ACES2065-1",
    "linear": "ACES2065-1",
}
_CUBE_SPACE_RE = re.compile(
    r"(?<![a-z0-9])(%s)(?![a-z])"
    % "|".join(sorted(_CUBE_SPACE_HINTS, key=len, reverse=True))
)

# Un .csp (LUT de Cinespace) en Look_Files es el look completo del shot y le
# gana a todo: si hay uno, se carga ese solo y no se busca .amf, .cdl, .clf ni
# .cube. Decision de Lega: los shows que mandan .csp lo arman para correr en
# ACEScg con interpolacion lineal, asi que esos dos valores van fijos y no se
# deducen del nombre como en el .cube.
CSP_EXTENSION = ".csp"
CSP_WORKING_SPACE = "ACEScg"
CSP_INTERPOLATION = "linear"

# La corrida SIEMPRE deja su log, este o no prendido el debug por consola. Sin
# esto la tool es una caja negra: si no hace nada, no hay donde mirar por que.
LOG_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "logs", "DebugPy_LGA_ApplyAMF.log"
)

_LOG_LINES = []


def debug_print(*message):
    """Acumula para el .log y, si DEBUG, ademas escribe en la consola."""
    linea = " ".join(str(m) for m in message)
    _LOG_LINES.append(linea)
    if DEBUG:
        print(linea)


def _volcar_log():
    """Escribe el log de la corrida, pisando el anterior. Nunca rompe la tool."""
    try:
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        with open(LOG_PATH, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("\n".join(_LOG_LINES) + "\n")
    except Exception:
        pass
    del _LOG_LINES[:]


# ============================
# Helpers genericos
# ============================


def _find_subdir(parent_dir, wanted_name):
    """Busca una subcarpeta por nombre sin distinguir mayusculas.

    En Windows daria igual, pero este repo tambien corre en macOS, donde el
    filesystem si distingue.
    """
    if not parent_dir or not os.path.isdir(parent_dir):
        return None
    wanted = wanted_name.lower()
    try:
        for entry in os.scandir(parent_dir):
            if entry.is_dir() and entry.name.lower() == wanted:
                return entry.path
    except OSError as e:
        debug_print("  [WARN] No se pudo listar '%s': %s" % (parent_dir, e))
    return None


def _local_tag(element):
    """Nombre del tag sin el namespace.

    Los XML de ACES declaran namespace (urn:ampas:aces:amf:v2.0,
    urn:ASC:CDL:v1.01), asi que los tags vienen como '{urn:...}lookTransform'.
    """
    return element.tag.split("}")[-1]


def _normalize(text):
    """Deja solo letras y numeros en minuscula, para comparar nombres de espacios."""
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def _slash(path):
    """Barras hacia adelante, que es lo que espera Nuke en los knobs de archivo."""
    return re.sub(r"[\\/]+", "/", str(path))


# ============================
# Resolucion de rutas
# ============================


def get_script_path():
    """Ruta del .nk abierto, o None si el script nunca se guardo."""
    try:
        name = nuke.root().name()
    except Exception as e:
        debug_print("  [WARN] No se pudo leer el nombre del script: %s" % e)
        return None
    if not name or name == "Root":
        return None
    return _slash(name)


def resolve_shot_dir(script_path):
    """Carpeta del shot a partir de la ruta del .nk.

    Se sube por la ruta hasta el primer directorio que tenga `_input` adentro.
    Se hace por ESTRUCTURA y no por nombre a proposito: el .nk puede estar
    nombrado con otro vendor code que la carpeta del shot (por ejemplo un
    ..._SUP_comp_v012.nk dentro de PROYECTO_1029_0100_BOA), asi que matchear
    por nombre daria falso negativo.
    """
    if not script_path:
        return None

    current = os.path.dirname(_slash(script_path))
    while current and current != os.path.dirname(current):
        if _find_subdir(current, INPUT_DIR_NAME):
            return _slash(current)
        current = os.path.dirname(current)

    return None


def resolve_look_dir(shot_dir):
    """<shot>/_input/Look_Files"""
    if not shot_dir:
        return None
    input_dir = _find_subdir(shot_dir, INPUT_DIR_NAME)
    if not input_dir:
        debug_print("  [ERROR] No existe '%s' en %s" % (INPUT_DIR_NAME, shot_dir))
        return None
    look_dir = _find_subdir(input_dir, LOOK_DIR_NAME)
    if not look_dir:
        debug_print("  [ERROR] No existe '%s' en %s" % (LOOK_DIR_NAME, input_dir))
        return None
    return _slash(look_dir)


def find_look_file(look_dir, extension, quiet=False):
    """El unico archivo de esa extension en la carpeta de look.

    Solo se usa para el plan de respaldo (shots sin .amf) y para buscar un
    .clf suelto. Cuando hay .amf, los archivos se resuelven contra el nombre
    del .amf elegido, que es mucho mas preciso.
    """
    if not look_dir:
        return None

    try:
        candidates = sorted(
            entry.path
            for entry in os.scandir(look_dir)
            if entry.is_file() and entry.name.lower().endswith(extension)
        )
    except OSError as e:
        debug_print("  [ERROR] No se pudo listar '%s': %s" % (look_dir, e))
        return None

    if not candidates:
        if not quiet:
            debug_print("  [ERROR] No hay ningun '*%s' en %s" % (extension, look_dir))
        return None

    if len(candidates) > 1:
        debug_print(
            "  [AVISO] Hay %d archivos '%s', se usa el primero: %s"
            % (len(candidates), extension, os.path.basename(candidates[0]))
        )

    return _slash(candidates[0])


# ============================
# Barrido de plates
# ============================

# Nombre tipico: PROYECTO_SEQ_SHOT_VENDOR_aPlate_v001.amf. El plate es el
# anteultimo bloque y la version el ultimo. Se acepta cualquier token de
# plate (aPlate, bPlate, cbPlate, gpPlate...) porque cada proyecto usa los
# suyos, y se agrupa sin distinguir mayusculas: el mismo shot puede traer
# 'cbPlate' en un archivo y 'cbPLATE' en otro.
_PLATE_RE = re.compile(r"^(?P<base>.*)_(?P<plate>[A-Za-z0-9]+)_v(?P<version>\d+)$")


def parse_plate_name(basename):
    """Devuelve (plate, version) del nombre de archivo, o (None, None)."""
    stem = os.path.splitext(basename)[0]
    match = _PLATE_RE.match(stem)
    if not match:
        return None, None
    return match.group("plate"), int(match.group("version"))


_LUT_VERSION_RE = re.compile(r"^(?P<base>.+)_v(?P<version>\d+)$", re.IGNORECASE)


def parse_lut_name(basename):
    """Devuelve (nombre sin version, version) de un .cube, o (None, None).

    A diferencia de un .amf, el token que precede a '_vNNN' NO identifica un
    plate: en 'PROJA_Preview_LMT_v001.cube' y 'PROJA_Final_LMT_v001.cube' los
    dos terminan en 'LMT' y son LUT distintos. Por eso la clave de agrupado es el
    nombre ENTERO sin el '_vNNN' final: las versiones de un mismo LUT colapsan
    en una entrada y dos LUT distintos quedan separados para el cartel.
    """
    stem = os.path.splitext(basename)[0]
    match = _LUT_VERSION_RE.match(stem)
    if not match:
        return None, None
    return match.group("base"), int(match.group("version"))


def scan_look_entries(look_dir, extension):
    """Los archivos de esa extension, agrupados por plate y con la version mas alta.

    Un shot tipico trae un .amf por version de cada plate
    (aPlate_v001, cbPlate_v001..v004). Ofrecer las cinco versiones no ayuda:
    lo que se aplica es el plate, y de cada plate la ultima version. Los
    archivos cuyo nombre no matchea el patron se ofrecen igual, cada uno como
    su propia entrada, para no esconderlos.

    Sirve para .amf, .cube y .csp. En un .amf el token anterior a '_vNNN' es el
    plate; en un LUT (.cube, .csp) se agrupa por el nombre entero sin el
    '_vNNN' final (ver parse_lut_name).

    Devuelve una lista de dicts {plate, version, path, name}, ordenada por
    nombre de plate.
    """
    if not look_dir:
        return []

    try:
        amf_files = [
            entry.path
            for entry in os.scandir(look_dir)
            if entry.is_file() and entry.name.lower().endswith(extension)
        ]
    except OSError as e:
        debug_print("  [ERROR] No se pudo listar '%s': %s" % (look_dir, e))
        return []

    por_plate = {}
    sueltos = []
    for path in sorted(amf_files):
        nombre = os.path.basename(path)
        if extension in (CUBE_EXTENSION, CSP_EXTENSION):
            plate, version = parse_lut_name(nombre)
        else:
            plate, version = parse_plate_name(nombre)
        if plate is None:
            sueltos.append(
                {
                    "plate": os.path.splitext(nombre)[0],
                    "version": None,
                    "path": _slash(path),
                    "name": nombre,
                }
            )
            continue
        clave = plate.lower()
        anterior = por_plate.get(clave)
        if anterior is None or version > anterior["version"]:
            por_plate[clave] = {
                "plate": plate,
                "version": version,
                "path": _slash(path),
                "name": nombre,
            }

    entradas = sorted(por_plate.values(), key=lambda e: e["plate"].lower())
    entradas.extend(sueltos)
    return entradas


def scan_amf_entries(look_dir):
    """Los .amf de la carpeta (ver scan_look_entries)."""
    return scan_look_entries(look_dir, ".amf")


def read_cccid(cdl_path):
    """Atributo id del primer <ColorCorrection> del .cdl.

    Es lo que el OCIOCDLTransform espera en el knob cccid para elegir que
    correccion aplicar dentro del archivo. No se arma con el nombre del
    plate: el archivo puede declarar otra version que la media.
    """
    try:
        root = ET.parse(cdl_path).getroot()
    except Exception as e:
        debug_print("  [WARN] No se pudo parsear el .cdl: %s" % e)
        return None

    ids = [
        element.get("id")
        for element in root.iter()
        if _local_tag(element) == "ColorCorrection" and element.get("id")
    ]

    if not ids:
        debug_print("  [WARN] El .cdl no declara ningun ColorCorrection id")
        return None

    if len(ids) > 1:
        debug_print("  [INFO] El .cdl tiene %d ids, se usa el primero" % len(ids))
    return ids[0]


# ============================
# Lectura del .amf
# ============================


def _target_space_from_transform_id(transform_id):
    """Espacio destino de un ACEScsc.

    'urn:ampas:aces:transformId:v1.5:ACEScsc.Academy.ACES_to_ACEScct.a1.0.3'
    devuelve 'ACEScct'.
    """
    if not transform_id:
        return None
    match = re.search(r"ACES_to_([A-Za-z0-9]+)", transform_id)
    return match.group(1) if match else None


def _target_space_from_description(description):
    """Espacio destino de una descripcion tipo 'ACES2065-1 to ACEScct'."""
    if not description or " to " not in description:
        return None
    return description.split(" to ")[-1].strip() or None


def _floats(text, cantidad):
    """'1.0 0.9 0.8' -> (1.0, 0.9, 0.8), o None si no son `cantidad` numeros.

    NaN e infinito no cuentan como numeros: un CDL con eso no es un grade.
    """
    try:
        valores = tuple(float(v) for v in (text or "").split())
    except ValueError:
        return None
    if any(math.isnan(v) or math.isinf(v) for v in valores):
        return None
    return valores if len(valores) == cantidad else None


def _read_embedded_cdl(element):
    """Los valores del CDL que el .amf trae ADENTRO del <lookTransform>.

    El AMF v2 lleva el grade entero embebido (<cdl:SOPNode> y <cdl:SatNode>),
    asi que el .cdl suelto es una COPIA de lo mismo, redondeada a 4 decimales
    (medido en ERSO: 1.04151 en el .amf, 1.0415 en el .cdl). Cuando el .cdl no
    llega, estos valores alcanzan para armar el nodo.

    Devuelve {slope, offset, power, saturation} o None si falta o no se puede
    leer alguno. La saturacion es opcional en el estandar: sin SatNode (o con
    el tag vacio) vale 1. Si el elemento trae mas de un SOPNode se usa el
    PRIMERO, que es el que leen los lectores de CDL, y queda en el log.
    """
    crudos = {}
    repetidos = set()
    for child in element.iter():
        tag = _local_tag(child).lower()
        if tag in ("slope", "offset", "power", "saturation"):
            if tag in crudos:
                repetidos.add(tag)
                continue
            crudos[tag] = (child.text or "").strip()
    if repetidos:
        debug_print(
            "  [AVISO] El CDL trae mas de un %s: se usa el primero."
            % ", ".join(sorted(repetidos))
        )
    if not crudos.get("saturation"):
        crudos.pop("saturation", None)

    valores = {}
    for clave in ("slope", "offset", "power"):
        terna = _floats(crudos.get(clave), 3)
        if terna is None:
            debug_print(
                "  [WARN] El CDL embebido en el .amf no trae un %s valido: %r"
                % (clave, crudos.get(clave))
            )
            return None
        valores[clave] = terna

    if "saturation" in crudos:
        sat = _floats(crudos["saturation"], 1)
        if sat is None:
            debug_print(
                "  [WARN] El CDL embebido en el .amf no trae una saturation valida: %r"
                % crudos["saturation"]
            )
            return None
        valores["saturation"] = sat[0]
    else:
        valores["saturation"] = 1.0
    return valores


def read_cdl_file_values(cdl_path, cccid=None):
    """Los valores de un <ColorCorrection> de un .cdl, mismo formato que arriba.

    Con `cccid`, el de ese id: es el que va a cargar el nodo, asi que la
    comparacion con el .amf tiene que ser contra ese y no contra el primero.
    Sin `cccid` (o si no aparece), el primero.
    """
    try:
        root = ET.parse(cdl_path).getroot()
    except Exception as e:
        debug_print("  [WARN] No se pudo parsear el .cdl: %s" % e)
        return None
    correcciones = [
        element for element in root.iter() if _local_tag(element) == "ColorCorrection"
    ]
    if not correcciones:
        return None
    if cccid:
        for element in correcciones:
            if element.get("id") == cccid:
                return _read_embedded_cdl(element)
    return _read_embedded_cdl(correcciones[0])


# Tolerancia para comparar el .cdl con el CDL embebido. El .cdl viene redondeado
# a 4 decimales (error maximo 0.00005); una diferencia de 0.0005 ya es otro grade.
_CDL_TOLERANCIA = 5e-4


def cdl_values_differ(a, b):
    """True si dos juegos de valores de CDL no son el mismo grade."""
    for clave in ("slope", "offset", "power"):
        for va, vb in zip(a[clave], b[clave]):
            if abs(va - vb) > _CDL_TOLERANCIA:
                return True
    return abs(a["saturation"] - b["saturation"]) > _CDL_TOLERANCIA


def _fmt_cdl(valores):
    """Texto corto de un CDL para el log."""
    return "slope=%s offset=%s power=%s sat=%s" % (
        " ".join("%g" % v for v in valores["slope"]),
        " ".join("%g" % v for v in valores["offset"]),
        " ".join("%g" % v for v in valores["power"]),
        "%g" % valores["saturation"],
    )


def _read_look_transform(element):
    """Interpreta un <lookTransform> del .amf.

    Devuelve un dict con lo que se pudo reconocer: si es el CDL (trae
    cdlWorkingSpace), si es un LMT de archivo (trae file), y si ya viene
    aplicado en el plate.
    """
    info = {
        "applied": (element.get("applied") or "").strip().lower() == "true",
        "description": None,
        "working_space": None,
        "file": None,
        "has_cdl": False,
        "cdl_values": None,
    }

    for child in element.iter():
        tag = _local_tag(child)
        text = (child.text or "").strip() if child.text else ""

        if tag == "description" and not info["description"]:
            info["description"] = text
        elif tag == "file" and text:
            info["file"] = text
        elif tag in ("SOPNode", "SatNode", "SATNode", "cdlWorkingSpace"):
            info["has_cdl"] = True

    if info["has_cdl"]:
        info["cdl_values"] = _read_embedded_cdl(element)

    # El working space del CDL: se prefiere el transformId, que es estructurado.
    for child in element.iter():
        if _local_tag(child) != "toCdlWorkingSpace":
            continue
        for sub in child.iter():
            sub_tag = _local_tag(sub)
            sub_text = (sub.text or "").strip() if sub.text else ""
            if sub_tag == "transformId":
                info["working_space"] = _target_space_from_transform_id(sub_text)
            elif sub_tag == "description" and not info["working_space"]:
                info["working_space"] = _target_space_from_description(sub_text)

    return info


def read_amf(amf_path):
    """Lee el .amf y devuelve la lista de <lookTransform> en orden de cadena."""
    try:
        root = ET.parse(amf_path).getroot()
    except Exception as e:
        debug_print("  [WARN] No se pudo parsear el .amf: %s" % e)
        return []

    return [
        _read_look_transform(element)
        for element in root.iter()
        if _local_tag(element) == "lookTransform"
    ]


def _agregar(lista, texto):
    """Suma un texto para el usuario sin repetirlo."""
    if texto not in lista:
        lista.append(texto)


def cdl_candidates(amf_path):
    """Las correcciones de los .cdl del mismo plate que el .amf, en orden.

    Un .amf puede pedir mas de un CDL (dos nodos de grade en Resolve), y cada
    uno llega en su propio .cdl con sufijo: 'SHOT_aPlate_v001.cdl' y
    'SHOT_aPlate_v001_02.cdl' (medido en ERSO_1071_0100). Entran el hermano
    exacto del .amf y los que empiezan con su nombre + '_', sin distinguir
    mayusculas; el hermano va primero y el resto por nombre.

    Devuelve una entrada por cada <ColorCorrection> de cada archivo:
    {path, cccid, values}. Un .cdl que no se puede leer queda con cccid y
    values en None, para que igual cuente como "llego pero esta roto".
    """
    carpeta = os.path.dirname(amf_path)
    base = os.path.splitext(os.path.basename(amf_path))[0].lower()
    archivos = []
    try:
        for entry in os.scandir(carpeta):
            if not entry.is_file():
                continue
            nombre, ext = os.path.splitext(entry.name)
            nombre = nombre.lower()
            if ext.lower() != ".cdl":
                continue
            if nombre == base or nombre.startswith(base + "_"):
                archivos.append((nombre != base, nombre, _slash(entry.path)))
    except OSError as e:
        debug_print("  [ERROR] No se pudo listar '%s': %s" % (carpeta, e))
        return []

    candidatos = []
    for _no_es_hermano, _nombre, path in sorted(archivos):
        try:
            root = ET.parse(path).getroot()
        except Exception as e:
            debug_print("  [WARN] No se pudo parsear %s: %s" % (os.path.basename(path), e))
            candidatos.append({"path": path, "cccid": None, "values": None})
            continue
        correcciones = [
            element for element in root.iter() if _local_tag(element) == "ColorCorrection"
        ]
        if not correcciones:
            candidatos.append({"path": path, "cccid": None, "values": None})
            continue
        for element in correcciones:
            candidatos.append(
                {
                    "path": path,
                    "cccid": element.get("id"),
                    "values": _read_embedded_cdl(element),
                }
            )
    return candidatos


def _elegir_cdl(embebido, candidatos, usados):
    """El .cdl que corresponde a un CDL del .amf. Devuelve (candidato, por_valores).

    Con valores embebidos manda el que tiene LOS MISMOS valores: es la unica
    forma segura de saber cual de los .cdl es cual cuando el .amf pide dos. Si
    ninguno coincide, el siguiente sin usar, en orden (y el llamador avisa). Un
    .cdl ya asignado a otro CDL del mismo .amf no se vuelve a usar: antes el
    segundo CDL cargaba el mismo archivo que el primero.
    """
    libres = [c for c in candidatos if (c["path"], c["cccid"]) not in usados]
    if embebido:
        for candidato in libres:
            if candidato["values"] and not cdl_values_differ(embebido, candidato["values"]):
                return candidato, True
    return (libres[0], False) if libres else (None, False)


def _cdl_spec(index, amf_path, info, notas, avisos, usados=None):
    """El eslabon CDL de un <lookTransform>, o None si no se puede armar.

    Prioridad: el .cdl del plate que coincide con los valores embebidos en el
    .amf; sin coincidencia, el siguiente .cdl sin usar (ver _elegir_cdl); y si
    no queda ninguno o no se puede leer, los valores embebidos en el .amf. Si se
    usa un .cdl que no dice lo mismo que el .amf, se avisa: alguien tiene que
    mirar cual es el bueno.

    `usados` es el set de (path, cccid) ya asignados a CDL anteriores del mismo
    .amf; se le agrega el elegido.
    """
    if usados is None:
        usados = set()
    espacio = info["working_space"] or AMF_WORKING_SPACE
    embebido = info.get("cdl_values")
    nombre_amf = os.path.basename(amf_path)
    candidato, por_valores = _elegir_cdl(embebido, cdl_candidates(amf_path), usados)
    cdl_path = candidato["path"] if candidato else None

    if cdl_path:
        usados.add((candidato["path"], candidato["cccid"]))
        cccid = candidato["cccid"]
        del_archivo = candidato["values"]
        if por_valores:
            debug_print(
                "    %d. [INFO] %s coincide con los valores del CDL del .amf"
                % (index, os.path.basename(cdl_path))
            )
        if del_archivo is None and embebido:
            # Un .cdl que no se puede leer deja al nodo con error; los valores
            # del .amf son el mismo grade y si se pueden usar.
            debug_print(
                "    %d. [AVISO] %s no se puede leer: se usan los valores del .amf."
                % (index, os.path.basename(cdl_path))
            )
            _agregar(
                notas,
                "%s could not be read, so the CDL was taken from the values "
                "inside %s (working space %s).\nCheck the result against the "
                "EditRef." % (os.path.basename(cdl_path), nombre_amf, espacio),
            )
            return _spec_cdl_embebido(index, info, embebido, espacio)

        debug_print(
            "    %d. [APLICAR] CDL -> %s (working space: %s)"
            % (index, os.path.basename(cdl_path), info["working_space"] or "sin declarar")
        )
        if embebido and del_archivo and cdl_values_differ(embebido, del_archivo):
            debug_print("       [AVISO] El .cdl y el CDL del .amf NO coinciden:")
            debug_print("         .cdl : %s" % _fmt_cdl(del_archivo))
            debug_print("         .amf : %s" % _fmt_cdl(embebido))
            # Es una nota y no un aviso de "NOT correct": la cadena quedo bien
            # armada con el .cdl, lo que hay es una duda sobre cual vale.
            _agregar(
                notas,
                "%s and the CDL inside %s have different values.\nThe .cdl was "
                "used: check the result against the EditRef."
                % (os.path.basename(cdl_path), nombre_amf),
            )
        return {
            "type": "OCIOCDLTransform",
            "file": cdl_path,
            "cccid": cccid,
            "working_space": espacio,
            "label": "CDL",
        }

    if embebido:
        _agregar(
            notas,
            "%s asks for a CDL that has no .cdl file in Look_Files, so it was "
            "taken from the values inside the .amf (working space %s).\n"
            "Check the result against the EditRef." % (nombre_amf, espacio),
        )
        return _spec_cdl_embebido(index, info, embebido, espacio)

    debug_print(
        "    %d. [ERROR] El .amf pide un CDL, no queda .cdl del plate y no trae "
        "valores embebidos" % index
    )
    _agregar(
        avisos,
        "%s asks for a CDL, but there is no .cdl file and the .amf does not "
        "carry the CDL values: the CDL was NOT created" % nombre_amf,
    )
    return None


def _spec_cdl_embebido(index, info, embebido, espacio):
    """El eslabon CDL armado con los valores del .amf, sin archivo."""
    debug_print(
        "    %d. [APLICAR] CDL embebido en el .amf (working space: %s)"
        % (index, info["working_space"] or "sin declarar")
    )
    debug_print("         %s" % _fmt_cdl(embebido))
    return {
        "type": "OCIOCDLTransform",
        "file": None,
        "cdl_values": embebido,
        "cccid": None,
        "working_space": espacio,
        "label": "CDL\n(from AMF)",
    }


def _lmt_de_reemplazo(look_dir, extension, nombrados):
    """Un archivo que pueda ser el LUT que el .amf nombra y no llego.

    Solo vale si en la carpeta hay EXACTAMENTE uno de esa extension que el .amf
    no nombre en ningun paso: es el caso de un LUT renombrado al entregarlo. Un
    archivo que el .amf ya nombra es otro paso de la cadena (el LMT del show,
    por ejemplo) y usarlo aca lo aplicaria dos veces. Con varios candidatos no
    hay forma de saber cual es, y tampoco se adivina.
    """
    try:
        candidatos = sorted(
            entry.path
            for entry in os.scandir(look_dir)
            if entry.is_file()
            and entry.name.lower().endswith(extension.lower())
            and entry.name.lower() not in nombrados
        )
    except OSError as e:
        debug_print("  [ERROR] No se pudo listar '%s': %s" % (look_dir, e))
        return None
    if len(candidatos) > 1:
        debug_print(
            "  [AVISO] Hay %d '%s' que el .amf no nombra: no se adivina cual es"
            % (len(candidatos), extension)
        )
        return None
    return _slash(candidatos[0]) if candidatos else None


def build_effect_plan(look_dir, amf_path=None, cube_path=None, notas=None, avisos=None):
    """Arma la lista de nodos a crear, en orden.

    Con .amf: se respeta el orden y el applied de cada lookTransform, y se
    toman working space y nombre de archivo de ahi. Cada CDL toma el .cdl
    del plate con sus mismos valores (_cdl_spec, _elegir_cdl) y, si no queda
    ninguno, los valores del CDL embebidos en el .amf. Sin .amf: plan fijo por extension (.cdl + LMT,
    donde el LMT es el .clf o, si no hay, el `cube_path`).

    `notas` y `avisos` son listas opcionales donde se juntan los textos para el
    usuario: `notas` es informacion (el CDL salio del .amf) y `avisos` es algo
    que quedo mal o sin hacer.
    """
    if notas is None:
        notas = []
    if avisos is None:
        avisos = []
    if not amf_path:
        debug_print("  [AVISO] El shot no trae .amf: se usa el plan fijo por extension.")
        return _fallback_plan(look_dir, cube_path)

    debug_print("  amf                  : %s" % amf_path)
    look_transforms = read_amf(amf_path)
    if not look_transforms:
        debug_print("  [AVISO] El .amf no declara lookTransform: se usa el plan fijo.")
        return _fallback_plan(look_dir)

    plan = []
    # Los archivos que el .amf nombra en algun paso: ninguno puede hacer de
    # reemplazo de otro que falta (el LMT entraba dos veces en ERSO_1071_0100).
    nombrados = set(
        info["file"].lower() for info in look_transforms if info["file"]
    )
    cdl_usados = set()
    for index, info in enumerate(look_transforms, start=1):
        etiqueta = info["description"] or "<sin descripcion>"

        if info["applied"]:
            debug_print("    %d. [YA APLICADO] %s" % (index, etiqueta))
            continue

        if info["has_cdl"]:
            spec = _cdl_spec(index, amf_path, info, notas, avisos, cdl_usados)
            if spec:
                plan.append(spec)
            continue

        if info["file"]:
            # El .amf nombra el archivo; se resuelve contra la carpeta de look.
            lmt_path = os.path.join(look_dir, info["file"])
            if not os.path.isfile(lmt_path):
                debug_print(
                    "    %d. [AVISO] El .amf nombra '%s' y no esta en la carpeta"
                    % (index, info["file"])
                )
                lmt_path = _lmt_de_reemplazo(
                    look_dir, os.path.splitext(info["file"])[1], nombrados
                )
                if not lmt_path:
                    debug_print(
                        "    %d. [ERROR] No hay otro archivo de esa extension que "
                        "pueda ser el que falta: el paso NO se crea" % index
                    )
                    _agregar(
                        avisos,
                        aviso_estructurado(
                            "Missing file",
                            info["file"],
                            "The .amf asks for it, but it is not in Look_Files.\n"
                            "That step was not created: ask for the file and "
                            "run AMF again.",
                        ),
                    )
                    continue
                debug_print(
                    "    %d. [AVISO] Se usa en su lugar %s, el unico de esa "
                    "extension que el .amf no nombra" % (index, os.path.basename(lmt_path))
                )
                _agregar(
                    notas,
                    "%s asks for %s, which is not in Look_Files.\n%s was used "
                    "instead: check the result against the EditRef."
                    % (os.path.basename(amf_path), info["file"], os.path.basename(lmt_path)),
                )
            lmt_path = _slash(lmt_path)
            espacio_lmt = info["working_space"] or AMF_WORKING_SPACE
            debug_print(
                "    %d. [APLICAR] LMT -> %s (working space: %s)"
                % (index, os.path.basename(lmt_path), espacio_lmt)
            )
            plan.append(
                {
                    "type": "OCIOFileTransform",
                    "file": lmt_path,
                    "cccid": None,
                    "working_space": espacio_lmt,
                    "label": "LMT",
                }
            )
            continue

        # Transforms que el .amf declara solo por transformId (built-in del
        # config OCIO, sin archivo). No se pueden cargar en un nodo de archivo.
        debug_print("    %d. [SALTEADO] Sin archivo asociado: %s" % (index, etiqueta))

    return plan


def _fallback_plan(look_dir, cube_path=None):
    """Plan fijo por extension, para shots sin .amf.

    El plan es el .cdl suelto (si hay) y despues UN LMT: el .clf si existe y,
    si no, el `cube_path` que le pasa el llamador (el .cube ya elegido). Nunca
    los dos: un .clf y un .cube son ambos el LMT del shot y aplicar los dos
    dobla el look.

    Sin .amf el unico working space que se puede afirmar es el del .clf: un LMT
    de ACES entra y sale en ACES2065-1 por convencion, y el archivo mismo lo
    declara. El del .cdl queda sin tocar a proposito: un .cdl suelto puede estar
    hecho para ACEScct, ACEScc o lineal, y no hay de donde saberlo. Adivinarlo
    seria peor que dejar el default y que el log lo diga.
    """
    plan = []
    for spec in FALLBACK_EFFECTS:
        file_path = find_look_file(look_dir, spec["extension"])
        if not file_path:
            continue
        es_cdl = spec["type"] == "OCIOCDLTransform"
        plan.append(
            {
                "type": spec["type"],
                "file": file_path,
                "cccid": read_cccid(file_path) if es_cdl else None,
                "working_space": None if es_cdl else AMF_WORKING_SPACE,
                "label": "CDL" if es_cdl else "LMT",
            }
        )

    hay_lmt = any(spec["type"] == "OCIOFileTransform" for spec in plan)
    if cube_path and not hay_lmt:
        plan.append(cube_spec(cube_path))
    elif cube_path:
        debug_print(
            "  [INFO] Hay .clf y .cube: los dos son LMT, se usa el .clf y el .cube "
            "se ignora."
        )
    return plan


# ============================
# .cube como look del shot
# ============================


def has_look_file(look_dir, extension):
    """True si la carpeta trae al menos un archivo de esa extension."""
    if not look_dir:
        return False
    try:
        for entry in os.scandir(look_dir):
            if entry.is_file() and entry.name.lower().endswith(extension):
                return True
    except OSError as e:
        debug_print("  [WARN] No se pudo listar '%s': %s" % (look_dir, e))
    return False


def cube_working_space(cube_path):
    """Espacio de color en el que corre el .cube. Devuelve (espacio, origen).

    Un .cube no declara su espacio de entrada, asi que se lee del nombre
    (ACEScct, ACEScc, ACEScg, AP1, ACES2065, AP0, Linear; sin distinguir
    mayusculas ni exigir un separador concreto) y, sin pista, se asume
    CUBE_DEFAULT_SPACE. Si el nombre trae mas de un espacio ('ACEScg_to_ACEScct')
    gana el PRIMERO, que por convencion es el de entrada, y queda avisado en el
    log. El espacio devuelto es el nombre logico: configure_node lo resuelve
    contra el config OCIO real.

    `origen` es 'nombre' o 'default', para el log.
    """
    stem = os.path.splitext(os.path.basename(cube_path))[0].lower()
    hallados = [m.group(1) for m in _CUBE_SPACE_RE.finditer(stem)]
    if not hallados:
        return CUBE_DEFAULT_SPACE, "default"

    espacios = []
    for pista in hallados:
        espacio = _CUBE_SPACE_HINTS[pista]
        if espacio not in espacios:
            espacios.append(espacio)
    if len(espacios) > 1:
        debug_print(
            "  [AVISO] El nombre del .cube menciona varios espacios (%s): "
            "se usa el primero." % ", ".join(espacios)
        )
    return espacios[0], "nombre"


def pick_lut(look_dir, extension=CUBE_EXTENSION):
    """Elige el LUT (.cube o .csp) a usar. Devuelve (ruta, cancelado).

    Con uno solo no se pregunta. Con varios se agrupan por nombre y version
    (scan_look_entries) y, si queda mas de uno, se reutiliza el cartel de
    eleccion de los .amf. Sin ninguno de esa extension devuelve (None, False).
    """
    entradas = scan_look_entries(look_dir, extension)
    debug_print("  %s encontrados    : %d" % (extension, len(entradas)))
    for entrada in entradas:
        debug_print("      %s (v%s)" % (entrada["plate"], entrada["version"]))
    if not entradas:
        return None, False
    if len(entradas) == 1:
        debug_print("  [INFO] Un solo %s, se usa sin preguntar." % extension)
        return entradas[0]["path"], False

    from LGA_ApplyAMF_Dialogs import pick_plate

    elegido = pick_plate(None, entradas, extension=extension)
    if elegido is None:
        debug_print("  [INFO] El usuario cancelo la eleccion del %s." % extension)
        return None, True
    debug_print("  [INFO] %s elegido: %s" % (extension, elegido["name"]))
    return elegido["path"], False


def csp_spec(csp_path):
    """El .csp como unico eslabon: OCIOFileTransform en ACEScg, interpolacion lineal."""
    debug_print(
        "    [APLICAR] CSP -> %s (working space: %s, interpolation: %s, fijos)"
        % (os.path.basename(csp_path), CSP_WORKING_SPACE, CSP_INTERPOLATION)
    )
    return {
        "type": "OCIOFileTransform",
        "file": _slash(csp_path),
        "cccid": None,
        "working_space": CSP_WORKING_SPACE,
        "interpolation": CSP_INTERPOLATION,
        "label": "LUT",
    }


def cube_spec(cube_path):
    """El .cube como eslabon LMT: un OCIOFileTransform con su working space."""
    espacio, origen = cube_working_space(cube_path)
    debug_print(
        "    [APLICAR] LUT -> %s (working space: %s, segun %s)"
        % (os.path.basename(cube_path), espacio, origen)
    )
    return {
        "type": "OCIOFileTransform",
        "file": _slash(cube_path),
        "cccid": None,
        "working_space": espacio,
        "label": "LMT",
    }


# ============================
# Creacion de nodos
# ============================


def _set_knob(node, knob_name, value):
    """setValue con log. True si se pudo."""
    try:
        node[knob_name].setValue(value)
        debug_print("    [OK] %s = %r" % (knob_name, value))
        return True
    except Exception as e:
        debug_print("    [ERROR] No se pudo setear %s: %s" % (knob_name, e))
        return False


def match_colorspace_option(node, knob_name, wanted):
    """Encuentra en el enum del knob la opcion que corresponde a `wanted`.

    El nombre exacto del espacio depende del OCIO config del proyecto: el
    mismo ACEScct puede figurar como 'ACEScct' o 'ACES - ACEScct'. Por eso no
    se hardcodea el string, se busca contra las opciones reales del knob.

    Cada opcion del enum de Nuke 17 trae el nombre del colorspace seguido de
    campos separados por TAB: en aces_1.2 'ACES - ACEScct<TAB>Colorspaces/ACES/ACES -
    ACEScct', y en los configs v2 de Foundry (fn-nuke_cg-config-v2.2.0_aces-v1.3,
    studio v2.2.0, los v3.0.0 de ACES 2.0) 'ACEScct<TAB>Colorspaces/ACES/ACEScct<TAB><TAB>ACES -
    ACEScct,acescct_ap1'. El knob ACEPTA la cadena entera, pero el nodo queda con
    hasError=True y el LUT no se aplica (pixel 0.0), sin ningun aviso. Lo valido
    es SOLO el primer campo, asi que se matchea contra el y se devuelve ese.
    """
    if not wanted:
        return None

    try:
        options = list(node[knob_name].values())
    except Exception as e:
        debug_print("    [WARN] No se pudieron leer las opciones de %s: %s" % (knob_name, e))
        return None

    target = _normalize(wanted)

    # Cada opcion es (cadena entera, nombre corto). El nombre corto es lo que va
    # antes del primer TAB; sin TAB (otras versiones de Nuke) es la cadena entera
    # y todo sigue como antes. Se matchea contra el nombre corto y no contra la
    # cadena larga: esa trae la ruta y los alias del colorspace, y 'acescc'
    # aparece adentro de los de 'ACEScct'. Se DEVUELVE el corto.
    pares = [(str(o), str(o).split("\t")[0]) for o in options]

    # Los alias van al final. aces_1.2 trae una familia 'Utility/Aliases' con
    # nombres en minuscula ('acescct', 'acescg'...) que son colorspaces validos
    # pero no son el nombre del espacio: con el matcheo por nombre corto ganarian
    # por igualdad exacta y el nodo quedaria con 'acescct' en vez de
    # 'ACES - ACEScct'. Solo se usan si nada mas sirve.
    sin_alias = [par for par in pares if "/aliases/" not in par[0].lower()]

    # Tres pasadas: primero los espacios nombrados DIRECTO (sin alias), despues
    # los demas sin alias, y recien al final todo. Los ROLES del config aparecen
    # en versiones viejas del enum con formato 'scene_linear (ACES - ACEScg)' y son
    # una INDIRECCION: pidiendo ACES2065-1 matchean 'ACES - ACES2065-1' y
    # 'default (ACES - ACES2065-1)', y cual gana depende del orden del enum. La
    # segunda pasada no es un adorno: hay colorspaces directos con parentesis en
    # su propio nombre -en aces_1.2 hay 34, del tipo 'Input - ARRI - V3 LogC
    # (EI160) - Wide Gamut'-, y descartarlos de una dejaria sin resolver a quien
    # pida uno de esos. Un rol o un alias solo gana si NADA directo sirve.
    directas = [par for par in sin_alias if "(" not in par[1]]

    for candidatas in (directas, sin_alias, pares):
        # De mas estricto a mas laxo. El orden importa: buscando 'ACEScc'
        # primero por igualdad y sufijo se evita que matchee 'ACEScct' por
        # contencion.
        for _entera, corto in candidatas:
            if _normalize(corto) == target:
                return corto
        for _entera, corto in candidatas:
            if _normalize(corto).endswith(target):
                return corto
        for _entera, corto in candidatas:
            if target in _normalize(corto):
                return corto

    debug_print("    [WARN] '%s' no figura entre las opciones de %s" % (wanted, knob_name))
    return None


def _spec_source(spec):
    """De donde salen los datos del eslabon, para el log y los carteles."""
    if spec.get("file"):
        return os.path.basename(str(spec["file"]))
    if spec.get("cdl_values"):
        return "CDL values from the .amf"
    return "<sin archivo>"


def _cdl_knobs_coinciden(node, valores):
    """True si slope, offset, power y saturation del nodo son los del CDL."""
    # Un knob de color en su default con los tres canales iguales devuelve UN
    # numero y no una lista (medido en Nuke 17: slope sin tocar lee 1.0). Se
    # expande a tres para comparar.
    def _terna(knob):
        valor = knob.value()
        if isinstance(valor, (int, float)):
            return (float(valor),) * 3
        return tuple(valor)

    try:
        leidos = {
            "slope": _terna(node["slope"]),
            "offset": _terna(node["offset"]),
            "power": _terna(node["power"]),
            "saturation": float(node["saturation"].value()),
            "read_from_file": bool(node["read_from_file"].value()),
        }
    except Exception as e:
        debug_print("    [ERROR] No se pudieron releer los knobs del CDL: %s" % e)
        return False
    if leidos["read_from_file"]:
        debug_print("    [ERROR] read_from_file quedo prendido.")
        return False
    for clave in ("slope", "offset", "power"):
        if len(leidos[clave]) != 3 or any(
            abs(a - b) > 1e-6 for a, b in zip(leidos[clave], valores[clave])
        ):
            debug_print("    [ERROR] %s quedo en %r" % (clave, leidos[clave]))
            return False
    if abs(leidos["saturation"] - valores["saturation"]) > 1e-6:
        debug_print("    [ERROR] saturation quedo en %r" % leidos["saturation"])
        return False
    return True


def configure_node(node, spec):
    """Carga el archivo de look y los parametros del .amf en el nodo.

    Devuelve (ok, motivo), donde `motivo` es el texto para el cartel del
    usuario cuando algo quedo mal, o None si salio todo bien.
    """
    if not node:
        debug_print("    [ERROR] No hay nodo que configurar.")
        return False, "the node could not be configured"

    ok = True
    motivo = None

    if spec["type"] == "OCIOCDLTransform" and spec.get("cdl_values"):
        # CDL embebido en el .amf: sin archivo, los valores van a mano en los
        # knobs. read_from_file en False es lo que hace que el nodo use slope,
        # offset, power y saturation y no un archivo.
        valores = spec["cdl_values"]
        cargado = _set_knob(node, "read_from_file", False)
        cargado = _set_knob(node, "slope", list(valores["slope"])) and cargado
        cargado = _set_knob(node, "offset", list(valores["offset"])) and cargado
        cargado = _set_knob(node, "power", list(valores["power"])) and cargado
        cargado = _set_knob(node, "saturation", valores["saturation"]) and cargado
        # Sin archivo el nodo nunca queda con hasError: si un setValue fallo o
        # el knob no tomo el valor, el nodo es una identidad que parece un CDL.
        # Se relee cada knob y, si no coincide, sube al cartel.
        if cargado:
            cargado = _cdl_knobs_coinciden(node, valores)
        if not cargado:
            debug_print("    [ERROR] %s no quedo con los valores del CDL." % node.name())
            motivo = "%s could not take the CDL values from the .amf" % node.name()
            ok = False
    elif spec["type"] == "OCIOCDLTransform":
        # read_from_file va PRIMERO: con el knob en False, file y cccid quedan
        # deshabilitados y el nodo ignora el archivo.
        ok = _set_knob(node, "read_from_file", True) and ok
        ok = _set_knob(node, "file", spec["file"]) and ok
        if spec.get("cccid"):
            ok = _set_knob(node, "cccid", spec["cccid"]) and ok
        else:
            debug_print("    [WARN] Sin cccid: el nodo toma la primera correccion del archivo.")
    else:
        ok = _set_knob(node, "file", spec["file"]) and ok
        if spec.get("interpolation"):
            ok = _set_knob(node, "interpolation", spec["interpolation"]) and ok

    # El working space sale del .amf, o de AMF_WORKING_SPACE si el .amf no lo
    # declara. El default del nodo, `scene_linear`, es un rol que en los configs
    # ACES cae en ACEScg: no es el espacio en el que corre la cadena.
    wanted = spec.get("working_space")
    if wanted:
        opcion = match_colorspace_option(node, "working_space", wanted)
        if opcion:
            ok = _set_knob(node, "working_space", opcion) and ok
        else:
            # NO es cosmetico y no puede pasar en silencio: el nodo se queda en
            # `scene_linear`, que en los configs ACES es ACEScg, y el archivo de
            # look termina corriendo sobre el gamut equivocado. La cadena queda
            # creada pero MAL, asi que el motivo sube al cartel. Un resultado
            # incorrecto informado como exito es el peor final.
            debug_print(
                "    [ERROR] El OCIO config del script no expone '%s': el "
                "working_space queda en el default del nodo y el look sale mal."
                % wanted
            )
            motivo = "the project OCIO config has no '%s' colorspace" % wanted
            ok = False

    # Un archivo vacio, corrupto o inexistente deja el nodo con error y sin
    # ningun aviso: los setValue de arriba salen bien igual, porque el knob
    # acepta cualquier ruta. Se mira DESPUES de configurar todo.
    try:
        con_error = bool(node.hasError())
    except Exception as e:
        con_error = False
        debug_print("    [WARN] No se pudo leer hasError del nodo: %s" % e)
    if con_error:
        origen = _spec_source(spec)
        debug_print(
            "    [ERROR] El nodo %s quedo con error: no pudo cargar '%s'."
            % (node.name(), origen)
        )
        aviso_archivo = "%s could not load '%s'" % (node.name(), origen)
        motivo = aviso_archivo if not motivo else "%s\n    %s" % (motivo, aviso_archivo)
        ok = False

    return ok, motivo


def create_chain(plan, label_suffix=None, avisos=None):
    """Crea los nodos del plan, configurados, sin posicionar ni conectar.

    Los nodos se crean con nuke.nodes.<Clase>() y no con nuke.createNode():
    createNode engancha el nodo a lo que este seleccionado -y aca la
    conexion la maneja el llamador, que sabe donde va la cadena- y ademas
    abre el panel de propiedades de cada uno.

    Devuelve la lista de nodos creados, en el orden del plan. El orden del
    plan es el de la cadena: el primero se aplica primero, o sea que va
    ARRIBA en el Node Graph.

    `avisos` es una lista opcional donde se juntan los motivos por los que un
    nodo quedo mal configurado, para mostrarlos DESPUES en un solo cartel. Un
    motivo repetido no se agrega dos veces: las dos cadenas -la del comp y la
    del Input Process- salen del MISMO plan, asi que fallarian por lo mismo y
    verlo duplicado no aporta.
    """
    nodos = []
    for spec in plan:
        debug_print("\n  --- %s ---" % spec["type"])
        debug_print("    archivo   : %s" % (spec["file"] or _spec_source(spec)))
        if spec.get("cccid"):
            debug_print("    cccid     : %s" % spec["cccid"])
        try:
            node = getattr(nuke.nodes, spec["type"])()
        except Exception as e:
            debug_print("    [ERROR] No se pudo crear el nodo: %s" % e)
            continue

        _ok, motivo = configure_node(node, spec)
        if motivo and avisos is not None and motivo not in avisos:
            avisos.append(motivo)

        etiqueta = spec.get("label") or ""
        if label_suffix:
            etiqueta = ("%s\n%s" % (etiqueta, label_suffix)).strip()
        if etiqueta:
            _set_knob(node, "label", etiqueta)

        nodos.append(node)

    return nodos


def connect_chain(nodos):
    """Encadena los nodos entre si: el primero del plan alimenta al segundo.

    La cadena queda armada pero sin input externo, lista para engancharla a
    mano donde corresponda.
    """
    for anterior, siguiente in zip(nodos, nodos[1:]):
        try:
            siguiente.setInput(0, anterior)
        except Exception as e:
            debug_print("  [WARN] No se pudo conectar %s: %s" % (siguiente.name(), e))


def assign_input_process(node):
    """Asigna el nodo como Input Process de todos los Viewers. True si pudo.

    Se le prende ademas el flag de Input Process al Viewer: sin eso el nodo
    queda asignado pero apagado, y la tool parece no haber hecho nada.
    """
    asignado = False
    for viewer in nuke.allNodes("Viewer"):
        try:
            viewer["input_process_node"].setValue(node.name())
            try:
                viewer["input_process"].setValue(True)
            except Exception:
                pass
            asignado = True
            debug_print(
                "  [OK] %s asignado como Input Process en %s"
                % (node.name(), viewer.name())
            )
        except Exception as e:
            debug_print("  [WARN] No se pudo asignar el Input Process: %s" % e)
    if not asignado:
        debug_print("  [WARN] No hay ningun Viewer al que asignarle el Input Process.")
    return asignado


# ============================
# Posicion en el Node Graph
# ============================


# Las mismas medidas que usan las tools de build del pack
# (LGA_ToolPack/py/LGA_build_Grade.py). Van iguales a proposito: la cadena
# que arma esta tool tiene que quedar con el mismo aire que las demas.
DISTANCIA_X = 130
DISTANCIA_Y = 20


def _simulate_dag_click():
    """Click sintetico en el DAG, en la posicion del cursor.

    Es el truco que usa LGA_build_Grade para que el NoOp temporal nazca
    donde el usuario esta mirando y no en el 0,0 del Node Graph. El import
    de Qt va adentro de la funcion para que este modulo se pueda importar
    -y testear- sin PySide.
    """
    try:
        from LGA_QtAdapter_ToolPackB import QtGui, QtWidgets, QtCore

        widget = QtWidgets.QApplication.widgetAt(QtGui.QCursor.pos())
        if not widget:
            return
        local_pos = widget.mapFromGlobal(QtGui.QCursor.pos())
        for tipo in (
            QtCore.QEvent.MouseButtonPress,
            QtCore.QEvent.MouseButtonRelease,
        ):
            evento = QtGui.QMouseEvent(
                tipo,
                local_pos,
                QtCore.Qt.LeftButton,
                QtCore.Qt.LeftButton,
                QtCore.Qt.NoModifier,
            )
            QtWidgets.QApplication.sendEvent(widget, evento)
    except Exception as e:
        debug_print("  [WARN] No se pudo simular el click en el DAG: %s" % e)


def get_anchor_node():
    """El nodo del que cuelga la cadena. Devuelve (nodo, noop_temporal).

    Mismo contrato que get_selected_node() de LGA_build_Grade: si no hay
    nada seleccionado se crea un NoOp en la posicion del cursor para tener
    de donde colgar, y el llamador lo borra al terminar.
    """
    try:
        node = graph_selected_node()
        debug_print("  ancla                : %s (%s)" % (node.name(), node.Class()))
        return node, None
    except ValueError:
        _simulate_dag_click()
        no_op = nuke.createNode("NoOp")
        debug_print("  ancla                : <nada seleccionado>, NoOp temporal")
        return no_op, no_op


def find_next_node_in_column(current_node, tolerance_x=120):
    """El primer nodo que esta DEBAJO del ancla en la misma columna.

    Es el que hay que reconectar para que la cadena quede INSERTADA en el
    stream y no colgando al costado. Copiado de LGA_build_Grade para que las
    dos tools decidan igual que es "la misma columna".
    """
    cx = current_node.xpos() + (current_node.screenWidth() / 2)
    cy = current_node.ypos() + (current_node.screenHeight() / 2)

    siguiente = None
    distancia_min = float("inf")

    for node in nuke.allNodes():
        if node is current_node or node.Class() in ("Root", "BackdropNode"):
            continue
        nx = node.xpos() + (node.screenWidth() / 2)
        ny = node.ypos() + (node.screenHeight() / 2)
        if abs(nx - cx) <= tolerance_x and ny > cy:
            distancia = ny - cy
            if 0 < distancia < distancia_min:
                distancia_min = distancia
                siguiente = node

    if siguiente:
        debug_print(
            "  siguiente en columna : %s (%s)" % (siguiente.name(), siguiente.Class())
        )
    else:
        debug_print("  siguiente en columna : <ninguno>")
    return siguiente


def insert_chain(nodos, anchor, es_noop=False):
    """Cuelga la cadena del ancla, la apila hacia abajo y la mete en el stream.

    En Nuke el flujo va de arriba hacia abajo, asi que el PRIMER eslabon del
    plan -el que el .amf aplica primero- va pegado al ancla y los siguientes
    van bajando. Es al reves que en el timeline de Hiero, donde el primero
    queda en el subtrack de mas abajo.

    Si debajo del ancla habia otro nodo alimentado por el, se le reconecta el
    input al ULTIMO de la cadena: la cadena queda INSERTADA y no colgando al
    costado, que es lo que hacen el resto de las tools de build del pack.
    """
    if not nodos:
        return

    siguiente = find_next_node_in_column(anchor)

    # Apilado hacia abajo, centrado en el ancla.
    y = anchor.ypos() + anchor.screenHeight() + DISTANCIA_Y
    if es_noop:
        # El NoOp es un nodo fantasma que se borra enseguida: sin este ajuste
        # la cadena queda flotando su alto mas abajo de donde apunta el cursor.
        y = anchor.ypos() + anchor.screenHeight() - DISTANCIA_Y * 2
    for node in nodos:
        node.setXpos(
            int(
                anchor.xpos()
                + (anchor.screenWidth() // 2)
                - (node.screenWidth() // 2)
            )
        )
        node.setYpos(int(y))
        y += node.screenHeight() + DISTANCIA_Y

    # Conexiones: ancla -> primero -> ... -> ultimo -> lo que venia abajo.
    try:
        nodos[0].setInput(0, anchor)
    except Exception as e:
        debug_print("  [WARN] No se pudo conectar la cadena al ancla: %s" % e)
    connect_chain(nodos)

    if siguiente is not None:
        _centrar_en_el_hueco(nodos, anchor, siguiente)
        for i in range(siguiente.inputs()):
            if siguiente.input(i) is anchor:
                siguiente.setInput(i, nodos[-1])
                debug_print(
                    "  [OK] %s ahora toma su input de %s"
                    % (siguiente.name(), nodos[-1].name())
                )
                break


def _centrar_en_el_hueco(nodos, anchor, siguiente):
    """Centra la cadena en el espacio libre entre el ancla y el nodo de abajo.

    Mismo criterio que LGA_build_Grade: si entra, se centra; si no entra, se
    prioriza que el primer eslabon quede pegado al ancla y la cadena se pasa
    hacia abajo lo que haga falta.
    """
    hueco_arriba = anchor.ypos() + anchor.screenHeight()
    hueco_abajo = siguiente.ypos()
    hueco = hueco_abajo - hueco_arriba

    alto = (nodos[-1].ypos() + nodos[-1].screenHeight()) - nodos[0].ypos()

    if alto <= hueco:
        destino = hueco_arriba + (hueco - alto) / 2
    else:
        destino = hueco_arriba + DISTANCIA_Y

    offset = int(destino - nodos[0].ypos())
    debug_print(
        "  hueco=%d alto_cadena=%d offset=%d" % (hueco, alto, offset)
    )
    # Solo se sube: en un hueco grande no hay por que empujar la cadena.
    if offset < 0:
        for node in nodos:
            node.setYpos(node.ypos() + offset)


# ============================
# Colorspace del Read del plate
# ============================

# Cromaticidades AP0 y AP1 (rojo, verde, azul; el punto blanco es el mismo y no
# hace falta). Un EXR declara las suyas en el header.
#
# Las cromaticidades MANDAN sobre el acesImageContainerFlag. Hay shows que
# entregan EXR ACEScg (cromaticidades AP1) con el flag en 1, que por estandar
# significa AP0: medido en ERSO (dailies Sony Venice, 2026-11), contra el
# EditRef el plate leido como ACEScg + CDL da 0.0029 de error medio en Rec.709
# y leido como ACES2065-1 da 0.0078, con el rojo corrido +0.014. El flag es una
# etiqueta que el software de dailies pone por costumbre; las cromaticidades
# describen los numeros. El flag solo decide si el header no trae cromaticidades.
_AP0_PRIMARIES = (0.7347, 0.2653, 0.0, 1.0, 0.0001, -0.0770)
_AP1_PRIMARIES = (0.713, 0.293, 0.165, 0.830, 0.128, 0.044)
_AP0_TOLERANCIA = 1e-3
AP1_WORKING_SPACE = "ACEScg"

# Cuantos nodos se sube por el input 0 buscando el Read. Alcanza para un ancla
# que cuelga de un Reformat, un Crop o un Dot; mas arriba ya no es "el plate".
_MAX_SUBIDA_READ = 25


def find_upstream_read(anchor):
    """El Read del que viene el ancla, subiendo por el input 0. None si no hay."""
    node = anchor
    for _ in range(_MAX_SUBIDA_READ):
        if node is None:
            return None
        if node.Class() == "Read":
            return node
        try:
            node = node.input(0)
        except Exception:
            return None
    return None


def _coinciden(valores, referencia):
    return all(abs(v - ref) <= _AP0_TOLERANCIA for v, ref in zip(valores, referencia))


def exr_gamut(read):
    """Gamut del EXR segun su header: 'AP0', 'AP1' o None si no se puede saber.

    Primero las cromaticidades; el acesImageContainerFlag solo si el header no
    las trae (ver el comentario de _AP0_PRIMARIES).
    """
    try:
        metadata = read.metadata() or {}
    except Exception as e:
        debug_print("  [WARN] No se pudo leer la metadata de %s: %s" % (read.name(), e))
        return None

    flag = None
    try:
        crudo = metadata.get("exr/acesImageContainerFlag")
        flag = int(crudo) if crudo is not None else None
    except (TypeError, ValueError):
        flag = None

    chroma = metadata.get("exr/chromaticities")
    valores = []
    if chroma is not None:
        try:
            valores = [float(v) for v in chroma][: len(_AP0_PRIMARIES)]
        except (TypeError, ValueError):
            valores = []

    if len(valores) == len(_AP0_PRIMARIES):
        if _coinciden(valores, _AP0_PRIMARIES):
            return "AP0"
        if _coinciden(valores, _AP1_PRIMARIES):
            if flag == 1:
                debug_print(
                    "  [INFO] %s: el header trae acesImageContainerFlag=1 pero "
                    "cromaticidades AP1. Mandan las cromaticidades: es ACEScg."
                    % read.name()
                )
            return "AP1"
        # Ni AP0 ni AP1 (un Rec.709 que el software escribe por default, por
        # ejemplo): no describen un gamut ACES, asi que decide el flag, como
        # antes de mirar las cromaticidades.
        debug_print(
            "  [INFO] %s: cromaticidades que no son AP0 ni AP1, decide el flag (%s)."
            % (read.name(), flag)
        )

    if flag == 1:
        return "AP0"
    return None


def fix_read_colorspace(anchor):
    """Deja el Read del plate leyendo el EXR en el gamut que dice su header.

    Un Read que se quedo en el default (`scene_linear`, que en los configs ACES
    es ACEScg) lee un EXR AP0 como si fuera AP1: los colores salen corridos
    ANTES del CDL y ningun look matchea. Al reves pasa lo mismo: un EXR ACEScg
    leido como ACES2065-1 tambien sale corrido. Dos casos se corrigen:

      - header AP0 y el Read en otra cosa  -> ACES2065-1
      - header AP1 y el Read en ACES2065-1 -> ACEScg

    El gamut sale de exr_gamut (cromaticidades primero, el flag solo de
    respaldo). No se toca un Read en `raw` (es una decision del usuario) ni uno
    cuyo header no permita saber el gamut.

    Devuelve (nota, aviso): `nota` es el texto para el usuario si se cambio el
    Read; `aviso`, si habia que cambiarlo y no se pudo. Los dos pueden ser None.
    """
    read = find_upstream_read(anchor)
    if read is None:
        debug_print("  read del plate       : <ninguno arriba del ancla>")
        return None, None
    debug_print("  read del plate       : %s" % read.name())

    try:
        if read["raw"].value():
            debug_print("  [INFO] %s esta en raw: no se toca su colorspace." % read.name())
            return None, None
    except Exception:
        pass

    gamut = exr_gamut(read)
    actual = str(read["colorspace"].value())
    en_ap0 = "aces20651" in _normalize(actual)

    if gamut == "AP0":
        if en_ap0:
            debug_print("  [OK] %s ya esta en %s." % (read.name(), actual))
            return None, None
        deseado, nombre_gamut = AMF_WORKING_SPACE, "ACES2065-1"
    elif gamut == "AP1" and en_ap0:
        # Un EXR ACEScg leido como ACES2065-1: es el error que dejaba la v0.18
        # de esta tool en los shows con el flag mal puesto. Se deshace. Si el
        # Read esta en cualquier otro espacio (el default scene_linear, que en
        # los configs ACES ya es ACEScg) no se toca.
        deseado, nombre_gamut = AP1_WORKING_SPACE, "ACEScg"
    else:
        debug_print(
            "  [INFO] %s: header %s, colorspace '%s': no se toca."
            % (read.name(), gamut or "sin gamut reconocible", actual)
        )
        return None, None

    opcion = match_colorspace_option(read, "colorspace", deseado)
    if not opcion:
        debug_print(
            "  [ERROR] %s es %s y el config no expone ese colorspace."
            % (read.name(), nombre_gamut)
        )
        return None, (
            "%s is an %s EXR but the project OCIO config has no "
            "'%s' colorspace to read it with" % (read.name(), nombre_gamut, deseado)
        )

    if not _set_knob(read, "colorspace", opcion):
        return None, "%s could not be set to '%s'" % (read.name(), opcion)

    debug_print("  [OK] %s: colorspace '%s' -> '%s'" % (read.name(), actual, opcion))
    return (
        "%s was reading an %s EXR as '%s'.\nIt is now set to '%s'."
        % (read.name(), nombre_gamut, actual, opcion)
    ), None


# ============================
# Entrada
# ============================


def _aviso(titulo, texto):
    """Cartel de aviso del pack, con fallback al de Nuke."""
    debug_print("[AVISO AL USUARIO] %s" % texto)
    try:
        from LGA_UI_MessageBox_ToolPackB import show_warning

        show_warning(None, titulo, texto)
    except Exception as e:
        debug_print("  [WARN] No se pudo mostrar el cartel: %s" % e)
        nuke.message(texto)


def aviso_estructurado(rotulo, dato, detalle):
    """Un aviso que el cartel muestra en tres niveles.

    `rotulo` dice que paso ("Missing file"), `dato` es lo que el usuario tiene
    que leer o pedir (el nombre del archivo) y `detalle` explica el efecto y que
    hacer. Los avisos que son una frase suelta siguen siendo str.
    """
    return {"rotulo": rotulo, "dato": dato, "detalle": detalle}


def _aviso_plano(aviso):
    """Un aviso en una linea de texto, para el log y el fallback de Nuke."""
    if isinstance(aviso, dict):
        return "%s: %s - %s" % (
            aviso["rotulo"],
            aviso["dato"],
            aviso["detalle"].replace("\n", " "),
        )
    return aviso


def _texto_plano(cabecera, avisos=(), notas=(), pie=None):
    """El mismo contenido del cartel, sin formato."""
    bloques = [cabecera] + [_aviso_plano(a) for a in avisos] + list(notas)
    if pie:
        bloques.append(pie)
    return "\n\n".join(b for b in bloques if b)


def _html_cartel(cabecera, avisos=(), notas=(), pie=None):
    """El cartel con jerarquia: que paso, cada problema, y que hacer.

    Cabecera en blanco semibold; cada aviso estructurado con el rotulo en el
    color de warning, el dato (el nombre del archivo) en blanco semibold y el
    detalle en el gris del cuerpo; los avisos de una frase y las notas, en el
    gris del cuerpo; el pie, atenuado. Sin sangrias: el aire lo dan los
    margenes de cada parrafo.
    """
    import html as _html

    from LGA_UI_Style_ToolPackB import Color, semibold_css

    def esc(texto):
        return _html.escape(texto).replace("\n", "<br>")

    def parrafo(contenido, color, abajo, fuerte=False):
        estilo = "margin:0 0 %dpx 0; color:%s;" % (abajo, color)
        if fuerte:
            estilo += " " + semibold_css()
        return '<p style="%s">%s</p>' % (estilo, contenido)

    partes = [parrafo(esc(cabecera), Color.TEXT_STRONG, 16, fuerte=True)]
    for aviso in avisos:
        if isinstance(aviso, dict):
            partes.append(parrafo(esc(aviso["rotulo"]), Color.WARNING_TEXT, 2, True))
            partes.append(parrafo(esc(aviso["dato"]), Color.TEXT_STRONG, 6, True))
            partes.append(parrafo(esc(aviso["detalle"]), Color.TEXT, 16))
        else:
            partes.append(parrafo(esc(aviso), Color.TEXT, 16))
    for nota in notas:
        partes.append(parrafo(esc(nota), Color.TEXT, 16))
    if pie:
        partes.append(parrafo(esc(pie), Color.TEXT_DIM, 0))
    return "".join(partes)


def _cartel(titulo, cabecera, avisos=(), notas=(), pie=None, tipo="warning"):
    """Muestra el cartel del pack (info o warning), con fallback al de Nuke."""
    plano = _texto_plano(cabecera, avisos, notas, pie)
    debug_print("[AVISO AL USUARIO] %s" % plano)
    try:
        from LGA_UI_MessageBox_ToolPackB import show_info, show_warning

        mostrar = show_warning if tipo == "warning" else show_info
        mostrar(None, titulo, _html_cartel(cabecera, avisos, notas, pie))
    except Exception as e:
        debug_print("  [WARN] No se pudo mostrar el cartel: %s" % e)
        nuke.message(plano)


def _plan_sin_csp(look_dir, notas=None, avisos=None):
    """El plan cuando Look_Files no trae .csp. Devuelve (plan, cancelado).

    Elige el .amf (por plate) o, sin .amf, el .cube que acompana al .cdl, y arma
    el plan con build_effect_plan. Puede abrir el cartel de eleccion. `notas` y
    `avisos` juntan los textos para el usuario (ver build_effect_plan).
    """
    # ---- Que plate ----
    entradas = scan_amf_entries(look_dir)
    debug_print("  amf encontrados      : %d" % len(entradas))
    for entrada in entradas:
        debug_print("      %s (v%s)" % (entrada["plate"], entrada["version"]))

    amf_path = None
    if len(entradas) == 1:
        # Un solo plate: no hay nada que preguntar.
        amf_path = entradas[0]["path"]
        debug_print("  [INFO] Un solo .amf, se usa sin preguntar.")
    elif len(entradas) > 1:
        from LGA_ApplyAMF_Dialogs import pick_plate

        elegido = pick_plate(None, entradas)
        if elegido is None:
            debug_print("  [INFO] El usuario cancelo la eleccion de plate.")
            return [], True
        amf_path = elegido["path"]
        debug_print("  [INFO] Plate elegido: %s" % elegido["name"])

    # El .cube es el LMT cuando no hay .amf (manda el .amf) ni .clf (el .clf y el
    # .cube son los dos LMT: se aplica uno solo, y el .clf gana). Se elige ACA y
    # no adentro del plan porque con varios .cube puede abrir el cartel de
    # eleccion. Con un .amf cuyo plan queda vacio (todo ya aplicado) NO se cae al
    # .cube: el .amf manda y dice que no hay nada que hacer.
    cube_path = None
    if not entradas:
        if has_look_file(look_dir, ".clf"):
            if has_look_file(look_dir, CUBE_EXTENSION):
                debug_print("  [INFO] Hay .clf y .cube: se usa el .clf como LMT.")
        else:
            cube_path, cancelado = pick_lut(look_dir, CUBE_EXTENSION)
            if cancelado:
                return [], True

    debug_print("  [PLAN SEGUN EL AMF]")
    return build_effect_plan(look_dir, amf_path, cube_path, notas, avisos), False


def _main_interno():
    debug_print("=" * 70)
    debug_print("  LGA_ApplyAMF - cadena de color segun el .amf del shot")
    debug_print("=" * 70)

    titulo = "AMF"

    script_path = get_script_path()
    debug_print("  script               : %s" % script_path)
    if not script_path:
        _aviso(
            titulo,
            "The script has not been saved yet.\n\n"
            "AMF finds the shot from the .nk path, so the script has to "
            "live inside the shot folder first.",
        )
        return

    shot_dir = resolve_shot_dir(script_path)
    debug_print("  shot dir             : %s" % shot_dir)
    if not shot_dir:
        _aviso(
            titulo,
            "Could not resolve the shot folder from the script path:\n\n"
            "%s\n\n"
            "AMF walks up the path looking for a folder that contains "
            "'%s'." % (script_path, INPUT_DIR_NAME),
        )
        return

    look_dir = resolve_look_dir(shot_dir)
    debug_print("  look dir             : %s" % look_dir)
    if not look_dir:
        _aviso(
            titulo,
            "There is no %s/%s folder in this shot:\n\n%s"
            % (INPUT_DIR_NAME, LOOK_DIR_NAME, shot_dir),
        )
        return

    # Los textos para el usuario se juntan desde el plan y se muestran en UN
    # cartel al final: `avisos` es lo que quedo mal o sin hacer, `notas` es
    # informacion (un Read corregido, un CDL que salio del .amf).
    avisos = []
    notas = []

    # ---- Un .csp le gana a todo ----
    # Si Look_Files trae un .csp, ese es el look del shot y se aplica solo: no
    # se mira ningun .amf, .cdl, .clf ni .cube.
    csp_path, cancelado = pick_lut(look_dir, CSP_EXTENSION)
    if cancelado:
        return
    if csp_path:
        debug_print("  [PLAN] Hay .csp: se usa solo ese, sin buscar nada mas.")
        plan = [csp_spec(csp_path)]
    else:
        plan, cancelado = _plan_sin_csp(look_dir, notas, avisos)
        if cancelado:
            return

    if not plan:
        _cartel(
            titulo,
            "Nothing to apply.",
            avisos,
            pie="The look files live in <shot>/%s/%s (.csp, .amf, .cdl, .clf "
            "and .cube)." % (INPUT_DIR_NAME, LOOK_DIR_NAME),
        )
        return

    # ---- Que hacer con la cadena ----
    from LGA_ApplyAMF_Dialogs import ask_actions

    acciones = ask_actions(None)
    if acciones is None:
        debug_print("  [INFO] El usuario cancelo la eleccion de acciones.")
        return
    crear_nodos, como_input_process = acciones
    debug_print(
        "  acciones             : crear=%s input_process=%s"
        % (crear_nodos, como_input_process)
    )

    # ---- Crear ----
    # Los motivos por los que un nodo queda mal configurado se suman a `avisos`
    # y se muestran en UN cartel al final, ya cerrado el Undo: primero se
    # termina el trabajo sobre el Node Graph, despues se le habla al usuario.
    nuke.Undo().begin("AMF")
    try:
        # El ancla se resuelve ANTES de deseleccionar: es el nodo seleccionado.
        anchor, no_op = get_anchor_node()

        # El Read del plate tiene que leer el EXR en el espacio en el que esta,
        # o la cadena corre sobre colores corridos. Va dentro del mismo Undo.
        if not no_op:
            nota, aviso = fix_read_colorspace(anchor)
            if nota:
                notas.append(nota)
            if aviso:
                avisos.append(aviso)

        for node in nuke.allNodes():
            try:
                node["selected"].setValue(False)
            except Exception:
                pass

        creados = []

        if crear_nodos:
            debug_print("\n[CADENA PARA EL COMP]")
            cadena = create_chain(plan, avisos=avisos)
            insert_chain(cadena, anchor, es_noop=bool(no_op))
            creados.extend(cadena)

        if como_input_process:
            debug_print("\n[CADENA DE INPUT PROCESS]")
            # Esta cadena va SUELTA a proposito: el Input Process no cuelga
            # del arbol del comp, lo lee el Viewer por su cuenta. Se planta a
            # la derecha del ancla para no encimarse con la otra.
            cadena_ip = create_chain(plan, label_suffix="Input Process", avisos=avisos)
            connect_chain(cadena_ip)
            x_ip = anchor.xpos() + DISTANCIA_X * 2
            y_ip = anchor.ypos() + anchor.screenHeight() + DISTANCIA_Y
            for node in cadena_ip:
                node.setXpos(int(x_ip))
                node.setYpos(int(y_ip))
                y_ip += node.screenHeight() + DISTANCIA_Y
            creados.extend(cadena_ip)
            if cadena_ip:
                # El ultimo del plan es el final de la cadena: ese es el que
                # ve el Viewer.
                assign_input_process(cadena_ip[-1])
            else:
                debug_print("  [ERROR] No se creo ningun nodo para el Input Process.")

        # El NoOp temporal se borra recien aca: hasta que la cadena no quedo
        # colgada de el, sigue siendo el ancla.
        if no_op:
            try:
                nuke.delete(no_op)
                debug_print("  [OK] NoOp temporal borrado.")
            except Exception as e:
                debug_print("  [WARN] No se pudo borrar el NoOp temporal: %s" % e)

        for node in creados:
            try:
                node["selected"].setValue(True)
            except Exception:
                pass

        debug_print("\n[LISTO] nodos creados: %d" % len(creados))
    finally:
        nuke.Undo().end()

    # La cadena quedo creada, pero si algun nodo no pudo tomar su working space
    # o no pudo cargar su archivo el look sale MAL. Callarlo es el peor final: el usuario ve los nodos en el
    # Node Graph y da por hecho que estan bien.
    if avisos:
        _cartel(
            titulo,
            "The color chain was created, but it is incomplete.",
            avisos,
            notas,
            pie="Check the nodes before using them: the look is not applied "
            "as intended.",
        )
    elif notas:
        # Se cambio un knob de un nodo que el usuario no eligio tocar: se avisa.
        _cartel(titulo, "The color chain was created.", notas=notas, tipo="info")


def main():
    """Punto de entrada de la tool. Siempre deja su log."""
    try:
        _main_interno()
    except Exception:
        import traceback

        debug_print("[ERROR NO CONTROLADO]\n%s" % traceback.format_exc())
        raise
    finally:
        _volcar_log()
