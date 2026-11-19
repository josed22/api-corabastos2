from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from app.api.dependencias import obtener_usuario_actual, requiere_roles
from app.core.notificaciones import notificar
from app.core.security import es_hash, hashear_password
from app.models.usuario import Usuario, UsuarioEdicion
from app.repositories.usuario_repo import UsuarioRepository

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])
repo = UsuarioRepository()
ROLES_ESCRITURA = ("Administrador",)


@router.get("/")
def listar_usuarios(incluir_inactivos: bool = False, actual: dict = Depends(requiere_roles("Administrador"))):
    return repo.obtener_todos(incluir_inactivos)


@router.get("/directorio")
def directorio_de_usuarios(actual: dict = Depends(obtener_usuario_actual)):
    """Nombre y municipio de los usuarios activos. Lo pueden consultar todos los roles."""
    return repo.directorio()


@router.get("/{usuario_id}")
def obtener_usuario(usuario_id: int, actual: dict = Depends(requiere_roles("Administrador"))):
    registro = repo.obtener_por_id(usuario_id)
    if not registro:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return registro


@router.post("/", status_code=201)
def crear_usuario(usuario: Usuario, tareas: BackgroundTasks, actual: dict = Depends(requiere_roles(*ROLES_ESCRITURA))):
    datos = usuario.model_dump()
    if not es_hash(datos["password_hash"]):
        datos["password_hash"] = hashear_password(datos["password_hash"])
    nuevo_id = repo.crear(datos)
    tareas.add_task(notificar, "registro_usuario", datos["correo"], "Bienvenido a Corabastos Conecta",
                    f"Hola {datos['nombre']}, tu cuenta fue creada. Ya puedes iniciar sesión con este correo.", nuevo_id)
    return {"mensaje": "Usuario registrado exitosamente", "id": nuevo_id}


@router.put("/{usuario_id}")
def actualizar_usuario(usuario_id: int, usuario: UsuarioEdicion, actual: dict = Depends(requiere_roles(*ROLES_ESCRITURA))):
    datos = usuario.model_dump()
    if datos.get("password_hash"):
        if not es_hash(datos["password_hash"]):
            datos["password_hash"] = hashear_password(datos["password_hash"])
    else:
        datos.pop("password_hash", None)  # sin contraseña nueva: se conserva la actual
    exito = repo.actualizar(usuario_id, datos)
    if not exito:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return {"mensaje": "Usuario actualizado correctamente"}


@router.delete("/{usuario_id}")
def eliminar_usuario(usuario_id: int, actual: dict = Depends(requiere_roles(*ROLES_ESCRITURA))):
    """Eliminado lógico: el registro no se borra, su estado pasa a falso."""
    exito = repo.eliminar(usuario_id)
    if not exito:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return {"mensaje": "Usuario eliminado correctamente"}
