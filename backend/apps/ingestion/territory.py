"""Resuelve comunidad, provincia, isla y municipio a partir de los datos de una licitación.

El feed PLACSP trae `CountrySubentity` (nombre de la zona), `CountrySubentityCode`
(código NUTS) y `CityName` (ciudad). Esos valores no son homogéneos: mezclan
comunidades, provincias, islas y nombres con variantes ("Valencia/València",
"Comunidad de Madrid", "CiudadReal", "TARIFA"...). Este módulo normaliza los
nombres y busca con alias. Si no hay datos, intenta deducir el territorio del
nombre del órgano de contratación ("Ayuntamiento de Adeje", "Cabildo de Tenerife").
"""
import re
import unicodedata

from apps.territories.models import AutonomousCommunity, Island, Municipality, Province

# Códigos NUTS-3 de provincia -> nombre de la provincia en la base de datos.
NUTS_PROVINCE = {
    "ES111": "A Coruña", "ES112": "Lugo", "ES113": "Ourense", "ES114": "Pontevedra",
    "ES120": "Asturias", "ES130": "Cantabria",
    "ES211": "Álava", "ES212": "Gipuzkoa", "ES213": "Bizkaia", "ES220": "Navarra",
    "ES230": "La Rioja", "ES241": "Huesca", "ES242": "Teruel", "ES243": "Zaragoza",
    "ES300": "Madrid",
    "ES411": "Ávila", "ES412": "Burgos", "ES413": "León", "ES414": "Palencia",
    "ES415": "Salamanca", "ES416": "Segovia", "ES417": "Soria", "ES418": "Valladolid",
    "ES419": "Zamora",
    "ES421": "Albacete", "ES422": "Ciudad Real", "ES423": "Cuenca", "ES424": "Guadalajara",
    "ES425": "Toledo",
    "ES431": "Badajoz", "ES432": "Cáceres",
    "ES511": "Barcelona", "ES512": "Girona", "ES513": "Lleida", "ES514": "Tarragona",
    "ES521": "Alicante", "ES522": "Castellón", "ES523": "Valencia",
    "ES531": "Illes Balears", "ES532": "Illes Balears", "ES533": "Illes Balears",
    "ES611": "Almería", "ES612": "Cádiz", "ES613": "Córdoba", "ES614": "Granada",
    "ES615": "Huelva", "ES616": "Jaén", "ES617": "Málaga", "ES618": "Sevilla",
    "ES620": "Murcia", "ES630": "Ceuta", "ES640": "Melilla",
}

# Códigos NUTS-3 de isla -> isla. (En Canarias la provincia no tiene NUTS propio.)
NUTS_ISLAND = {
    "ES703": "El Hierro", "ES704": "Fuerteventura", "ES705": "Gran Canaria",
    "ES706": "La Gomera", "ES707": "La Palma", "ES708": "Lanzarote", "ES709": "Tenerife",
    "ES532": "Mallorca", "ES533": "Menorca",
}

# Códigos NUTS de comunidad (nivel 1 o 2) -> comunidad.
NUTS_COMMUNITY = {
    "ES11": "Galicia", "ES12": "Asturias", "ES13": "Cantabria", "ES21": "País Vasco",
    "ES22": "Navarra", "ES23": "La Rioja", "ES24": "Aragón", "ES3": "Madrid",
    "ES30": "Madrid", "ES41": "Castilla y León", "ES42": "Castilla-La Mancha",
    "ES43": "Extremadura", "ES51": "Cataluña", "ES52": "Comunitat Valenciana",
    "ES53": "Illes Balears", "ES61": "Andalucía", "ES62": "Región de Murcia",
    "ES63": "Ceuta", "ES64": "Melilla", "ES7": "Canarias", "ES70": "Canarias",
}

# Alias de nombres oficiales o históricos -> nombre en la base de datos.
ALIASES = {
    "vizcaya": "Bizkaia", "guipuzcoa": "Gipuzkoa", "gerona": "Girona",
    "lerida": "Lleida", "orense": "Ourense", "euskadi": "País Vasco",
    "catalunya": "Cataluña", "ibiza": "Eivissa", "baleares": "Illes Balears",
}

# Nombres que solo dan provincia (no una isla concreta).
PROVINCE_ONLY = {"eivissa y formentera": "Illes Balears"}

PREFIXES = (
    "comunidad autonoma de ", "comunidad foral de ", "comunidad de ", "comunitat ",
    "comunidad ", "principado de ", "region de ", "ciudad autonoma de ", "ciudad de ",
    "islas ", "illes ", "reino de ",
)
ARTICLES_PREFIX = ("el ", "la ", "los ", "las ", "a ", "o ", "os ", "as ", "es ", "sa ", "ses ", "els ", "les ")
ARTICLES_SUFFIX = {"el", "la", "los", "las", "a", "o", "os", "as", "es", "sa", "ses", "els", "les", "lo", "un"}


def _plain(text):
    """Minúsculas, sin acentos, sin signos raros y con espacios simples."""
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower().replace("-", " ").replace("/", " ").replace(".", " ")
    return " ".join(text.split())


def _fix_words(text):
    words = text.split()
    return " ".join("santa" if w == "sta" else "santo" if w == "sto" else w for w in words)


def _base_keys(raw):
    """Claves normalizadas de un nombre: entero, por partes de '/', con y sin prefijos/artículos."""
    variants = {raw}
    if "/" in raw:
        variants.update(part.strip() for part in raw.split("/") if part.strip())
    if ", " in raw:
        main, _, suffix = raw.rpartition(", ")
        if suffix.strip().lower() in ARTICLES_SUFFIX:
            variants.add(f"{suffix.strip()} {main.strip()}")
    keys = set()
    for variant in variants:
        text = _fix_words(_plain(variant))
        if not text:
            continue
        candidates = {text}
        for prefix in PREFIXES:
            if text.startswith(prefix):
                candidates.add(text[len(prefix):])
        for candidate in list(candidates):
            for article in ARTICLES_PREFIX:
                if candidate.startswith(article):
                    candidates.add(candidate[len(article):])
            if candidate in ALIASES:
                candidates.add(_plain(ALIASES[candidate]))
        for candidate in candidates:
            keys.add(candidate)
            keys.add(candidate.replace(" ", ""))
    return keys


def _keys(raw):
    return _base_keys(raw)


class TerritoryIndex:
    """Índice en memoria para resolver territorios. Se construye una vez por importación."""

    def __init__(self):
        self.communities = {}
        self.provinces = {}
        self.islands = {}
        self.munis_by_province = {}
        self.munis_by_island = {}
        self.munis_by_name = {}
        for community in AutonomousCommunity.objects.all():
            for key in _keys(community.name):
                self.communities[key] = community
        for province in Province.objects.select_related("community"):
            for key in _keys(province.name):
                self.provinces[key] = province
        for island in Island.objects.select_related("province", "province__community"):
            for key in _keys(island.name):
                self.islands[key] = island
        for muni in Municipality.objects.select_related("province", "province__community"):
            self._add_muni(muni)

    def _add_muni(self, muni):
        keys = _keys(muni.name)
        self.munis_by_province.setdefault(muni.province_id, {})
        for key in keys:
            self.munis_by_province[muni.province_id].setdefault(key, muni)
            self.munis_by_name.setdefault(key, []).append(muni)
        if muni.island_id:
            self.munis_by_island.setdefault(muni.island_id, {})
            for key in keys:
                self.munis_by_island[muni.island_id].setdefault(key, muni)

    @staticmethod
    def _result(community=None, province=None, island=None, municipality=None):
        return {"community": community, "province": province, "island": island, "municipality": municipality}

    def from_name(self, name):
        if not name:
            return {}
        plain = _plain(name)
        if plain in PROVINCE_ONLY:
            province = self.provinces.get(_plain(PROVINCE_ONLY[plain]))
            return {"community": province.community, "province": province} if province else {}
        # Primero provincia (un nombre de provincia puede coincidir con una comunidad,
        # p. ej. Madrid); después isla (solo existe en provincias insulares) y comunidad.
        for key in _keys(name):
            if key in self.provinces:
                province = self.provinces[key]
                return {"community": province.community, "province": province}
        for key in _keys(name):
            if key in self.islands:
                island = self.islands[key]
                province = island.province
                return {"community": province.community, "province": province, "island": island}
        for key in _keys(name):
            if key in self.communities:
                return {"community": self.communities[key]}
        return {}

    def from_nuts(self, code):
        code = (code or "").strip().upper()
        if not code.startswith("ES") or len(code) < 3:
            return {}
        if code in NUTS_ISLAND:
            island = self.islands.get(_plain(NUTS_ISLAND[code]))
            if island:
                return {"community": island.province.community, "province": island.province, "island": island}
        if code in NUTS_PROVINCE:
            province = self.provinces.get(_plain(NUTS_PROVINCE[code]))
            if province:
                return {"community": province.community, "province": province}
        if code in NUTS_COMMUNITY:
            community = self.communities.get(_plain(NUTS_COMMUNITY[code]))
            if community:
                return {"community": community}
        return {}

    def find_municipality(self, city, territory):
        """Busca el municipio por nombre de ciudad. Si hay provincia o isla, busca en ella."""
        if not city:
            return None
        keys = _keys(city)
        pools = []
        if territory.get("island"):
            pools.append(self.munis_by_island.get(territory["island"].id, {}))
        if territory.get("province"):
            pools.append(self.munis_by_province.get(territory["province"].id, {}))
        for pool in pools:
            for key in keys:
                if key in pool:
                    return pool[key]
        # Sin provincia (o no está en ella): solo aceptar si el nombre es único en España.
        found = {}
        for key in keys:
            for muni in self.munis_by_name.get(key, []):
                found[muni.id] = muni
        if len(found) == 1:
            return next(iter(found.values()))
        return None

    def from_authority_name(self, name):
        """'Ayuntamiento de Adeje' -> municipio; 'Cabildo de Tenerife' -> isla; 'Diputación de Cádiz' -> provincia."""
        if not name:
            return {}
        plain = _plain(name)
        markers = (
            ("cabildo insular de ", "island"), ("cabildo insular ", "island"),
            ("cabildo de ", "island"), ("consejo insular de ", "island"),
            ("cabildo de ", "island"),
            ("ayuntamiento de ", "municipality"), ("ayuntamiento del ", "municipality"),
            ("ayuntamiento de la ", "municipality"), ("ajuntament de ", "municipality"),
            ("ajuntament d'", "municipality"), ("concello de ", "municipality"),
            ("excmo. ayuntamiento de ", "municipality"),
            ("diputacion de ", "province"), ("diputacion provincial de ", "province"),
            ("diputacio de ", "province"), ("diputacio provincial de ", "province"),
        )
        for marker, kind in markers:
            index = plain.rfind(marker)
            if index == -1:
                continue
            tail = plain[index + len(marker):].strip()
            # Quitar sufijos del nombre del órgano.
            for stop in (" - ", " (", " s.a", ", s"):
                if stop in tail:
                    tail = tail.split(stop, 1)[0].strip()
            if not tail:
                continue
            keys = _keys(tail)
            if kind == "island":
                for key in keys:
                    if key in self.islands:
                        island = self.islands[key]
                        return {"community": island.province.community, "province": island.province, "island": island}
                return {}
            if kind == "province":
                for key in keys:
                    if key in self.provinces:
                        province = self.provinces[key]
                        return {"community": province.community, "province": province}
                return {}
            found = {}
            for key in keys:
                for muni in self.munis_by_name.get(key, []):
                    found[muni.id] = muni
            if len(found) == 1:
                muni = next(iter(found.values()))
                return {"community": muni.province.community, "province": muni.province,
                        "island": muni.island, "municipality": muni}
            return {}
        # Sin marcador claro: buscar en el nombre del órgano una isla o una provincia
        # (p. ej. "Gerencia del Área de Salud de Lanzarote", "Intendente de las Palmas").
        for island in sorted({i.id: i for i in self.islands.values()}.values(),
                             key=lambda i: len(i.name), reverse=True):
            key = _plain(island.name)
            if re.search(rf"(?<!\w){re.escape(key)}(?!\w)", plain):
                province = island.province
                return {"community": province.community, "province": province, "island": island}
        for province in sorted({p.id: p for p in self.provinces.values()}.values(),
                               key=lambda p: len(p.name), reverse=True):
            key = _plain(province.name)
            if re.search(rf"(?<!\w){re.escape(key)}(?!\w)", plain):
                return {"community": province.community, "province": province}
        return {}


_INDEX = None


def get_index(refresh=False):
    global _INDEX
    if _INDEX is None or refresh:
        _INDEX = TerritoryIndex()
    return _INDEX


def clear_index():
    global _INDEX
    _INDEX = None


def resolve_territory(territory_name="", nuts_code="", city_name="", authority_name="", index=None):
    """Devuelve {'community', 'province', 'island', 'municipality'} con los modelos o None."""
    index = index or get_index()
    result = {}

    def merge(data):
        for field in ("community", "province", "island", "municipality"):
            value = data.get(field)
            if value is not None and result.get(field) is None:
                result[field] = value

    merge(index.from_name(territory_name))
    merge(index.from_nuts(nuts_code))
    merge(index.from_authority_name(authority_name))

    muni = index.find_municipality(city_name, result)
    if muni is not None:
        merge({"community": muni.province.community, "province": muni.province,
               "island": muni.island, "municipality": muni})

    # Completar la jerarquía si falta algún nivel.
    if result.get("island") is not None:
        island = result["island"]
        merge({"community": island.province.community, "province": island.province})
    if result.get("province") is not None:
        merge({"community": result["province"].community})
    return result
