"""NEXODUM demo content and seed data."""
import re
import unicodedata
from datetime import datetime, timezone, timedelta


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    text = re.sub(r"[\s_-]+", "-", text)
    return text[:80].strip("-")


AUTHORS = [
    {"id": "a1", "name": "Valentina Ríos", "role": "Editora de Actualidad",
     "avatar": "https://images.unsplash.com/photo-1689600944138-da3b150d9cb8?crop=entropy&cs=srgb&fm=jpg&w=400&q=80",
     "bio": "Periodista especializada en política pública y participación ciudadana. Escribe sobre instituciones, derechos y vida comunitaria."},
    {"id": "a2", "name": "Martín Aguirre", "role": "Cronista",
     "avatar": "https://images.unsplash.com/photo-1780733057950-0dc9055ddae9?crop=entropy&cs=srgb&fm=jpg&w=400&q=80",
     "bio": "Cronista dedicado a historias de vida, migraciones y memoria. Cree en el periodismo que escucha antes de contar."},
    {"id": "a3", "name": "Lucía Fernández", "role": "Editora de Culturas",
     "avatar": "https://images.unsplash.com/photo-1780733058439-b8952315e59c?crop=entropy&cs=srgb&fm=jpg&w=400&q=80",
     "bio": "Investiga colectividades, tradiciones y patrimonio. Le interesa cómo la identidad viaja y se transforma."},
    {"id": "a4", "name": "Diego Sosa", "role": "Corresponsal Internacional",
     "avatar": "https://images.unsplash.com/photo-1576558656222-ba66febe3dec?crop=entropy&cs=srgb&fm=jpg&w=400&q=80",
     "bio": "Corresponsal de temas internacionales. Analiza conflictos, diásporas y la relación entre religión, territorio e identidad."},
    {"id": "a5", "name": "Camila Ortega", "role": "Redactora de Sociedad",
     "avatar": "https://images.pexels.com/photos/17049771/pexels-photo-17049771.jpeg?auto=compress&cs=tinysrgb&w=400",
     "bio": "Cubre derechos humanos, convivencia e inclusión. Busca dar voz a quienes rara vez aparecen en los titulares."},
    {"id": "a6", "name": "Federico Blanco", "role": "Editor de Investigación",
     "avatar": "https://images.pexels.com/photos/37148308/pexels-photo-37148308.jpeg?auto=compress&cs=tinysrgb&w=400",
     "bio": "Lidera NEXODUM Investiga. Trabaja con datos, documentos y testimonios para informes de profundidad."},
]

OPINION_AUTHORS = [
    {"id": "o1", "name": "Renata Cámpora", "role": "Columnista · Sociedad y cultura",
     "avatar": "https://images.unsplash.com/photo-1689600944138-da3b150d9cb8?crop=entropy&cs=srgb&fm=jpg&w=400&q=80",
     "bio": "Socióloga. Escribe sobre convivencia, diversidad y los debates de una sociedad plural."},
    {"id": "o2", "name": "Tomás Beltrán", "role": "Columnista · Internacional",
     "avatar": "https://images.unsplash.com/photo-1780733057950-0dc9055ddae9?crop=entropy&cs=srgb&fm=jpg&w=400&q=80",
     "bio": "Analista de relaciones internacionales. Reflexiona sobre conflictos, diásporas y geopolítica."},
    {"id": "o3", "name": "Inés Kowalski", "role": "Columnista invitada · Migraciones",
     "avatar": "https://images.unsplash.com/photo-1780733058439-b8952315e59c?crop=entropy&cs=srgb&fm=jpg&w=400&q=80",
     "bio": "Investigadora en movilidad humana. Escribe sobre integración, memoria e identidad."},
    {"id": "o4", "name": "Gabriel Méndez", "role": "Columnista · Derechos",
     "avatar": "https://images.unsplash.com/photo-1576558656222-ba66febe3dec?crop=entropy&cs=srgb&fm=jpg&w=400&q=80",
     "bio": "Abogado y docente. Aborda libertad de expresión, libertad religiosa y derechos humanos."},
]

IMAGES = {
    "actualidad": [
        "https://images.unsplash.com/photo-1561491432-82f2b22a263e?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1561489396-888724a1543d?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1561089489-f13d5e730d72?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1698993082050-19ca94c62fb8?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1758270704384-9df36d94a29d?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1509062522246-3755977927d7?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1771245790524-8c87eb050cfd?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1761926966550-f6e801e445e7?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
    ],
    "culturas": [
        "https://images.pexels.com/photos/37661134/pexels-photo-37661134.jpeg?auto=compress&cs=tinysrgb&w=1200",
        "https://images.unsplash.com/photo-1630046656839-4bc3d976f4c7?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1674362217324-53167c4ad647?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.pexels.com/photos/8257790/pexels-photo-8257790.jpeg?auto=compress&cs=tinysrgb&w=1200",
        "https://images.unsplash.com/photo-1775817647097-04b0cfad5cd2?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1778605503600-3135410912a6?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1561089489-f13d5e730d72?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.pexels.com/photos/37661134/pexels-photo-37661134.jpeg?auto=compress&cs=tinysrgb&w=1200&dpr=2",
    ],
    "historias": [
        "https://images.unsplash.com/photo-1752778965485-833c0cadaf88?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1651534400411-eaf227f82ee4?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1766999712946-53366b089e26?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1771749141621-cf9a4d91c14e?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1627895455370-41133db7fd9c?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1651387637380-fbc23c0dc288?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1768052271674-f1588f4789ba?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1784253264919-cfde3c09b658?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
    ],
    "sociedad": [
        "https://images.unsplash.com/photo-1777048938808-ad534e2a60ce?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1761926966550-f6e801e445e7?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1784498919268-cd84f3bb41eb?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1758225490876-d7ea8595ddc2?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1771245790524-8c87eb050cfd?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1561089489-f13d5e730d72?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1509062522246-3755977927d7?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1627895455370-41133db7fd9c?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
    ],
    "mundo": [
        "https://images.unsplash.com/photo-1589519160732-57fc498494f8?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1663427929868-3941f957bb36?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1663427929917-333d88949f7a?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1451187580459-43490279c0fa?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1768052271674-f1588f4789ba?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1651387637380-fbc23c0dc288?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1784253264919-cfde3c09b658?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1777048938808-ad534e2a60ce?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
    ],
    "especiales": [
        "https://images.unsplash.com/photo-1711439858551-c96a3c310075?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1569016832321-084c128adeb8?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1723056939855-d2562575d271?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1647255748526-25cdb76ce823?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1611320208657-a27898713c76?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1500067803284-4304564c8655?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1589519160732-57fc498494f8?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1777048938808-ad534e2a60ce?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
    ],
    "multimedia": [
        "https://images.unsplash.com/photo-1554200876-907f9286c2a1?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1554200876-980213841c94?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1644767479973-a053733ef283?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1617458740103-101b37048afc?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1711439858551-c96a3c310075?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1569016832321-084c128adeb8?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1554200876-907f9286c2a1?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80&dpr=2",
        "https://images.unsplash.com/photo-1617458740103-101b37048afc?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80&dpr=2",
    ],
    "opinion": [
        "https://images.unsplash.com/photo-1771245790524-8c87eb050cfd?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1451187580459-43490279c0fa?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1758225490876-d7ea8595ddc2?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1589519160732-57fc498494f8?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1777048938808-ad534e2a60ce?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
        "https://images.unsplash.com/photo-1661926966550-f6e801e445e7?crop=entropy&cs=srgb&fm=jpg&w=1200&q=80",
    ],
}

# (title, bajada, tags, subcategoria)
ARTICLES_DATA = {
    "actualidad": [
        ("Comunidades que transforman sus ciudades desde el trabajo colectivo", "Vecinos, organizaciones barriales e instituciones ensayan nuevas formas de resolver problemas comunes sin esperar respuestas externas.", ["comunidad", "ciudad", "participación"], "Comunidades"),
        ("El desafío de convivir en sociedades cada vez más diversas", "La diversidad cultural crece en las grandes ciudades y plantea preguntas sobre cómo compartir el espacio público.", ["diversidad", "convivencia"], "Sociedad"),
        ("Instituciones y comunidades: nuevas formas de participación ciudadana", "Presupuestos participativos, consejos vecinales y consultas abiertas redefinen la relación entre el Estado y la gente.", ["instituciones", "participación", "derechos"], "Instituciones"),
        ("Libertad de expresión y convivencia: los debates de una sociedad plural", "¿Dónde termina la libertad de uno y empieza el respeto por el otro? Especialistas analizan un debate abierto.", ["libertad de expresión", "convivencia"], "Derechos"),
        ("Educación: el aula como primer espacio de encuentro entre culturas", "Docentes cuentan cómo la escuela se convierte en un laboratorio cotidiano de convivencia y diálogo.", ["educación", "diversidad"], "Educación"),
        ("Libertad religiosa: cómo se garantiza la práctica de la fe en espacios públicos", "Un repaso por los marcos que regulan la vida religiosa en instituciones, escuelas y lugares de trabajo.", ["libertad religiosa", "derechos"], "Derechos"),
        ("Acontecimientos comunitarios que marcan la agenda local", "Ferias, encuentros y celebraciones que reúnen a miles de personas y fortalecen el tejido social.", ["comunidad", "cultura"], "Comunidades"),
        ("Derechos y ciudadanía: qué significa hoy participar de la vida pública", "Más allá del voto, la participación ciudadana se expresa de formas nuevas y cotidianas.", ["derechos", "ciudadanía"], "Derechos"),
    ],
    "culturas": [
        ("Tradiciones que cruzaron fronteras y encontraron un nuevo hogar", "Costumbres que viajaron con las personas migrantes y hoy forman parte del paisaje cultural de nuevas ciudades.", ["tradiciones", "inmigración", "identidad"], "Colectividades"),
        ("Una mesa, muchas culturas: la gastronomía como memoria colectiva", "Recetas heredadas que guardan historias de familia, territorio y pertenencia.", ["gastronomía", "memoria"], "Gastronomía"),
        ("Cómo las nuevas generaciones mantienen vivas las tradiciones de sus familias", "Jóvenes que reinterpretan las costumbres de sus abuelos sin dejar de mirar hacia adelante.", ["tradiciones", "identidad", "generaciones"], "Identidad"),
        ("Fiestas, música e identidad: cuando una comunidad comparte su historia", "Las celebraciones populares como escenario donde una colectividad se muestra y se reconoce.", ["música", "celebraciones", "comunidad"], "Celebraciones"),
        ("Lenguas que resisten: el desafío de transmitir la palabra heredada", "Comunidades que trabajan para que sus idiomas no se pierdan entre generación y generación.", ["lenguas", "patrimonio"], "Lenguas"),
        ("Patrimonio vivo: oficios y saberes que se transmiten de mano en mano", "Artesanos y portadores de tradiciones sostienen conocimientos que ningún manual reemplaza.", ["patrimonio", "oficios"], "Patrimonio"),
        ("Inmigración e identidad: la doble pertenencia como forma de vida", "Personas que habitan dos culturas a la vez y construyen desde ahí una identidad propia.", ["inmigración", "identidad"], "Inmigración"),
        ("Pueblos y comunidades: la riqueza de un país que se cuenta en plural", "Un recorrido por la diversidad de comunidades que conviven y aportan a la vida cultural.", ["comunidades", "diversidad", "cultura"], "Pueblos"),
    ],
    "historias": [
        ("Llegó con una valija y convirtió una nueva ciudad en su hogar", "El relato de quien dejó todo atrás y encontró, en un lugar desconocido, una vida por construir.", ["migración", "vida"], "Historias de vida"),
        ("Dos generaciones, dos países y una misma historia familiar", "Padres e hijos que comparten un apellido, una lengua y dos maneras distintas de mirar el mundo.", ["familia", "memoria"], "Familias"),
        ("Las personas detrás de las comunidades que construyen puentes", "Referentes anónimos que sostienen el trabajo diario que casi nunca aparece en los titulares.", ["comunidad", "referentes"], "Referentes"),
        ("Una tradición heredada que continúa viva después de décadas", "La historia de una costumbre familiar que sobrevivió a mudanzas, distancias y olvidos.", ["tradición", "memoria"], "Memoria"),
        ("El encuentro entre culturas que empezó con un plato de comida", "Cómo una vecindad diversa terminó tejiendo lazos que ninguno de sus protagonistas imaginaba.", ["encuentro", "integración"], "Integración"),
        ("La maestra que aprendió los idiomas de sus alumnos", "Una educadora decidió que, para enseñar, primero tenía que entender de dónde venían.", ["educación", "integración"], "Testimonios"),
        ("Volver al lugar de origen: el viaje que ordena una historia", "Después de años lejos, una familia regresa para reencontrarse con su pasado.", ["memoria", "identidad"], "Historias de vida"),
        ("Personas anónimas, historias que merecen ser contadas", "Vidas comunes que, miradas de cerca, revelan lo extraordinario de lo cotidiano.", ["testimonios", "vida"], "Testimonios"),
    ],
    "sociedad": [
        ("Convivir con las diferencias: uno de los grandes desafíos de nuestro tiempo", "La convivencia en sociedades diversas exige acuerdos, escucha y una idea compartida de respeto.", ["convivencia", "diversidad"], "Convivencia"),
        ("Libertad religiosa: qué significa vivir la propia fe en una sociedad diversa", "Creyentes y no creyentes reflexionan sobre cómo compartir un espacio común sin renunciar a las convicciones.", ["libertad religiosa", "derechos"], "Derechos"),
        ("Discriminación silenciosa: cuando el prejuicio forma parte de la vida cotidiana", "No siempre se expresa con violencia: a veces la discriminación se cuela en gestos, chistes y silencios.", ["discriminación", "derechos"], "Discriminación"),
        ("Diálogo frente al conflicto: experiencias que buscan reconstruir vínculos", "Iniciativas que apuestan al encuentro allí donde parecía imposible tender un puente.", ["diálogo", "conflicto"], "Diálogo social"),
        ("Integración e inclusión: cómo se construye una sociedad para todos", "El desafío de incluir sin borrar las diferencias que hacen única a cada persona.", ["integración", "inclusión"], "Inclusión"),
        ("Educación y equidad: la escuela como herramienta contra la desigualdad", "Especialistas analizan el papel de la educación para reducir brechas sociales.", ["educación", "pobreza"], "Educación"),
        ("Migración y derechos: los desafíos de recibir y ser recibido", "Qué significa garantizar derechos en contextos de movilidad humana creciente.", ["migración", "derechos humanos"], "Migración"),
        ("Problemáticas comunitarias: cuando el barrio se organiza para responder", "Vecinos que enfrentan juntos desafíos que las respuestas individuales no alcanzan a resolver.", ["comunidad", "convivencia"], "Comunidades"),
    ],
    "mundo": [
        ("Por qué los conflictos religiosos rara vez tienen una sola causa", "Historia, territorio, economía y poder suelen entrelazarse detrás de tensiones que parecen solo religiosas.", ["conflictos", "religión"], "Análisis"),
        ("Diásporas: comunidades que mantienen su identidad lejos de su territorio de origen", "Cómo se sostienen la lengua, la memoria y las tradiciones a miles de kilómetros de casa.", ["diásporas", "identidad"], "Migraciones"),
        ("Religión, territorio e identidad: claves para comprender algunos conflictos contemporáneos", "Una guía explicativa para entender tensiones que atraviesan generaciones y fronteras.", ["religión", "geopolítica"], "Análisis"),
        ("Qué ocurre con las comunidades civiles cuando comienza una guerra", "Un texto explicativo sobre las consecuencias humanitarias que enfrentan las poblaciones civiles.", ["guerra", "crisis humanitaria"], "Derechos humanos"),
        ("Migraciones globales: por qué las personas se van y qué buscan al llegar", "Las causas estructurales que explican los grandes movimientos de población en el mundo.", ["migraciones", "derechos humanos"], "Migraciones"),
        ("Crisis humanitarias: cómo se organiza la ayuda cuando todo colapsa", "Una mirada explicativa al trabajo de organizaciones que asisten a poblaciones afectadas.", ["crisis humanitaria", "derechos humanos"], "Derechos humanos"),
        ("Persecución y libertad de creencias: un problema que persiste en el mundo", "Contexto histórico sobre las tensiones en torno a la libertad religiosa a escala global.", ["libertad religiosa", "derechos humanos"], "Derechos humanos"),
        ("Relaciones entre comunidades: experiencias internacionales de convivencia", "Casos que muestran que la coexistencia entre culturas distintas es posible y necesaria.", ["comunidades", "convivencia"], "Internacional"),
    ],
    "especiales": [
        ("Informe especial: las rutas invisibles de la migración regional", "Una investigación de profundidad sobre los caminos, riesgos y esperanzas de quienes migran.", ["investigación", "migración"], "Investigación"),
        ("Cronología: décadas de convivencia entre colectividades", "Una línea de tiempo que reconstruye cómo se fue tejiendo la diversidad cultural.", ["cronología", "cultura"], "Cronología"),
        ("Documental: voces de una generación entre dos mundos", "Un trabajo audiovisual sobre jóvenes que crecen entre la cultura heredada y la del lugar donde viven.", ["documental", "identidad"], "Documental"),
        ("Análisis: cómo se financia y sostiene el trabajo comunitario", "Un recorrido por los recursos, límites y desafíos de las organizaciones sociales.", ["análisis", "comunidad"], "Análisis"),
        ("Cobertura especial: la memoria como derecho colectivo", "Un especial multimedia sobre iniciativas que preservan la memoria de comunidades enteras.", ["memoria", "derechos"], "Cobertura"),
        ("Entrevista extensa: una vida dedicada al diálogo entre culturas", "Conversación en profundidad con un referente del trabajo intercultural.", ["entrevista", "cultura"], "Entrevista"),
        ("Informe: educación intercultural, avances y deudas pendientes", "Datos y testimonios sobre cómo la escuela aborda la diversidad.", ["investigación", "educación"], "Investigación"),
        ("Especial: el largo camino hacia la inclusión efectiva", "Un trabajo periodístico sobre las barreras que aún enfrentan muchas comunidades.", ["inclusión", "derechos"], "Cobertura"),
    ],
    "multimedia": [
        ("Video: recorrido por una feria de colectividades", "Imágenes de un encuentro que reúne gastronomía, música y tradiciones de distintas comunidades.", ["video", "cultura"], "Videos"),
        ("Entrevista audiovisual: la palabra de una referente comunitaria", "Una conversación filmada sobre el trabajo diario de construir comunidad.", ["entrevista", "video"], "Entrevistas"),
        ("Podcast NEXODUM: historias que nos conectan, episodio 1", "El primer episodio de nuestro podcast dedicado a las historias detrás de las comunidades.", ["podcast", "audio"], "Podcast"),
        ("Documental: memorias de la migración", "Un documental que reconstruye, a través de testimonios, la experiencia de migrar.", ["documental", "migración"], "Documentales"),
        ("Galería: rostros de la diversidad", "Una serie fotográfica que retrata la pluralidad de una sociedad en movimiento.", ["galería", "fotografía"], "Galerías"),
        ("Transmisión: cobertura en vivo de un encuentro cultural", "Espacio preparado para transmisiones en directo de eventos y coberturas especiales.", ["transmisión", "en vivo"], "Transmisiones"),
        ("Podcast NEXODUM: diálogos sobre convivencia, episodio 2", "Especialistas conversan sobre los desafíos de convivir en la diferencia.", ["podcast", "audio"], "Podcast"),
        ("Video reportaje: el barrio que se reinventó", "Un recorrido audiovisual por una comunidad que transformó su entorno.", ["video", "comunidad"], "Videos"),
    ],
    "opinion": [
        ("Convivir no es tolerar: es reconocer al otro", "La convivencia real empieza cuando dejamos de soportar la diferencia y empezamos a valorarla.", ["convivencia", "diversidad"], "Sociedad"),
        ("Las diásporas también son una forma de patria", "Pensar la identidad más allá del territorio en un mundo en movimiento.", ["diásporas", "identidad"], "Internacional"),
        ("Migrar no es un delito: es un derecho y una historia", "Cada persona que migra carga una biografía que merece ser escuchada antes que juzgada.", ["migración", "derechos"], "Migraciones"),
        ("Libertad de expresión: un derecho que también implica responsabilidad", "Defender la palabra libre exige, al mismo tiempo, cuidar la convivencia democrática.", ["libertad de expresión", "derechos"], "Derechos"),
        ("El periodismo que necesitamos escucha antes de opinar", "Una reflexión sobre el oficio de contar realidades complejas sin simplificarlas.", ["periodismo", "ética"], "Medios"),
        ("La memoria como antídoto contra el prejuicio", "Recordar de dónde venimos ayuda a entender por qué el otro no es una amenaza.", ["memoria", "convivencia"], "Sociedad"),
    ],
}

SPECIAL_TYPE = {
    "actualidad": "noticia", "culturas": "noticia", "historias": "reportaje",
    "sociedad": "noticia", "mundo": "noticia", "especiales": "investigacion",
    "multimedia": "video", "opinion": "opinion",
}

CATEGORY_LABELS = {
    "actualidad": "Actualidad", "culturas": "Culturas", "historias": "Historias",
    "sociedad": "Sociedad", "mundo": "Mundo", "especiales": "Especiales",
    "multimedia": "Multimedia", "opinion": "Opinión",
}


def build_body(title, bajada, category):
    demo_note = ("Este es un contenido de demostración (DEMO) elaborado con fines editoriales "
                 "e ilustrativos. No describe hechos reales ni personas reales.")
    if category == "mundo":
        demo_note = ("Contenido explicativo de demostración (DEMO). No presenta acontecimientos "
                     "ficticios como noticias reales; su objetivo es contextualizar y explicar.")
    blocks = [
        {"type": "paragraph", "text": f"{bajada} A lo largo de esta nota, NEXODUM propone una mirada que combina el rigor de los datos con la escucha de las voces protagonistas, en línea con su compromiso editorial de informar con pluralidad y responsabilidad."},
        {"type": "paragraph", "text": "Las realidades que atraviesan a las comunidades rara vez se explican con una sola causa. Por eso, este trabajo intenta poner en contexto los distintos factores que se entrelazan, evitando las simplificaciones y las conclusiones apresuradas."},
        {"type": "subtitle", "text": "El contexto detrás de los hechos"},
        {"type": "paragraph", "text": "Comprender un fenómeno social exige mirar más allá del episodio puntual. Historia, cultura, economía y relaciones humanas conforman un entramado que da sentido a lo que ocurre y que, muchas veces, permanece invisible en la superficie de la noticia."},
        {"type": "quote", "text": "Contar bien una realidad empieza por escuchar a quienes la viven todos los días."},
        {"type": "paragraph", "text": "En diálogo con especialistas y referentes, se abren preguntas que no siempre tienen respuestas cerradas. Esa incomodidad, lejos de ser un problema, es parte del oficio periodístico: mostrar la complejidad sin renunciar a la claridad."},
        {"type": "subtitle", "text": "Voces que aportan a la conversación"},
        {"type": "paragraph", "text": "El aporte de las comunidades, las instituciones y la ciudadanía resulta central para pensar salidas colectivas. NEXODUM sostiene que la diversidad de miradas no debilita el debate público: lo enriquece y lo vuelve más honesto."},
        {"type": "paragraph", "text": "Este material forma parte de la cobertura permanente de NEXODUM sobre sociedad, culturas, comunidades y actualidad, con el propósito de generar espacios de conocimiento y diálogo."},
        {"type": "demo", "text": demo_note},
    ]
    return blocks


def generate_articles():
    """Return list of article dicts ready to insert (without _id)."""
    articles = []
    now = datetime.now(timezone.utc)
    idx = 0
    for category, items in ARTICLES_DATA.items():
        imgs = IMAGES[category]
        for i, (title, bajada, tags, subcat) in enumerate(items):
            if category == "opinion":
                author = OPINION_AUTHORS[i % len(OPINION_AUTHORS)]
            else:
                author = AUTHORS[(idx) % len(AUTHORS)]
            body = build_body(title, bajada, category)
            words = sum(len(b["text"].split()) for b in body)
            reading = max(3, round(words / 180) + 2)
            published = now - timedelta(days=idx, hours=(idx * 3) % 24)
            art = {
                "id": f"seed-{category}-{i+1}",
                "slug": slugify(title),
                "title": title,
                "subtitle": bajada,
                "excerpt": bajada[:160],
                "content": body,
                "category": category,
                "subcategory": subcat,
                "author": author["name"],
                "author_id": author["id"],
                "author_role": author.get("role", ""),
                "author_avatar": author.get("avatar", ""),
                "author_bio": author.get("bio", ""),
                "date": published.isoformat(),
                "image": imgs[i % len(imgs)],
                "image_caption": f"Imagen ilustrativa · {CATEGORY_LABELS[category]} · Contenido DEMO",
                "image_alt": title,
                "image_credit": "NEXODUM / Banco de imágenes",
                "gallery": [imgs[(i + 1) % len(imgs)], imgs[(i + 2) % len(imgs)]],
                "video": "https://www.youtube.com/embed/dQw4w9WgXcQ" if category == "multimedia" else "",
                "sources": [] if category == "mundo" else [],
                "tags": tags,
                "featured": (i == 0 and category in ["actualidad", "mundo", "sociedad", "culturas", "historias"]),
                "breaking": (i < 2 and category in ["actualidad", "mundo"]),
                "status": "published",
                "type": SPECIAL_TYPE[category],
                "reading_time": reading,
                "is_demo": True,
                "voces": category in ["historias"] and i < 3,
                "investiga": category == "especiales" and i < 4,
                "editor_responsable": "Redacción NEXODUM",
                "editor_id": "",
                "review_note": "",
                "published_at": published.isoformat(),
                "created_at": published.isoformat(),
                "updated_at": published.isoformat(),
            }
            articles.append(art)
            idx += 1
    return articles
