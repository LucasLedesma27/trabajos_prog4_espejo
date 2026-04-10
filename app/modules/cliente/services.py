import re
from datetime import date, datetime, timezone
from typing import List, Optional

from .schemas import (
    ClienteCreate,
    ClienteRead,
    ClienteUpdate,
    OrdenListadoCliente,
    TipoCliente,
)


class ClienteConflictError(Exception):
    """Email o documento ya registrado."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class ClienteBusinessRuleError(Exception):
    """Regla de negocio no satisfecha (validación más allá del esquema)."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


db_clientes: List[ClienteRead] = []
id_counter = 1

_CUIT_CON_GUIONES = re.compile(r"^\d{2}-\d{8}-\d{1}$")
_CUIT_SIN_GUIONES = re.compile(r"^\d{11}$")


def _normalizar_email(email: str) -> str:
    return email.strip().lower()


def _normalizar_documento(documento: str) -> str:
    return documento.strip().upper()


def _email_en_uso(email: str, excluir_id: Optional[int] = None) -> bool:
    key = _normalizar_email(email)
    for c in db_clientes:
        if excluir_id is not None and c.id == excluir_id:
            continue
        if _normalizar_email(c.email) == key:
            return True
    return False


def _documento_en_uso(documento: str, excluir_id: Optional[int] = None) -> bool:
    key = _normalizar_documento(documento)
    for c in db_clientes:
        if excluir_id is not None and c.id == excluir_id:
            continue
        if _normalizar_documento(c.documento) == key:
            return True
    return False


def _validar_documento_por_tipo(tipo: TipoCliente, documento: str) -> None:
    doc = documento.strip()
    if tipo == TipoCliente.corporativo:
        if not (_CUIT_CON_GUIONES.match(doc) or _CUIT_SIN_GUIONES.match(doc)):
            raise ClienteBusinessRuleError(
                "Cliente corporativo: el documento debe ser CUIT (11 dígitos o formato XX-XXXXXXXX-X)."
            )
        return
    if not re.fullmatch(r"[A-Za-z0-9]{6,12}", doc):
        raise ClienteBusinessRuleError(
            "Documento inválido para el tipo indicado: use 6 a 12 caracteres alfanuméricos."
        )


def _validar_nombre_por_tipo(tipo: TipoCliente, nombre: str) -> None:
    if tipo == TipoCliente.mayorista and len(nombre.strip()) < 5:
        raise ClienteBusinessRuleError(
            "Cliente mayorista: el nombre debe tener al menos 5 caracteres."
        )


def _contar_activos() -> int:
    return sum(1 for c in db_clientes if c.activo)


def crear(data: ClienteCreate) -> ClienteRead:
    global id_counter
    _validar_documento_por_tipo(data.tipo, data.documento)
    _validar_nombre_por_tipo(data.tipo, data.nombre)
    if _email_en_uso(data.email):
        raise ClienteConflictError("El email ya está registrado.")
    if _documento_en_uso(data.documento):
        raise ClienteConflictError("El documento ya está registrado.")
    if _contar_activos() >= 200:
        raise ClienteBusinessRuleError(
            "No se pueden registrar más clientes activos (límite de negocio: 200)."
        )

    nuevo = ClienteRead(
        id=id_counter,
        fecha_registro=datetime.now(timezone.utc),
        **data.model_dump(),
    )
    db_clientes.append(nuevo)
    id_counter += 1
    return nuevo


def obtener_por_id(id: int) -> Optional[ClienteRead]:
    for c in db_clientes:
        if c.id == id:
            return c
    return None


def listar_con_filtros(
    *,
    skip: int,
    limit: int,
    nombre_contiene: Optional[str],
    activo: Optional[bool],
    tipo: Optional[TipoCliente],
    documento: Optional[str],
    email: Optional[str],
    fecha_desde: Optional[date],
    fecha_hasta: Optional[date],
    orden: OrdenListadoCliente,
) -> List[ClienteRead]:
    items = list(db_clientes)

    if nombre_contiene is not None:
        q = nombre_contiene.casefold()
        items = [c for c in items if q in c.nombre.casefold()]

    if activo is not None:
        items = [c for c in items if c.activo == activo]

    if tipo is not None:
        items = [c for c in items if c.tipo == tipo]

    if documento is not None:
        key = _normalizar_documento(documento)
        items = [c for c in items if _normalizar_documento(c.documento) == key]

    if email is not None:
        key = _normalizar_email(email)
        items = [c for c in items if _normalizar_email(c.email) == key]

    if fecha_desde is not None:
        fd = datetime.combine(fecha_desde, datetime.min.time(), tzinfo=timezone.utc)
        items = [c for c in items if c.fecha_registro >= fd]

    if fecha_hasta is not None:
        fh = datetime.combine(fecha_hasta, datetime.max.time(), tzinfo=timezone.utc)
        items = [c for c in items if c.fecha_registro <= fh]

    if orden == OrdenListadoCliente.fecha_asc:
        items.sort(key=lambda c: c.fecha_registro)
    elif orden == OrdenListadoCliente.fecha_desc:
        items.sort(key=lambda c: c.fecha_registro, reverse=True)
    elif orden == OrdenListadoCliente.nombre_asc:
        items.sort(key=lambda c: c.nombre.casefold())
    else:
        items.sort(key=lambda c: c.nombre.casefold(), reverse=True)

    return items[skip : skip + limit]


def actualizar_total(id: int, data: ClienteCreate) -> ClienteRead:
    _validar_documento_por_tipo(data.tipo, data.documento)
    _validar_nombre_por_tipo(data.tipo, data.nombre)
    if _email_en_uso(data.email, excluir_id=id):
        raise ClienteConflictError("El email ya está registrado.")
    if _documento_en_uso(data.documento, excluir_id=id):
        raise ClienteConflictError("El documento ya está registrado.")

    for index, c in enumerate(db_clientes):
        if c.id == id:
            actualizado = ClienteRead(
                id=id,
                fecha_registro=c.fecha_registro,
                **data.model_dump(),
            )
            db_clientes[index] = actualizado
            return actualizado
    raise KeyError("cliente no encontrado")


def actualizar_parcial(id: int, data: ClienteUpdate) -> ClienteRead:
    actual = obtener_por_id(id)
    if not actual:
        raise KeyError("cliente no encontrado")

    payload = actual.model_dump()
    updates = data.model_dump(exclude_unset=True)
    for k, v in updates.items():
        payload[k] = v

    tipo = payload["tipo"]
    nombre = payload["nombre"]
    documento = payload["documento"]
    email = payload["email"]

    _validar_documento_por_tipo(tipo, documento)
    _validar_nombre_por_tipo(tipo, nombre)
    if _email_en_uso(email, excluir_id=id):
        raise ClienteConflictError("El email ya está registrado.")
    if _documento_en_uso(documento, excluir_id=id):
        raise ClienteConflictError("El documento ya está registrado.")

    nuevo = ClienteRead(**payload)
    for index, c in enumerate(db_clientes):
        if c.id == id:
            db_clientes[index] = nuevo
            return nuevo
    raise KeyError("cliente no encontrado")


def desactivar(id: int) -> Optional[ClienteRead]:
    for index, c in enumerate(db_clientes):
        if c.id == id:
            d = c.model_dump()
            d["activo"] = False
            actualizado = ClienteRead(**d)
            db_clientes[index] = actualizado
            return actualizado
    return None


def elegibilidad_operacion(id: int) -> Optional[dict]:
    c = obtener_por_id(id)
    if not c:
        return None

    ahora = datetime.now(timezone.utc)
    antiguedad = (ahora - c.fecha_registro).days

    if not c.activo:
        return {
            "tipo": c.tipo,
            "activo": c.activo,
            "antiguedad_dias": antiguedad,
            "puede_solicitar_credito": False,
            "limite_credito_sugerido": 0.0,
            "requiere_revision": True,
            "detalle": "Cliente inactivo: no opera hasta reactivación.",
        }

    limite = 0.0
    puede = False
    revision = False
    detalle = ""

    if c.tipo == TipoCliente.minorista:
        limite = 50000.0 if antiguedad >= 30 else 15000.0
        puede = antiguedad >= 7
        revision = antiguedad < 7
        detalle = (
            "Minorista con menos de 7 días: solo contado."
            if revision
            else "Minorista habilitado para crédito estándar."
        )
    elif c.tipo == TipoCliente.mayorista:
        limite = 250000.0
        puede = True
        revision = antiguedad < 14
        detalle = (
            "Mayorista nuevo: aprobación manual sugerida."
            if revision
            else "Mayorista con línea mayor."
        )
    else:
        limite = 500000.0
        puede = True
        revision = False
        detalle = "Corporativo: línea preferencial."

    return {
        "tipo": c.tipo,
        "activo": c.activo,
        "antiguedad_dias": antiguedad,
        "puede_solicitar_credito": puede,
        "limite_credito_sugerido": limite,
        "requiere_revision": revision,
        "detalle": detalle,
    }
