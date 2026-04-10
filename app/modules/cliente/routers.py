from datetime import date
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Path, Query, status

from . import schemas, services

router = APIRouter(prefix="/clientes", tags=["Clientes"])


@router.post(
    "/", response_model=schemas.ClienteRead, status_code=status.HTTP_201_CREATED
)
def alta_cliente(cliente: schemas.ClienteCreate):
    try:
        return services.crear(cliente)
    except services.ClienteConflictError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=e.message
        ) from e
    except services.ClienteBusinessRuleError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=e.message
        ) from e


@router.get("/", response_model=List[schemas.ClienteRead], status_code=status.HTTP_200_OK)
def listar_clientes(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    nombre_contiene: Optional[str] = Query(
        None,
        min_length=1,
        max_length=80,
        description="Filtro por texto contenido en el nombre (sin distinguir mayúsculas).",
    ),
    activo: Optional[bool] = Query(None, description="Solo activos o solo inactivos."),
    tipo: Optional[schemas.TipoCliente] = Query(None, description="Filtrar por tipo."),
    documento: Optional[str] = Query(
        None, min_length=6, max_length=14, description="Documento exacto."
    ),
    email: Optional[str] = Query(None, description="Email exacto (insensible a mayúsculas)."),
    fecha_registro_desde: Optional[date] = Query(
        None, description="Incluir clientes registrados en o después de esta fecha (UTC)."
    ),
    fecha_registro_hasta: Optional[date] = Query(
        None, description="Incluir clientes registrados en o antes de esta fecha (UTC)."
    ),
    orden: schemas.OrdenListadoCliente = Query(
        schemas.OrdenListadoCliente.fecha_desc,
        description="Criterio de ordenamiento antes de paginar.",
    ),
):
    if (
        fecha_registro_desde is not None
        and fecha_registro_hasta is not None
        and fecha_registro_desde > fecha_registro_hasta
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="fecha_registro_desde no puede ser posterior a fecha_registro_hasta.",
        )
    return services.listar_con_filtros(
        skip=skip,
        limit=limit,
        nombre_contiene=nombre_contiene,
        activo=activo,
        tipo=tipo,
        documento=documento,
        email=email,
        fecha_desde=fecha_registro_desde,
        fecha_hasta=fecha_registro_hasta,
        orden=orden,
    )


@router.get(
    "/{id}", response_model=schemas.ClienteRead, status_code=status.HTTP_200_OK
)
def detalle_cliente(id: int = Path(..., gt=0)):
    cliente = services.obtener_por_id(id)
    if not cliente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado"
        )
    return cliente


@router.put(
    "/{id}", response_model=schemas.ClienteRead, status_code=status.HTTP_200_OK
)
def reemplazar_cliente(
    cliente: schemas.ClienteCreate, id: int = Path(..., gt=0)
):
    try:
        return services.actualizar_total(id, cliente)
    except KeyError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado"
        ) from None
    except services.ClienteConflictError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=e.message
        ) from e
    except services.ClienteBusinessRuleError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=e.message
        ) from e


@router.patch(
    "/{id}", response_model=schemas.ClienteRead, status_code=status.HTTP_200_OK
)
def actualizar_parcial_cliente(
    cambios: schemas.ClienteUpdate, id: int = Path(..., gt=0)
):
    if cambios.model_dump(exclude_unset=True) == {}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debe enviar al menos un campo para actualizar.",
        )
    try:
        return services.actualizar_parcial(id, cambios)
    except KeyError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado"
        ) from None
    except services.ClienteConflictError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=e.message
        ) from e
    except services.ClienteBusinessRuleError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=e.message
        ) from e


@router.put(
    "/{id}/desactivar",
    response_model=schemas.ClienteRead,
    status_code=status.HTTP_200_OK,
)
def desactivar_cliente(id: int = Path(..., gt=0)):
    desactivado = services.desactivar(id)
    if not desactivado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado"
        )
    return desactivado


@router.get(
    "/{id}/elegibilidad",
    response_model=schemas.ClienteElegibilidadResponse,
    status_code=status.HTTP_200_OK,
)
def elegibilidad_cliente(id: int = Path(..., gt=0)):
    resultado = services.elegibilidad_operacion(id)
    if not resultado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado"
        )
    return resultado
