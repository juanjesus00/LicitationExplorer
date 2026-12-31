"""Adaptador del feed Atom de licitaciones de PLACSP (datos abiertos).

Cada entrada se convierte en una fila con las mismas claves que usa import_rows.
El id de la entrada se usa como external_id: es estable y evita duplicados.
"""
import ssl
import subprocess
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "cac-place-ext": "urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:dgpe:names:draft:codice:schema:xsd:CommonBasicComponents-2",
    "cac": "urn:dgpe:names:draft:codice:schema:xsd:CommonAggregateComponents-2",
    "cbc-place-ext": "urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonBasicComponents-2",
}

# Código de estado del feed (ContractFolderStatusCode) -> estado interno.
STATUS_MAP = {
    "PRE": "open",
    "PUB": "open",
    "EV": "closing",
    "ADJ": "awarded",
    "RES": "awarded",
    "ANN": "closed",
    "ANUL": "closed",
    "PRO": "closed",
}

# Nombre oficial del estado según la lista de códigos de PLACSP.
STATUS_LABEL = {
    "PRE": "Anuncio previo",
    "PUB": "En plazo",
    "EV": "Pendiente de adjudicación",
    "ADJ": "Adjudicada",
    "RES": "Resuelta",
    "ANN": "Anulada",
    "ANUL": "Anulada",
    "PRO": "Provisional",
}

# Código de procedimiento (SyndicationTenderingProcessCode) -> nombre.
PROCEDURE_MAP = {
    "1": "Abierto",
    "2": "Restringido",
    "3": "Negociado sin publicidad",
    "4": "Negociado con publicidad",
    "5": "Diálogo competitivo",
    "6": "Contrato menor",
    "7": "Derivado de acuerdo marco",
    "8": "Concurso de proyectos",
    "9": "Abierto simplificado",
    "10": "Asociación para la innovación",
    "11": "Derivado de asociación para la innovación",
    "12": "Basado en un sistema dinámico de adquisición",
    "13": "Licitación con negociación",
    "14": "Abierto simplificado abreviado",
    "100": "Normas internas",
    "999": "Otros",
}

# Código de tipo de contrato (ContractCode) -> tipo interno.
CONTRACT_TYPES = {
    "1": "supplies",
    "2": "services",
    "3": "works",
    "21": "concession",
    "22": "concession",
    "31": "concession",
    "32": "concession",
    "40": "other",
}

DOC_EXTENSIONS = (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".zip", ".bc3", ".rtf", ".odt")


def _text(node, path):
    found = node.find(path, NS) if node is not None else None
    return (found.text or "").strip() if found is not None and found.text else ""


def _attr(node, path, attr):
    found = node.find(path, NS) if node is not None else None
    return found.get(attr, "") if found is not None else ""


def _decimal(value):
    if value in (None, ""):
        return ""
    try:
        return str(Decimal(str(value)))
    except (InvalidOperation, ValueError):
        return ""


def _date(value):
    value = (value or "").strip()
    return value[:10] if len(value) >= 10 and value[4:5] == "-" else ""


def _classify_document(name):
    lowered = (name or "").lower()
    if "ppt" in lowered or "prescripciones tecnic" in lowered or "pliego de prescripciones" in lowered:
        return "ppt"
    if "pcap" in lowered or "clausulas administrativas" in lowered or "cláusulas administrativas" in lowered:
        return "pcap"
    if "anexo" in lowered:
        return "annex"
    if "adjudic" in lowered:
        return "award"
    if "aclarac" in lowered or "rectific" in lowered:
        return "clarification"
    if "acta" in lowered:
        return "minutes"
    return "other"


def _doc(title, url, doc_type, published_at=""):
    title = (title or "").strip()[:300]
    url = (url or "").strip()
    if not url:
        return None
    return {"title": title or "Documento", "official_url": url, "doc_type": doc_type, "published_at": _date(published_at)}


def _documents(folder):
    docs = []
    seen = set()

    def add(doc):
        if doc and (doc["title"], doc["official_url"]) not in seen:
            seen.add((doc["title"], doc["official_url"]))
            docs.append(doc)

    for node in folder.findall("cac:LegalDocumentReference", NS):
        add(_doc(_text(node, "cbc:ID"), _text(node, "cac:Attachment/cac:ExternalReference/cbc:URI"), "pcap"))
    for node in folder.findall("cac:TechnicalDocumentReference", NS):
        add(_doc(_text(node, "cbc:ID"), _text(node, "cac:Attachment/cac:ExternalReference/cbc:URI"), "ppt"))
    for node in folder.findall("cac:AdditionalDocumentReference", NS):
        title = _text(node, "cbc:ID")
        add(_doc(title, _text(node, "cac:Attachment/cac:ExternalReference/cbc:URI"), _classify_document(title)))

    for notice in folder.findall("cac-place-ext:ValidNoticeInfo", NS):
        notice_code = _text(notice, "cbc-place-ext:NoticeTypeCode")
        for ref in notice.findall("cac-place-ext:AdditionalPublicationStatus/cac-place-ext:AdditionalPublicationDocumentReference", NS):
            issue = _text(ref, "cbc:IssueDate")
            title = _text(ref, "cbc:FileName") or _text(ref, "cbc:DocumentTypeCode") or _text(ref, "cbc:ID")
            url = _text(ref, "cac:Attachment/cac:ExternalReference/cbc:URI")
            if notice_code in ("DOC_CAN_ADJ", "ACTA_ADJ", "DOC_FORM"):
                dtype = "award"
            elif notice_code in ("DOC_CN", "DOC_CD"):
                dtype = "notice"
            else:
                dtype = _classify_document(title)
            add(_doc(title, url, dtype, issue))

    for node in folder.findall("cac-place-ext:GeneralDocument", NS):
        ref = node.find("cac-place-ext:GeneralDocumentDocumentReference", NS)
        title = _text(ref, "cbc:FileName") or _text(ref, "cbc:ID")
        url = _text(ref, "cac:Attachment/cac:ExternalReference/cbc:URI")
        add(_doc(title, url, _classify_document(title)))
    return docs


def _criteria(folder):
    items = []
    for node in folder.findall("cac:TenderingTerms/cac:AwardingTerms/cac:AwardingCriteria", NS):
        name = _text(node, "cbc:Description") or _text(node, "cbc:AwardingCriteriaTypeCode")
        if not name:
            continue
        type_code = _text(node, "cbc:AwardingCriteriaTypeCode").upper()
        kind = "automatic" if type_code.startswith("OBJ") else "subjective"
        points = _decimal(_text(node, "cbc:WeightNumeric") or _text(node, "cbc:WeightPercentage"))
        items.append({"name": name[:300], "kind": kind, "max_points": points, "description": "", "formula": ""})
    return items


def _requirements(folder):
    items = []
    for node in folder.findall("cac:TenderingTerms/cac:TendererQualificationRequest/cac:SpecificTendererRequirement", NS):
        text = _text(node, "cbc:Description")
        if text:
            items.append({"category": "other", "text": text[:2000], "mandatory": True})
    for node in folder.findall("cac:TenderingTerms/cac:TendererQualificationRequest/cac:TechnicalEvaluationCriteria", NS):
        text = _text(node, "cbc:Description")
        if text:
            items.append({"category": "solvency", "text": text[:2000], "mandatory": True})
    return items


def _award(folder):
    result = folder.find("cac:TenderResult", NS)
    if result is None:
        return None
    winner = _text(result, "cac:WinningParty/cac:PartyName/cbc:Name")
    award_date = _date(_text(result, "cbc:AwardDate"))
    amount = _decimal(_text(result, "cac:AwardedTenderedProject/cac:LegalMonetaryTotal/cbc:TaxExclusiveAmount"))
    bidders = _text(result, "cbc:ReceivedTenderQuantity")
    formalization_date = _date(_text(result, "cac:Contract/cbc:IssueDate"))
    if not any([winner, award_date, amount, formalization_date]):
        return None
    return {
        "winner": winner[:255],
        "amount": amount,
        "award_date": award_date,
        "formalization_date": formalization_date,
        "bidders_count": int(bidders) if bidders.isdigit() else None,
        "discount_percent": "",
    }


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
    procedure_code = _text(folder, "cac:TenderingProcess/cbc:ProcedureCode")
    link = entry.find("atom:link", NS)
    official_url = link.get("href", "") if link is not None else ""
    budget_excl = _text(project, "cac:BudgetAmount/cbc:TaxExclusiveAmount")
    budget_total = _text(project, "cac:BudgetAmount/cbc:TotalAmount")
    estimated = _text(project, "cac:BudgetAmount/cbc:EstimatedOverallContractAmount")
    currency = _attr(project, "cac:BudgetAmount/cbc:TaxExclusiveAmount", "currencyID") or "EUR"
    tax_amount = ""
    if budget_excl and budget_total:
        try:
            tax_amount = str(Decimal(budget_total) - Decimal(budget_excl))
        except InvalidOperation:
            tax_amount = ""
    duration = _text(project, "cac:PlannedPeriod/cbc:DurationMeasure")
    notices = []
    for notice in folder.findall("cac-place-ext:ValidNoticeInfo", NS):
        issue = _text(notice, ".//cbc:IssueDate")
        if issue:
            notices.append(_date(issue))
    notice_date = min(notices) if notices else _date(_text(entry, "atom:updated"))
    status = STATUS_MAP.get(code, "closed")
    row = {
        "external_id": _text(entry, "atom:id"),
        "file_number": _text(folder, "cbc:ContractFolderID"),
        "title": _text(entry, "atom:title") or _text(project, "cbc:Name"),
        "description": _text(project, "cbc:Description") or _text(project, "cbc:Name"),
        "authority_name": _text(party, "cac:Party/cac:PartyName/cbc:Name"),
        "authority_contact_email": _text(party, "cac:Party/cac:Contact/cbc:ElectronicMail"),
        "authority_contact_phone": _text(party, "cac:Party/cac:Contact/cbc:Telephone"),
        "authority_website": _text(party, "cac:Party/cbc:WebsiteURI"),
        "authority_profile_url": _text(party, "cbc:BuyerProfileURIID"),
        "authority_tax_id": _text(party, "cac:Party/cac:PartyIdentification/cbc:ID"),
        "status": status,
        "status_detail": STATUS_LABEL.get(code, ""),
        "procedure": PROCEDURE_MAP.get(procedure_code, procedure_code),
        "submission_deadline": f"{deadline_date}T{deadline_time}" if deadline_date else "",
        "published_at": _text(entry, "atom:updated"),
        "notice_date": notice_date,
        "official_url": official_url,
        "budget_without_tax": _decimal(budget_excl),
        "budget_with_tax": _decimal(budget_total),
        "tax_amount": tax_amount,
        "estimated_value": _decimal(estimated),
        "currency": currency,
        "cpv_main": _text(project, "cac:RequiredCommodityClassification/cbc:ItemClassificationCode"),
        "contract_type": CONTRACT_TYPES.get(type_code, "other"),
        "duration_months": int(duration) if duration.isdigit() else None,
        "execution_place": _text(project, "cac:RealizedLocation/cac:Address/cbc:CityName"),
        "territory_name": _text(folder, ".//cac:RealizedLocation/cbc:CountrySubentity"),
        "nuts_code": _text(project, "cac:RealizedLocation/cbc:CountrySubentityCode"),
        "city_name": _text(project, "cac:RealizedLocation/cac:Address/cbc:CityName"),
        "award": _award(folder),
        "documents": _documents(folder),
        "criteria": _criteria(folder),
        "requirements": _requirements(folder),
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
