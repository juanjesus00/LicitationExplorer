"""Adaptador del feed Atom de licitaciones de PLACSP (datos abiertos).

Cada entrada se convierte en una fila con las mismas claves que usa import_rows.
El id de la entrada se usa como external_id: es estable y evita duplicados.
"""
import ssl
import subprocess
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "cac-place-ext": "urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:dgpe:names:draft:codice:schema:xsd:CommonBasicComponents-2",
    "cac": "urn:dgpe:names:draft:codice:schema:xsd:CommonAggregateComponents-2",
    "cbc-place-ext": "urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonBasicComponents-2",
}

# Código de estado del feed (ContractFolderStatusCode) -> estado interno.
STATUS_MAP = {
    "PUB": "open",
    "EV": "closing",
    "ADJ": "awarded",
    "RES": "awarded",
    "PRE": "open",
    "ANN": "closed",
    "PRO": "closed",
}


def _text(node, path):
    found = node.find(path, NS) if node is not None else None
    return (found.text or "").strip() if found is not None and found.text else ""


def _entry_to_row(entry):
    folder = entry.find("cac-place-ext:ContractFolderStatus", NS)
    if folder is None:
        return None
    party = folder.find("cac-place-ext:LocatedContractingParty", NS)
    project = folder.find("cac:ProcurementProject", NS)
    deadline_date = _text(folder, "cac:TenderingProcess/cac:TenderSubmissionDeadlinePeriod/cbc:EndDate")
    deadline_time = _text(folder, "cac:TenderingProcess/cac:TenderSubmissionDeadlinePeriod/cbc:EndTime") or "23:59:00"
    code = _text(folder, "cbc-place-ext:ContractFolderStatusCode")
    type_code = _text(project, "cbc:TypeCode")
    contract_types = {"1": "supplies", "2": "services", "3": "works", "4": "concession"}
    row = {
        "external_id": _text(entry, "atom:id"),
        "file_number": _text(folder, "cbc:ContractFolderID"),
        "title": _text(entry, "atom:title") or _text(project, "cbc:Name"),
        "description": _text(project, "cbc:Name"),
        "authority_name": _text(party, "cac:Party/cac:PartyName/cbc:Name"),
        "status": STATUS_MAP.get(code, "closed"),
        "submission_deadline": f"{deadline_date}T{deadline_time}" if deadline_date else "",
        "published_at": _text(entry, "atom:updated"),
        "budget_without_tax": _text(project, "cac:BudgetAmount/cbc:TaxExclusiveAmount"),
        "cpv_main": _text(project, "cac:RequiredCommodityClassification/cbc:ItemClassificationCode"),
        "contract_type": contract_types.get(type_code, "other"),
        "territory_name": _text(folder, ".//cac:RealizedLocation/cbc:CountrySubentity"),
        "nuts_code": _text(project, "cac:RealizedLocation/cbc:CountrySubentityCode"),
        "city_name": _text(project, "cac:RealizedLocation/cac:Address/cbc:CityName"),
    }
    return row


def parse_feed(xml_text):
    """Devuelve (filas, url_siguiente). url_siguiente es None en la última página."""
    root = ET.fromstring(xml_text.encode("utf-8") if isinstance(xml_text, str) else xml_text)
    rows = []
    for entry in root.findall("atom:entry", NS):
        row = _entry_to_row(entry)
        if row is not None:
            rows.append(row)
    next_link = root.find("atom:link[@rel='next']", NS)
    next_url = next_link.get("href") if next_link is not None else None
    return rows, next_url


def fetch(url, timeout=120):
    """Lee el feed desde una URL http(s) o desde un archivo local (ruta)."""
    if not url.startswith(("http://", "https://")):
        with open(url, encoding="utf-8") as fh:
            return fh.read()
    req = urllib.request.Request(url, headers={"User-Agent": "LicitaRadar/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8")
    except (ssl.SSLError, urllib.error.URLError) as exc:
        if not isinstance(exc, ssl.SSLError) and "CERTIFICATE" not in str(exc):
            raise
        # Algunos equipos no tienen la cadena de certificados de PLACSP. curl usa el almacén del sistema.
        result = subprocess.run(
            ["curl", "-sSL", "--max-time", str(timeout), "-A", "LicitaRadar/1.0", url],
            capture_output=True, check=False,
        )
        if result.returncode != 0:
            raise OSError(f"curl falló ({result.returncode}): {result.stderr.decode(errors='replace')[:200]}")
        return result.stdout.decode("utf-8")
