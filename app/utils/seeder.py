from app.extensions import db
from app.models.permiso import Permiso
from app.models.rol import Rol
from app.models.usuario import Usuario
from app.models.jurisdiccion import Jurisdiccion
from app.models.municipio import Municipio
from app.models.institucion import Institucion
from app.models.plaguicidas_models import Manifestacion, Tratamiento


def _sync_missing_columns():
    """Agrega automáticamente columnas faltantes a las tablas existentes en la base de datos."""
    try:
        inspector = db.inspect(db.engine)
        for model in db.Model.__subclasses__():
            if hasattr(model, "__tablename__"):
                table = model.__tablename__
                if inspector.has_table(table):
                    db_cols = {col["name"] for col in inspector.get_columns(table)}
                    for col in model.__table__.columns:
                        if col.key not in db_cols:
                            col_type = col.type.compile(db.engine.dialect)
                            sql = f"ALTER TABLE {table} ADD COLUMN {col.key} {col_type}"
                            db.session.execute(db.text(sql))
                            print(
                                f" [+] Columna agregada automáticamente a {table}: {col.key}"
                            )
        db.session.commit()
    except Exception as e:
        db.session.rollback()


def seed_database():
    """Puebla la base de datos con los permisos, roles, superadmin y catálogos de notificaciones de plaguicidas."""
    print("Iniciando la siembra de base de datos (seeder)...")
    db.create_all()
    _sync_missing_columns()

    # 1. Definición del Catálogo de Permisos Iniciales
    permisos_data = [
        # Categoría: Usuarios
        {
            "nombre": "usuarios.ver",
            "descripcion": "Ver listado y detalles de usuarios",
            "categoria": "Usuarios",
        },
        {
            "nombre": "usuarios.crear",
            "descripcion": "Crear nuevos usuarios",
            "categoria": "Usuarios",
        },
        {
            "nombre": "usuarios.editar",
            "descripcion": "Modificar usuarios existentes",
            "categoria": "Usuarios",
        },
        {
            "nombre": "usuarios.eliminar",
            "descripcion": "Eliminar usuarios del sistema",
            "categoria": "Usuarios",
        },
        # Categoría: Roles
        {
            "nombre": "roles.ver",
            "descripcion": "Ver listado y detalles de roles",
            "categoria": "Roles",
        },
        {
            "nombre": "roles.crear",
            "descripcion": "Crear nuevos roles",
            "categoria": "Roles",
        },
        {
            "nombre": "roles.editar",
            "descripcion": "Editar roles y sus permisos asignados",
            "categoria": "Roles",
        },
        {
            "nombre": "roles.eliminar",
            "descripcion": "Eliminar roles existentes",
            "categoria": "Roles",
        },
        # Categoría: Permisos
        {
            "nombre": "permisos.ver",
            "descripcion": "Ver catálogo de permisos",
            "categoria": "Permisos",
        },
        {
            "nombre": "permisos.gestionar",
            "descripcion": "Administrar catálogo de permisos",
            "categoria": "Permisos",
        },
        # Categoría: IAAS
        {
            "nombre": "iaas.ver",
            "descripcion": "Ver y procesar datos del módulo IAAS",
            "categoria": "IAAS",
        },
        {
            "nombre": "iaas.exportar",
            "descripcion": "Descargar reportes Excel del módulo IAAS",
            "categoria": "IAAS",
        },
        # Categoría: MMEG
        {
            "nombre": "mmeg.ver",
            "descripcion": "Ver y procesar datos del módulo Morbilidad Materna (MMEG)",
            "categoria": "MMEG",
        },
        {
            "nombre": "mmeg.exportar",
            "descripcion": "Descargar reportes Excel y CSV del módulo Morbilidad Materna (MMEG)",
            "categoria": "MMEG",
        },
        # Categoría: Plaguicidas
        {
            "nombre": "plaguicidas.ver",
            "descripcion": "Ver listado y detalles de notificaciones de plaguicidas",
            "categoria": "Plaguicidas",
        },
        {
            "nombre": "plaguicidas.crear",
            "descripcion": "Registrar nueva notificación epidemiológica de plaguicidas",
            "categoria": "Plaguicidas",
        },
        {
            "nombre": "plaguicidas.editar",
            "descripcion": "Modificar notificaciones de plaguicidas existentes",
            "categoria": "Plaguicidas",
        },
        {
            "nombre": "plaguicidas.eliminar",
            "descripcion": "Eliminar (Soft Delete) notificaciones de plaguicidas",
            "categoria": "Plaguicidas",
        },
        {
            "nombre": "plaguicidas.exportar",
            "descripcion": "Exportar notificaciones de plaguicidas a Excel",
            "categoria": "Plaguicidas",
        },
        # Categoría: EDAS
        {
            "nombre": "edas.ver",
            "descripcion": "Ver informes, canales endémicos y consultas OLAP del módulo EDAS",
            "categoria": "EDAS",
        },
        {
            "nombre": "edas.exportar",
            "descripcion": "Descargar reportes Excel y PDF del módulo EDAS",
            "categoria": "EDAS",
        },
    ]

    permisos_map = {}
    for p_data in permisos_data:
        permiso = Permiso.query.filter_by(nombre=p_data["nombre"]).first()
        if not permiso:
            permiso = Permiso(
                nombre=p_data["nombre"],
                descripcion=p_data["descripcion"],
                categoria=p_data["categoria"],
            )
            db.session.add(permiso)
            print(f" [+] Permiso creado: {p_data['nombre']}")
        permisos_map[p_data["nombre"]] = permiso

    db.session.commit()

    # 2. Definición de Roles Iniciales
    roles_data = [
        {
            "nombre": "superadministrador",
            "descripcion": "Acceso total y sin restricciones a todos los módulos",
            "permisos": list(permisos_map.values()),
        },
        {
            "nombre": "administrador",
            "descripcion": "Gestión de usuarios, roles, IAAS, MMEG, Plaguicidas y EDAS",
            "permisos": [
                permisos_map["usuarios.ver"],
                permisos_map["usuarios.crear"],
                permisos_map["usuarios.editar"],
                permisos_map["roles.ver"],
                permisos_map["permisos.ver"],
                permisos_map["iaas.ver"],
                permisos_map["iaas.exportar"],
                permisos_map["mmeg.ver"],
                permisos_map["mmeg.exportar"],
                permisos_map["plaguicidas.ver"],
                permisos_map["plaguicidas.crear"],
                permisos_map["plaguicidas.editar"],
                permisos_map["plaguicidas.eliminar"],
                permisos_map["plaguicidas.exportar"],
                permisos_map["edas.ver"],
                permisos_map["edas.exportar"],
            ],
        },
        {
            "nombre": "usuario",
            "descripcion": "Usuario estándar con acceso de solo lectura básico",
            "permisos": [
                permisos_map["usuarios.ver"],
                permisos_map["iaas.ver"],
                permisos_map["mmeg.ver"],
                permisos_map["plaguicidas.ver"],
                permisos_map["edas.ver"],
            ],
        },
        {
            "nombre": "operador_iaas",
            "descripcion": "Acceso exclusivo al módulo de Vigilancia IAAS",
            "permisos": [permisos_map["iaas.ver"], permisos_map["iaas.exportar"]],
        },
        {
            "nombre": "operador_mmeg",
            "descripcion": "Acceso exclusivo al módulo de Morbilidad Materna (MMEG)",
            "permisos": [permisos_map["mmeg.ver"], permisos_map["mmeg.exportar"]],
        },
        {
            "nombre": "operador_plaguicidas",
            "descripcion": "Acceso completo al módulo de Vigilancia de Intoxicación por Plaguicidas",
            "permisos": [
                permisos_map["plaguicidas.ver"],
                permisos_map["plaguicidas.crear"],
                permisos_map["plaguicidas.editar"],
                permisos_map["plaguicidas.eliminar"],
                permisos_map["plaguicidas.exportar"],
            ],
        },
        {
            "nombre": "operador_edas",
            "descripcion": "Acceso exclusivo al módulo de Vigilancia EDAS (OLAP e Informes)",
            "permisos": [permisos_map["edas.ver"], permisos_map["edas.exportar"]],
        },
    ]

    roles_map = {}
    for r_data in roles_data:
        rol = Rol.query.filter_by(nombre=r_data["nombre"]).first()
        if not rol:
            rol = Rol(nombre=r_data["nombre"], descripcion=r_data["descripcion"])
            for p in r_data["permisos"]:
                rol.add_permission(p)
            db.session.add(rol)
            print(f" [+] Rol creado: {r_data['nombre']}")
        else:
            for p in r_data["permisos"]:
                rol.add_permission(p)
        roles_map[r_data["nombre"]] = rol

    db.session.commit()

    # 3. Usuario Superadministrador Inicial
    admin_user = Usuario.query.filter_by(username="admin").first()
    if not admin_user:
        admin_user = Usuario(
            username="admin",
            nombre="Super",
            apellidos="Administrador",
            email="admin@sistema.com",
            activo=True,
        )
        admin_user.set_password("Admin123!")
        admin_user.roles.append(roles_map["superadministrador"])
        db.session.add(admin_user)
        print(" [+] Usuario inicial 'admin' creado exitosamente (Clave: Admin123!)")
    else:
        if not admin_user.has_role("superadministrador"):
            admin_user.roles.append(roles_map["superadministrador"])

    db.session.commit()

    # 4. Catálogo de Jurisdicciones Sanitarias de Hidalgo (12 Jurisdicciones)
    jurisdicciones_data = [
        {"clave": "J01", "nombre": "Tula"},
        {"clave": "J02", "nombre": " Tulancingo de Bravo"},
        {"clave": "J03", "nombre": " Pachuca"},
        {"clave": "J04", "nombre": " Huejutla"},
        {"clave": "J05", "nombre": " Mineral de la Reforma"},
        {"clave": "J06", "nombre": " Tizayuca"},
        {"clave": "J07", "nombre": " Actopan"},
        {"clave": "J08", "nombre": " Ixmiquilpan"},
        {"clave": "J09", "nombre": " Zacualtipan"},
        {"clave": "J10", "nombre": " Apan"},
        {"clave": "J11", "nombre": " Huichapan"},
        {"clave": "J12", "nombre": " Jacala"},
    ]

    jurisdicciones_map = {}
    for j_data in jurisdicciones_data:
        nombre_clean = j_data["nombre"].strip()
        j_obj = Jurisdiccion.query.filter_by(clave=j_data["clave"]).first()
        if not j_obj:
            j_obj = Jurisdiccion(
                clave=j_data["clave"], nombre=nombre_clean, activo=True
            )
            db.session.add(j_obj)
            print(f" [+] Jurisdicción creada: {nombre_clean}")
        else:
            j_obj.nombre = nombre_clean

        jurisdicciones_map[j_data["clave"]] = j_obj
        try:
            num_key = int(j_data["clave"].replace("J", ""))
            jurisdicciones_map[num_key] = j_obj
        except (ValueError, TypeError):
            pass

    db.session.commit()

    # 5. Catálogo de 84 Municipios de Hidalgo
    municipios_data = [
        {"clave": 1, "nombre": "Acatlan", "jurisdiccion_clave": 2},
        {"clave": 2, "nombre": "Acaxochitlan", "jurisdiccion_clave": 2},
        {"clave": 3, "nombre": "Actopan", "jurisdiccion_clave": 7},
        {"clave": 4, "nombre": "Agua Blanca De Iturbide", "jurisdiccion_clave": 2},
        {"clave": 5, "nombre": "Ajacuba", "jurisdiccion_clave": 1},
        {"clave": 6, "nombre": "Alfajayucan", "jurisdiccion_clave": 8},
        {"clave": 7, "nombre": "Almoloya", "jurisdiccion_clave": 10},
        {"clave": 8, "nombre": "Apan", "jurisdiccion_clave": 10},
        {"clave": 9, "nombre": "El Arenal", "jurisdiccion_clave": 7},
        {"clave": 10, "nombre": "Atitalaquia", "jurisdiccion_clave": 1},
        {"clave": 11, "nombre": "Atlapexco", "jurisdiccion_clave": 4},
        {"clave": 12, "nombre": "Atotonilco El Grande", "jurisdiccion_clave": 9},
        {"clave": 13, "nombre": "Atotonilco De Tula", "jurisdiccion_clave": 1},
        {"clave": 14, "nombre": "Calnali", "jurisdiccion_clave": 4},
        {"clave": 15, "nombre": "Cardonal", "jurisdiccion_clave": 8},
        {"clave": 16, "nombre": "Cuautepec De Hinojosa", "jurisdiccion_clave": 2},
        {"clave": 17, "nombre": "Chapantongo", "jurisdiccion_clave": 11},
        {"clave": 18, "nombre": "Chapulhuacan", "jurisdiccion_clave": 12},
        {"clave": 19, "nombre": "Chilcuautla", "jurisdiccion_clave": 8},
        {"clave": 20, "nombre": "Eloxochitlan", "jurisdiccion_clave": 9},
        {"clave": 21, "nombre": "Emiliano Zapata", "jurisdiccion_clave": 10},
        {"clave": 22, "nombre": "Epazoyucan", "jurisdiccion_clave": 5},
        {"clave": 23, "nombre": "Francisco I. Madero", "jurisdiccion_clave": 7},
        {"clave": 24, "nombre": "Huasca De Ocampo", "jurisdiccion_clave": 5},
        {"clave": 25, "nombre": "Huautla", "jurisdiccion_clave": 4},
        {"clave": 26, "nombre": "Huazalingo", "jurisdiccion_clave": 4},
        {"clave": 27, "nombre": "Huehuetla", "jurisdiccion_clave": 2},
        {"clave": 28, "nombre": "Huejutla De Reyes", "jurisdiccion_clave": 4},
        {"clave": 29, "nombre": "Huichapan", "jurisdiccion_clave": 11},
        {"clave": 30, "nombre": "Ixmiquilpan", "jurisdiccion_clave": 8},
        {"clave": 31, "nombre": "Jacala De Lezama", "jurisdiccion_clave": 12},
        {"clave": 32, "nombre": "Jaltocan", "jurisdiccion_clave": 4},
        {"clave": 33, "nombre": "Juarez Hidalgo", "jurisdiccion_clave": 9},
        {"clave": 34, "nombre": "Lolotla", "jurisdiccion_clave": 4},
        {"clave": 35, "nombre": "Metepec", "jurisdiccion_clave": 2},
        {"clave": 36, "nombre": "San Agustin Mezquititlan", "jurisdiccion_clave": 9},
        {"clave": 37, "nombre": "Metztitlan", "jurisdiccion_clave": 9},
        {"clave": 38, "nombre": "Mineral Del Chico", "jurisdiccion_clave": 5},
        {"clave": 39, "nombre": "Mineral Del Monte", "jurisdiccion_clave": 5},
        {"clave": 40, "nombre": "La Mision", "jurisdiccion_clave": 12},
        {"clave": 41, "nombre": "Mixquiahuala", "jurisdiccion_clave": 7},
        {"clave": 42, "nombre": "Molango De Escamilla", "jurisdiccion_clave": 9},
        {"clave": 43, "nombre": "Nicolas Flores", "jurisdiccion_clave": 8},
        {"clave": 44, "nombre": "Nopala De Villagran", "jurisdiccion_clave": 11},
        {"clave": 45, "nombre": "Omitlan De Juarez", "jurisdiccion_clave": 5},
        {"clave": 46, "nombre": "San Felipe De Orizatlan", "jurisdiccion_clave": 4},
        {"clave": 47, "nombre": "Pacula", "jurisdiccion_clave": 12},
        {"clave": 48, "nombre": "Pachuca de Soto", "jurisdiccion_clave": 3},
        {"clave": 49, "nombre": "Pisaflores", "jurisdiccion_clave": 12},
        {"clave": 50, "nombre": "Progreso", "jurisdiccion_clave": 7},
        {"clave": 51, "nombre": "Mineral De La Reforma", "jurisdiccion_clave": 5},
        {"clave": 52, "nombre": "San Agustin Tlaxiaca", "jurisdiccion_clave": 3},
        {"clave": 53, "nombre": "San Bartolo Tutotepec", "jurisdiccion_clave": 2},
        {"clave": 54, "nombre": "San Salvador", "jurisdiccion_clave": 7},
        {"clave": 55, "nombre": "Santiago De Anaya", "jurisdiccion_clave": 7},
        {"clave": 56, "nombre": "Santiago Tulantepec", "jurisdiccion_clave": 2},
        {"clave": 57, "nombre": "Singuilucan", "jurisdiccion_clave": 2},
        {"clave": 58, "nombre": "Tasquillo", "jurisdiccion_clave": 8},
        {"clave": 59, "nombre": "Tecozautla", "jurisdiccion_clave": 11},
        {"clave": 60, "nombre": "Tenango De Doria", "jurisdiccion_clave": 2},
        {"clave": 61, "nombre": "Tepeapulco", "jurisdiccion_clave": 10},
        {"clave": 62, "nombre": "Tepehuacan De Guerrero", "jurisdiccion_clave": 9},
        {"clave": 63, "nombre": "Tepeji De Ocampo", "jurisdiccion_clave": 1},
        {"clave": 64, "nombre": "Tepetitlan", "jurisdiccion_clave": 1},
        {"clave": 65, "nombre": "Tetepango", "jurisdiccion_clave": 1},
        {"clave": 66, "nombre": "Villa De Tezontepec", "jurisdiccion_clave": 6},
        {"clave": 67, "nombre": "Tezontepec De Aldama", "jurisdiccion_clave": 1},
        {"clave": 68, "nombre": "Tianguistengo", "jurisdiccion_clave": 9},
        {"clave": 69, "nombre": "Tizayuca", "jurisdiccion_clave": 6},
        {"clave": 70, "nombre": "Tlahuelilpan", "jurisdiccion_clave": 1},
        {"clave": 71, "nombre": "Tlahuiltepa", "jurisdiccion_clave": 9},
        {"clave": 72, "nombre": "Tlanalapa", "jurisdiccion_clave": 10},
        {"clave": 73, "nombre": "Tlanchinol", "jurisdiccion_clave": 4},
        {"clave": 74, "nombre": "Tlaxcoapan", "jurisdiccion_clave": 1},
        {"clave": 75, "nombre": "Tolcayuca", "jurisdiccion_clave": 6},
        {"clave": 76, "nombre": "Tula De Allende", "jurisdiccion_clave": 1},
        {"clave": 77, "nombre": "Tulancingo De Bravo", "jurisdiccion_clave": 2},
        {"clave": 78, "nombre": "Xochiatipan", "jurisdiccion_clave": 4},
        {"clave": 79, "nombre": "Xochicoatlan", "jurisdiccion_clave": 9},
        {"clave": 80, "nombre": "Yahualica", "jurisdiccion_clave": 4},
        {"clave": 81, "nombre": "Zacualtipan De Angeles", "jurisdiccion_clave": 9},
        {"clave": 82, "nombre": "Zapotlan De Juarez", "jurisdiccion_clave": 3},
        {"clave": 83, "nombre": "Zempoala", "jurisdiccion_clave": 6},
        {"clave": 84, "nombre": "Zimapan", "jurisdiccion_clave": 8},
    ]

    for m_data in municipios_data:
        clave_str = (
            str(m_data["clave"]).zfill(3)
            if isinstance(m_data["clave"], int)
            else str(m_data["clave"])
        )
        nombre_clean = m_data["nombre"].strip()

        m_obj = Municipio.query.filter(
            (Municipio.clave == clave_str) | (Municipio.clave == str(m_data["clave"]))
        ).first()

        j_parent = jurisdicciones_map.get(m_data["jurisdiccion_clave"])
        if not j_parent:
            try:
                alt_j_key = f"J{int(m_data['jurisdiccion_clave']):02d}"
                j_parent = jurisdicciones_map.get(alt_j_key)
            except (ValueError, TypeError):
                pass

        if j_parent:
            if not m_obj:
                m_obj = Municipio(
                    clave=clave_str,
                    nombre=nombre_clean,
                    jurisdiccion_id=j_parent.id,
                    activo=True,
                )
                db.session.add(m_obj)
            else:
                m_obj.clave = clave_str
                m_obj.nombre = nombre_clean
                m_obj.jurisdiccion_id = j_parent.id

    db.session.commit()

    # 6. Catálogo de Instituciones
    instituciones_data = [
        {"clave": "SSH", "nombre": "SSH"},
        {"clave": "IMSS ORD", "nombre": "IMSS RO"},
        {"clave": "ISSSTE", "nombre": "ISSSTE"},
        {"clave": "IMSS_BIENESTAR_OPD", "nombre": "IMSS BIENESTAR OPD"},
        {"clave": "PEMEX", "nombre": "PEMEX"},
        {"clave": "SEDENA", "nombre": "SEDENA"},
        {"clave": "OTRA", "nombre": "Otra Institución"},
    ]

    for i_data in instituciones_data:
        nombre_clean = i_data["nombre"].strip()
        i_obj = Institucion.query.filter_by(clave=i_data["clave"]).first()
        if not i_obj:
            i_obj = Institucion(clave=i_data["clave"], nombre=nombre_clean, activo=True)
            db.session.add(i_obj)
        else:
            i_obj.nombre = nombre_clean

    db.session.commit()

    # 7. Catálogo de Manifestaciones Clínicas (14)
    manifestaciones_data = [
        {"clave": "CEFALEA", "nombre": "Cefalea"},
        {"clave": "NAUSEAS", "nombre": "Náuseas"},
        {"clave": "VOMITO", "nombre": "Vómito"},
        {"clave": "ESCALOFRIOS", "nombre": "Escalofríos"},
        {"clave": "ASTENIA", "nombre": "Astenia"},
        {"clave": "VISION_BORROSA", "nombre": "Visión borrosa"},
        {"clave": "DIARREA", "nombre": "Diarrea"},
        {"clave": "DOLOR_ABDOMINAL", "nombre": "Dolor abdominal"},
        {"clave": "CALAMBRES", "nombre": "Calambres"},
        {"clave": "SIALORREA", "nombre": "Sialorrea"},
        {"clave": "MIOSIS", "nombre": "Miosis"},
        {"clave": "BRADICARDIA", "nombre": "Bradicardia"},
        {"clave": "CONVULSIONES", "nombre": "Convulsiones"},
        {"clave": "OTRO", "nombre": "Otro"},
    ]

    for mc_data in manifestaciones_data:
        mc_obj = Manifestacion.query.filter_by(clave=mc_data["clave"]).first()
        if not mc_obj:
            mc_obj = Manifestacion(
                clave=mc_data["clave"], nombre=mc_data["nombre"], activo=True
            )
            db.session.add(mc_obj)

    db.session.commit()

    # 8. Catálogo de Tratamientos (4)
    tratamientos_data = [
        {"clave": "ATROPINA", "nombre": "Atropina"},
        {"clave": "PRALIDOXINA", "nombre": "Pralidoxina"},
        {"clave": "LAVADO_GASTRICO", "nombre": "Lavado gástrico"},
        {"clave": "LAVADO_DERMICO", "nombre": "Lavado dérmico"},
    ]

    for t_data in tratamientos_data:
        t_obj = Tratamiento.query.filter_by(clave=t_data["clave"]).first()
        if not t_obj:
            t_obj = Tratamiento(
                clave=t_data["clave"], nombre=t_data["nombre"], activo=True
            )
            db.session.add(t_obj)

    db.session.commit()
    print("Siembra de base de datos finalizada con éxito.")
