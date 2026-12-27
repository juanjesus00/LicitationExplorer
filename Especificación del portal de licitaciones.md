# Especificación completa — Portal inteligente de licitaciones para empresas

> **Instrucción para el agente de código que reciba este documento**
>
> Construye una aplicación web funcional, completa y ejecutable en local siguiendo esta especificación. No te limites a crear una landing page ni datos de demostración sin lógica. Implementa frontend, backend, base de datos, autenticación, configuración de empresa, búsqueda adaptativa, detalle de licitaciones, favoritos/seguimiento, alertas simuladas, análisis de pliegos, matriz de cumplimiento y generación asistida de esquemas y borradores de memoria técnica.
>
> Si alguna integración externa no puede completarse sin credenciales, implementa igualmente la arquitectura, los adaptadores, los modelos, los endpoints, el manejo de errores y un modo demo con datos semilla realistas. Nunca dejes botones sin acción, pantallas vacías sin estado, rutas rotas ni funcionalidades principales como simples textos “próximamente”.
>
> Trabaja por fases, ejecuta la aplicación, corrige errores y verifica los flujos principales antes de entregar. Al finalizar, documenta cómo arrancar frontend y backend, variables de entorno, comandos de migración, carga de datos demo, credenciales demo y limitaciones reales.

---

## 1. Resumen del producto

### 1.1. Nombre provisional

**LicitaRadar** — nombre provisional sustituible desde configuración.

### 1.2. Propuesta de valor

Plataforma B2B que ayuda a empresas que venden productos o servicios a ayuntamientos, cabildos, diputaciones y otras administraciones locales a:

1. Descubrir licitaciones relevantes.
2. Filtrarlas por comunidad autónoma, provincia, isla, ayuntamiento, cabildo u órgano de contratación.
3. Recibir oportunidades adaptadas al perfil real de la empresa.
4. Entender rápidamente si una licitación encaja o no.
5. Analizar el pliego técnico y administrativo.
6. Detectar requisitos, riesgos y documentos obligatorios.
7. Crear una matriz de cumplimiento.
8. Generar el esquema de la memoria técnica según los criterios de puntuación.
9. Generar un borrador editable de la memoria técnica usando únicamente información verificable de la empresa.
10. Gestionar el seguimiento de oportunidades hasta la presentación y adjudicación.

La idea central no es ser “otro buscador de licitaciones”. El producto debe responder:

> **¿Qué licitaciones encajan con mi empresa, cuáles merece la pena estudiar y cómo preparo una oferta competitiva sin partir de cero?**

### 1.3. Usuario objetivo inicial

Empresas españolas, especialmente pymes, que prestan servicios o suministran productos a administraciones locales:

- Jardinería y zonas verdes.
- Riego, telegestión y eficiencia hídrica.
- Mantenimiento urbano.
- Limpieza viaria y de edificios.
- Alumbrado público.
- Medio ambiente y residuos.
- Obras y mantenimiento de infraestructuras.
- Tecnología, software y telecomunicaciones.
- Mobiliario y equipamiento urbano.
- Servicios sociales, culturales y deportivos.
- Consultoría e ingeniería.
- Suministros generales.

El lanzamiento inicial puede especializarse en **Canarias, ayuntamientos y cabildos**, pero la arquitectura debe permitir toda España desde el primer día.

### 1.4. Diferenciación

La configuración previa de la empresa es el núcleo del producto. La búsqueda, el ranking, las alertas, el análisis y la memoria técnica deben adaptarse a:

- Actividad y especialidades.
- Productos y servicios.
- Territorio de actuación.
- Capacidad económica y técnica.
- Personal, maquinaria y certificaciones.
- Experiencia previa.
- Presupuesto objetivo.
- Administraciones preferidas o excluidas.
- Palabras clave positivas y negativas.
- Documentación y evidencias disponibles.

---

## 2. Stack tecnológico obligatorio

### 2.1. Frontend

- React.
- Vite.
- TypeScript.
- React Router.
- TanStack Query para estado servidor, caché e invalidación.
- Zustand o Context API para estado global ligero de sesión/UI.
- React Hook Form + Zod para formularios y validación.
- Tailwind CSS.
- Componentes accesibles; se puede usar Radix UI o shadcn/ui si encaja con el proyecto.
- Lucide React para iconos.
- Recharts o equivalente para gráficos.
- date-fns para fechas.
- Axios o `fetch` encapsulado en una capa de servicios tipada.

No usar Next.js salvo que exista una razón técnica muy clara. El stack solicitado es **React + Vite**.

### 2.2. Backend

- Python.
- Django.
- Django REST Framework.
- PostgreSQL.
- Django ORM.
- Autenticación JWT con rotación de refresh tokens o sesiones seguras; preferentemente JWT para SPA.
- Celery + Redis para tareas asíncronas, ingestión, alertas, extracción documental y generación IA.
- Django Channels solo si se implementan notificaciones en tiempo real; no es obligatorio para el MVP.
- drf-spectacular para OpenAPI/Swagger.
- django-filter.
- django-cors-headers.
- Gunicorn en producción.
- WhiteNoise o almacenamiento externo para estáticos según despliegue.

### 2.3. Base de datos y búsqueda

- PostgreSQL como base principal.
- Extensión `pg_trgm` para búsqueda difusa.
- Full Text Search de PostgreSQL para títulos, descripciones y documentos.
- `pgvector` opcional para embeddings y búsqueda semántica.
- Índices para filtros frecuentes: estado, fechas, territorio, órgano, CPV, presupuesto y tipo de contrato.

No introducir Elasticsearch/OpenSearch en el MVP salvo necesidad demostrada. Diseñar la capa de búsqueda para poder sustituirla después.

### 2.4. IA y documentos

Arquitectura desacoplada mediante proveedores:

- Proveedor LLM configurable por variables de entorno.
- Embeddings configurables.
- Extracción de texto de PDF y DOCX.
- OCR opcional para PDFs escaneados.
- Almacenamiento de documentos en disco local en desarrollo y S3 compatible en producción.
- Registro de prompts, modelo, tokens, coste estimado, latencia y resultado cuando sea legalmente y técnicamente apropiado.
- Nunca enviar documentos privados de una empresa a otra ni reutilizarlos entre tenants.

El sistema debe funcionar en modo demo sin clave de IA mediante:

- Resúmenes extractivos básicos.
- Plantillas deterministas.
- Generación local simulada claramente identificada.
- Datos semilla.

### 2.5. Infraestructura de desarrollo

Incluir:

- `docker-compose.yml` para PostgreSQL y Redis.
- `.env.example` en frontend y backend.
- `README.md` completo.
- Scripts o comandos documentados para instalar, migrar, cargar semillas y arrancar.
- Configuración de linting y formato.
- Tests backend y frontend de flujos críticos.

---

## 3. Principios de producto y experiencia

### 3.1. Principios

1. **Adaptativo desde el primer minuto:** antes de mostrar resultados genéricos, guiar a la empresa para configurar su perfil.
2. **Explicabilidad:** cada recomendación debe explicar por qué encaja o no.
3. **Sin invenciones:** la IA no debe inventar certificaciones, experiencia, personal, maquinaria, plazos ni prestaciones.
4. **Trazabilidad:** cada requisito extraído debe enlazar con el documento y, si es posible, página o fragmento de origen.
5. **Revisión humana:** todo borrador generado es editable y requiere aprobación.
6. **Rapidez:** el usuario debe ver oportunidades útiles en menos de dos minutos desde el registro.
7. **Multiempresa:** una cuenta puede pertenecer a una o varias empresas; los datos deben aislarse por empresa/tenant.
8. **España y Canarias:** tratar correctamente comunidad autónoma, provincia, isla, cabildo, ayuntamiento, IVA e IGIC.
9. **Accesibilidad:** navegación por teclado, foco visible, etiquetas, contraste y textos alternativos.
10. **Diseño profesional B2B:** limpio, denso cuando hace falta, sin aspecto de plantilla genérica.

### 3.2. Tono visual

- Interfaz moderna, sobria y confiable.
- Color principal: azul institucional profundo o verde azulado.
- Acentos para estados: verde para encaje alto, ámbar para revisión, rojo para riesgo/exclusión.
- Tarjetas claras, tablas legibles y panel lateral de filtros.
- Tipografía sans-serif legible.
- Modo claro obligatorio; modo oscuro opcional si no compromete el alcance.
- Responsive completo: escritorio, tableta y móvil.

---

## 4. Roles y permisos

### 4.1. Roles de plataforma

- **Superadministrador:** gestiona fuentes, usuarios, empresas, planes y datos maestros.
- **Administrador de empresa:** configura la empresa, invita usuarios, gestiona suscripción y permisos.
- **Comercial / desarrollo de negocio:** busca oportunidades, crea alertas y gestiona pipeline.
- **Técnico:** analiza pliegos, completa matriz y edita memorias.
- **Lectura:** consulta oportunidades y documentos sin modificar.
- **Asesoría:** puede gestionar varias empresas cliente con permisos separados.

### 4.2. Reglas de autorización

- Todo recurso privado pertenece a una empresa.
- Un usuario solo accede a empresas donde tenga membresía activa.
- Los documentos de empresa nunca son visibles para otros tenants.
- Las memorias y análisis pertenecen a la empresa que los creó.
- Registrar auditoría de acciones sensibles: invitar usuarios, borrar documentos, generar memorias, exportar y cambiar plan.
- Los administradores de plataforma no deben acceder al contenido privado salvo herramientas explícitas y auditadas.

---

## 5. Flujo principal de usuario

### 5.1. Landing pública

Debe incluir:

- Propuesta de valor clara.
- Buscador público limitado de licitaciones.
- Filtros por comunidad autónoma, provincia y ayuntamiento.
- Ejemplos de oportunidades.
- Explicación del radar adaptativo.
- Explicación del análisis de pliegos y memoria técnica.
- Planes y precios orientativos.
- Preguntas frecuentes.
- CTA de registro y prueba gratuita.
- Páginas SEO por territorio y sector cuando sea viable.

La búsqueda pública puede mostrar datos básicos, pero las funciones adaptativas, alertas, análisis y memoria requieren cuenta.

### 5.2. Registro

Campos mínimos:

- Nombre.
- Email.
- Contraseña.
- Nombre de empresa.
- Aceptación de términos y privacidad.

Tras registrarse, llevar directamente al onboarding de empresa. No dejar al usuario en un dashboard vacío.

### 5.3. Onboarding y configuración previa de empresa

Este es un módulo crítico. Debe ser un asistente por pasos, guardando progreso y permitiendo volver después.

#### Paso 1: Datos básicos

- Razón social.
- Nombre comercial.
- CIF/NIF.
- Web.
- Email de contacto.
- Teléfono.
- Dirección.
- Comunidad autónoma.
- Provincia.
- Isla, si aplica.
- Municipio.
- Año de constitución.
- Número aproximado de empleados.
- Facturación anual aproximada o rango.
- Descripción breve de la empresa.

#### Paso 2: Actividad y oferta

- Sectores principales.
- Servicios prestados.
- Productos suministrados.
- Especialidades.
- Palabras clave positivas.
- Palabras clave negativas o actividades que no realiza.
- Códigos CPV sugeridos automáticamente a partir de la actividad.
- CPV principales y secundarios editables.
- CNAE opcional.
- Nivel de interés por tipo de contrato: servicios, suministros, obras, concesión u otros.

El sistema debe sugerir sinónimos. Ejemplo: si la empresa indica “riego y telegestión”, sugerir términos como:

- Zonas verdes.
- Jardinería.
- Infraestructura verde.
- Electroválvulas.
- Caudalímetros.
- Sensores de humedad.
- Automatización de riego.
- Mantenimiento de parques.
- Regeneración urbana.

#### Paso 3: Territorio

- Comunidades autónomas donde trabaja.
- Provincias.
- Islas.
- Municipios concretos.
- Ayuntamientos y cabildos prioritarios.
- Administraciones excluidas.
- Distancia máxima de desplazamiento.
- Capacidad de desplazar equipos o subcontratar localmente.
- Preferencia por contratos locales, insulares, provinciales o nacionales.

#### Paso 4: Capacidad y solvencia

- Presupuesto mínimo de interés.
- Presupuesto máximo asumible.
- Volumen anual de contratación pública deseado.
- Solvencia económica aproximada.
- Clasificación empresarial, si la tiene.
- Certificaciones: ISO, medioambientales, seguridad, sectoriales.
- Personal técnico disponible.
- Perfiles profesionales clave.
- Maquinaria, vehículos e instalaciones.
- Capacidad de formar UTE.
- Capacidad de subcontratar.
- Experiencia previa con administraciones.

#### Paso 5: Preferencias de oportunidad

- Plazo mínimo necesario para preparar oferta.
- Duración de contrato preferida.
- Procedimientos preferidos o excluidos.
- Interés en contratos menores.
- Interés en acuerdos marco.
- Interés en licitaciones con criterios subjetivos altos.
- Peso que da a precio frente a criterios técnicos.
- Nivel de riesgo aceptado.
- Frecuencia de alertas: inmediata, diaria o semanal.
- Canales: email y notificaciones internas; WhatsApp/Telegram solo como extensión futura.

#### Paso 6: Base de conocimiento documental

Permitir subir y clasificar:

- Presentación corporativa.
- Catálogo de productos y servicios.
- Fichas técnicas.
- Certificaciones.
- CV del equipo.
- Organigrama.
- Listado de maquinaria.
- Protocolos de calidad, seguridad y medio ambiente.
- Experiencia y referencias.
- Memorias técnicas anteriores.
- Plantillas corporativas.
- Logotipo e identidad visual.

Cada documento debe tener:

- Nombre.
- Tipo.
- Descripción.
- Fecha de vigencia, si aplica.
- Estado de extracción/indexación.
- Visibilidad interna.
- Versión.
- Etiquetas.
- Uso permitido para generación IA: sí/no.

#### Paso 7: Revisión y activación del radar

Mostrar resumen del perfil y permitir ajustar pesos:

- Relevancia sectorial.
- Territorio.
- Presupuesto.
- Capacidad.
- Plazo.
- Competencia.
- Criterios técnicos.

Al finalizar:

- Calcular oportunidades recomendadas.
- Crear alerta inicial.
- Llevar al dashboard con resultados personalizados.
- Mostrar porcentaje de completitud del perfil y qué falta para mejorar recomendaciones.

### 5.4. Edición posterior del perfil

Crear sección “Empresa” con pestañas:

- Datos generales.
- Actividad y CPV.
- Territorio.
- Capacidad y solvencia.
- Preferencias y alertas.
- Equipo y recursos.
- Certificaciones.
- Base documental.
- Usuarios y permisos.
- Suscripción.

Cada cambio relevante debe recalcular recomendaciones o marcar que el radar necesita actualización.

---

## 6. Modelo de datos

Diseñar modelos Django normalizados, con `created_at`, `updated_at`, índices y restricciones.

### 6.1. Usuarios y empresas

- `User`
- `Company`
- `CompanyMembership`
  - usuario, empresa, rol, estado, fecha de invitación/aceptación.
- `CompanyProfile`
  - descripción, empleados, facturación, capacidad, preferencias.
- `CompanySector`
- `CompanyService`
- `CompanyProduct`
- `CompanyKeyword`
  - término, tipo positivo/negativo, peso.
- `CompanyCPV`
  - código, descripción, principal/secundario, peso.
- `CompanyTerritory`
  - comunidad, provincia, isla, municipio, prioridad/exclusión.
- `CompanyCertification`
- `CompanyResource`
  - personal, maquinaria, vehículos, instalaciones.
- `CompanyExperience`
  - cliente/administración, objeto, importe, fechas, descripción, evidencias.
- `CompanyDocument`
  - archivo, tipo, extracción, indexación, vigencia, etiquetas, uso IA.
- `CompanyDocumentChunk`
  - fragmento, embedding opcional, página, metadatos.

### 6.2. Territorio y órganos

- `AutonomousCommunity`
- `Province`
- `Island`
- `Municipality`
- `ContractingAuthority`
  - nombre, tipo: ayuntamiento, cabildo, diputación, comunidad autónoma, empresa pública, otro.
  - territorio asociado.
  - NIF, web, perfil de contratante.
  - identificadores externos.
- `AuthorityAlias`
  - nombres alternativos para deduplicación.

Debe contemplarse que un cabildo no es un ayuntamiento y que en Canarias la organización territorial incluye islas y cabildos insulares.

### 6.3. Licitaciones

- `Tender`
  - identificador interno.
  - identificador externo y fuente.
  - expediente.
  - título.
  - descripción.
  - órgano de contratación.
  - tipo de contrato.
  - procedimiento.
  - estado.
  - CPV principal y secundarios.
  - presupuesto base sin impuestos.
  - impuestos estimados.
  - presupuesto con impuestos.
  - tipo impositivo: IVA, IGIC, otro/no consta.
  - valor estimado.
  - moneda.
  - fecha de publicación.
  - fecha límite de presentación.
  - fecha de apertura, si consta.
  - duración y prórrogas.
  - lugar de ejecución.
  - comunidad, provincia, isla y municipio.
  - URL oficial.
  - fecha de última sincronización.
  - hash de contenido para detectar cambios.
- `TenderLot`
  - lote, título, presupuesto, CPV, estado.
- `TenderDocument`
  - tipo: PPT, PCAP, anuncio, anexo, aclaración, acta, adjudicación, otro.
  - archivo o URL oficial.
  - texto extraído.
  - hash, páginas, fecha.
- `TenderCriterion`
  - nombre, tipo, puntuación máxima, descripción, fórmula si consta.
- `TenderRequirement`
  - requisito, categoría, obligatorio, fuente documental, página/fragmento.
- `TenderEvent`
  - publicación, modificación, aclaración, ampliación, suspensión, adjudicación, desierta, formalización.
- `TenderAward`
  - adjudicatario, importe, fecha, baja, número de licitadores si consta.
- `TenderSourceRecord`
  - fuente, payload original o referencia, fecha de ingestión, estado.

### 6.4. Interacción de empresa con licitaciones

- `CompanyTenderMatch`
  - empresa, licitación, puntuación total, desglose JSON, motivos, riesgos, fecha de cálculo, versión del algoritmo.
- `SavedTender`
  - favorita, estado pipeline, responsable, prioridad, notas.
- `TenderPipelineStage`
  - nueva, en estudio, pendiente documentación, preparando oferta, presentada, adjudicada, perdida, descartada.
- `TenderTask`
  - tarea, responsable, vencimiento, estado.
- `TenderNote`
- `TenderChecklistItem`
- `AlertRule`
- `AlertDelivery`
- `Notification`

### 6.5. Análisis y memoria técnica

- `TenderAnalysis`
  - empresa, licitación, estado, resumen, riesgos, requisitos, criterios, modelo usado, fecha.
- `ComplianceMatrix`
- `ComplianceItem`
  - requisito, respuesta, evidencia, estado: cumple, parcial, no cumple, desconocido, no aplica.
  - fuente del requisito y fuente de la evidencia.
- `TechnicalMemory`
  - empresa, licitación, título, estado, versión, plantilla, responsable.
- `TechnicalMemorySection`
  - orden, título, objetivo, criterio asociado, puntuación objetivo, contenido, estado, fuentes usadas.
- `TechnicalMemoryVersion`
  - snapshot, autor, fecha, cambios.
- `AIJob`
  - tipo, estado, entrada, salida, proveedor, modelo, tokens, coste, error.
- `GeneratedClaim`
  - afirmación generada, estado de verificación, fuentes, sección asociada.

### 6.6. Suscripciones

- `Plan`
- `Subscription`
- `UsageCounter`
  - alertas, análisis, memorias, documentos indexados, usuarios.
- `Invoice` solo si se integra facturación; en MVP puede ser estructura preparada para Stripe.

---

## 7. Ingestión de datos de licitaciones

### 7.1. Fuentes previstas

Diseñar adaptadores independientes para:

1. Plataforma de Contratación del Sector Público y sus datos abiertos.
2. Plataformas autonómicas de contratación.
3. Perfiles de contratante de ayuntamientos y cabildos cuando no estén agregados.
4. TED para contratos europeos, como fase posterior.
5. Importación manual CSV/JSON para administración y pruebas.
6. Datos semilla para demo.

No hacer scraping frágil como única estrategia. Priorizar datos abiertos, feeds y APIs oficiales. Respetar términos de uso, robots, límites y atribución de fuentes.

### 7.2. Pipeline de ingestión

Cada adaptador debe:

- Descargar o recibir registros.
- Guardar payload original o referencia.
- Normalizar campos.
- Resolver territorio y órgano.
- Deduplicar por fuente, expediente, órgano y URL oficial.
- Detectar cambios mediante hash.
- Crear eventos de modificación.
- Descargar o enlazar documentos oficiales.
- Extraer texto cuando sea posible.
- Clasificar CPV y sector.
- Recalcular matches afectados.
- Registrar errores sin detener todo el proceso.
- Ser idempotente: ejecutarlo dos veces no debe duplicar licitaciones.

### 7.3. Calidad de datos

- Mostrar siempre fuente y enlace oficial.
- Mostrar fecha de última actualización.
- Indicar si un dato no consta.
- No inventar presupuesto, plazo ni órgano.
- Distinguir presupuesto sin impuestos, impuestos y total.
- Gestionar IGIC en Canarias e IVA en península/Baleares según corresponda, sin asumir automáticamente si la fuente no lo aclara.
- Normalizar fechas con zona horaria `Europe/Madrid` y mostrar correctamente en Canarias cuando proceda.
- Conservar historial de cambios relevantes.

### 7.4. Datos semilla

Crear semillas realistas y variadas:

- Al menos 40 licitaciones.
- Varias comunidades autónomas.
- Canarias con ayuntamientos y cabildos de distintas islas.
- Sectores: zonas verdes/riego, limpieza, alumbrado, tecnología, mantenimiento, suministros y servicios sociales.
- Estados: en plazo, próxima a cerrar, adjudicada, desierta y cerrada.
- Presupuestos variados.
- Criterios de adjudicación y documentos de ejemplo.
- Una empresa demo de jardinería, riego y telegestión.
- Usuarios demo con roles.

Los datos semilla deben identificarse como demo en entorno de desarrollo, pero la interfaz debe verse como producto real.


---

## 8. Búsqueda y descubrimiento

### 8.1. Buscador principal

Debe permitir búsqueda por texto libre con:

- Coincidencia exacta y parcial.
- Sinónimos sectoriales.
- Búsqueda en título, descripción, órgano, expediente y documentos extraídos.
- Sugerencias mientras escribe.
- Corrección tolerante a acentos y errores leves.
- Historial de búsquedas recientes.
- Guardar búsqueda como alerta.

### 8.2. Filtros obligatorios

- Comunidad autónoma.
- Provincia.
- Isla.
- Ayuntamiento.
- Cabildo/diputación.
- Órgano de contratación.
- Sector.
- CPV.
- Tipo de contrato.
- Procedimiento.
- Estado.
- Fecha límite: hoy, 3 días, 7 días, 15 días, 30 días, rango.
- Fecha de publicación.
- Presupuesto mínimo y máximo.
- Duración del contrato.
- Solo recomendadas para mi empresa.
- Solo guardadas.
- Solo con documentos disponibles.
- Solo con criterios técnicos/subjetivos.
- Excluir descartadas.
- Palabras incluidas y excluidas.

Los filtros territoriales deben ser dependientes:

- Al elegir comunidad, limitar provincias e islas.
- Al elegir provincia/isla, limitar municipios y órganos.
- Permitir selección múltiple.
- Mostrar chips eliminables.
- Reflejar filtros en URL para compartir y volver atrás sin perder estado.

### 8.3. Ordenación

- Mayor encaje con mi empresa.
- Fecha límite más cercana.
- Publicación más reciente.
- Mayor presupuesto.
- Menor presupuesto.
- Mayor puntuación técnica disponible.
- Mejor relación presupuesto/plazo de preparación.

### 8.4. Tarjeta de licitación

Cada resultado debe mostrar:

- Título.
- Órgano y territorio.
- Estado y días restantes.
- Presupuesto.
- Fecha límite.
- Tipo de contrato y CPV principal.
- Puntuación de encaje si hay empresa configurada.
- Motivos principales del encaje.
- Riesgos o alertas.
- Acciones: ver detalle, guardar, descartar, crear alerta similar, analizar.

### 8.5. Vista de resultados

- Lista/tarjetas en escritorio.
- Tabla opcional para usuarios profesionales.
- Panel de filtros lateral o superior.
- Paginación o scroll infinito controlado.
- Estados de carga con skeletons.
- Estado vacío con sugerencias para ampliar filtros.
- Contador de resultados.
- Guardar vista o búsqueda.

---

## 9. Motor adaptativo de recomendación

### 9.1. Objetivo

Ordenar y explicar oportunidades según el perfil de empresa. No debe ser una caja negra.

### 9.2. Señales

Calcular subpuntuaciones de 0 a 100:

1. **Sector y actividad:** CPV, palabras clave, servicios/productos y sinónimos.
2. **Territorio:** comunidad, provincia, isla, municipio y órgano prioritario.
3. **Presupuesto:** encaje con mínimo/máximo y capacidad.
4. **Capacidad y solvencia:** requisitos frente a perfil.
5. **Plazo:** tiempo suficiente para preparar oferta.
6. **Tipo de contrato y procedimiento:** preferencias de empresa.
7. **Criterios de adjudicación:** peso técnico frente a precio.
8. **Experiencia:** similitud con contratos anteriores.
9. **Competencia histórica:** licitadores y adjudicatarios habituales, si hay datos.
10. **Riesgo:** requisitos desconocidos, certificaciones ausentes, plazo corto o presupuesto desproporcionado.

### 9.3. Puntuación total

- Combinación ponderada configurable por empresa.
- Penalizaciones por palabras negativas, territorio excluido u órgano excluido.
- Si falta información, no asumir cumplimiento: marcar incertidumbre.
- Guardar desglose y versión del algoritmo.
- Recalcular al cambiar perfil o licitación.

### 9.4. Explicación

Ejemplo de salida:

> **Encaje 88/100**
>
> - Coincide con riego, telegestión y zonas verdes.
> - Ayuntamiento prioritario en tu territorio.
> - Presupuesto dentro de tu rango objetivo.
> - Quedan 11 días para presentar.
> - Riesgo: el pliego exige una certificación que no consta en tu perfil.

### 9.5. Aprendizaje por feedback

Permitir acciones:

- Me interesa.
- No me interesa.
- No es mi sector.
- Fuera de mi territorio.
- Presupuesto demasiado bajo/alto.
- No cumplimos requisitos.
- Ya la conocíamos.
- Presentada.
- Ganada/perdida.

Usar feedback para ajustar recomendaciones futuras de forma transparente y reversible. No aplicar cambios opacos imposibles de auditar.

### 9.6. Alertas adaptativas

Crear reglas a partir del perfil o de una búsqueda:

- Nombre de alerta.
- Filtros y umbral mínimo de encaje.
- Frecuencia.
- Canal.
- Destinatarios.
- Solo nuevas, solo cambios o ambas.
- Pausar, editar, duplicar y eliminar.
- Historial de envíos.
- Vista previa de resultados que activaría la alerta.

Email de alerta con:

- Nuevas oportunidades ordenadas por encaje.
- Motivos.
- Fecha límite.
- Presupuesto.
- Enlace directo.
- Cambios en licitaciones seguidas.
- Opción de ajustar preferencias.

---

## 10. Detalle de licitación

### 10.1. Cabecera

- Título.
- Expediente.
- Órgano.
- Territorio.
- Estado.
- Cuenta atrás hasta cierre.
- Presupuesto y valor estimado.
- Fecha límite exacta y zona horaria.
- Enlace oficial.
- Fuente y última actualización.
- Acciones: guardar, seguir, descartar, compartir internamente, analizar, crear memoria.

### 10.2. Pestañas

1. **Resumen**
   - Objeto.
   - Datos económicos.
   - Plazos.
   - Lugar de ejecución.
   - Tipo y procedimiento.
   - CPV.
   - Lotes.
   - Encaje con la empresa.

2. **Documentos**
   - PPT, PCAP, anexos, aclaraciones y otros.
   - Descarga o enlace oficial.
   - Vista previa si es posible.
   - Estado de extracción.
   - Subida manual de documentos si faltan.

3. **Requisitos**
   - Solvencia.
   - Certificaciones.
   - Personal y medios.
   - Documentación administrativa.
   - Garantías.
   - Condiciones especiales.
   - Fuente de cada requisito.

4. **Criterios de adjudicación**
   - Criterios automáticos y subjetivos.
   - Puntuación.
   - Fórmulas.
   - Recomendación de dónde concentrar esfuerzo.

5. **Análisis IA**
   - Resumen ejecutivo.
   - Oportunidad y riesgos.
   - Preguntas que debe resolver el técnico.
   - Recomendación: presentarse, estudiar, descartar o pedir aclaración.

6. **Matriz de cumplimiento**
   - Requisito, respuesta, evidencia y estado.

7. **Memoria técnica**
   - Esquema, borrador, versiones y exportación.

8. **Seguimiento**
   - Estado pipeline.
   - Responsable.
   - Tareas.
   - Notas.
   - Checklist.
   - Historial de cambios.

9. **Historial y competencia**
   - Licitaciones anteriores similares.
   - Adjudicatarios.
   - Importes y bajas.
   - Próximos vencimientos relacionados, si se conocen.

### 10.3. Advertencias

Mostrar avisos cuando:

- Queden menos de 72 horas.
- Haya modificaciones recientes.
- Falte documentación.
- El presupuesto supere capacidad declarada.
- Exista un requisito no acreditado.
- La fecha límite tenga posible diferencia horaria península/Canarias.
- El análisis IA tenga baja confianza.

---

## 11. Análisis inteligente de pliegos

### 11.1. Entradas

- Documentos oficiales de la licitación.
- Documentos subidos manualmente.
- Perfil y base documental de la empresa.
- Criterios y requisitos extraídos.

### 11.2. Proceso

1. Extraer texto y metadatos.
2. Dividir en fragmentos con referencia a documento y página.
3. Clasificar fragmentos: objeto, requisitos, criterios, plazos, penalizaciones, medios, garantías, etc.
4. Extraer datos estructurados.
5. Contrastar con perfil de empresa.
6. Generar resumen, riesgos y preguntas.
7. Permitir corrección manual de datos extraídos.
8. Registrar confianza y fuentes.

### 11.3. Salidas

- Resumen ejecutivo en lenguaje claro.
- Datos clave.
- Requisitos obligatorios.
- Criterios puntuables.
- Documentos a presentar.
- Riesgos de exclusión.
- Dudas o contradicciones.
- Posibles aclaraciones a solicitar.
- Recomendación de presentarse o no, con motivos.
- Estimación de esfuerzo de preparación: bajo, medio, alto.
- Checklist inicial.

### 11.4. Reglas anti-invención

- Citar documento y página/fragmento para requisitos y criterios.
- Si no consta, decir “no consta”.
- No completar datos económicos o fechas por inferencia.
- Separar hechos, inferencias y recomendaciones.
- Mostrar nivel de confianza.
- Permitir al usuario corregir y bloquear correcciones para regeneraciones futuras.

---

## 12. Matriz de cumplimiento

### 12.1. Funcionalidad

Tabla editable con columnas:

- Categoría.
- Requisito.
- Obligatorio/puntuable.
- Fuente en pliego.
- Respuesta de la empresa.
- Evidencia documental.
- Estado.
- Responsable.
- Observaciones.
- Acción pendiente.

### 12.2. Automatización

- Pre-rellenar requisitos desde el análisis.
- Buscar evidencias en base documental de empresa.
- Sugerir respuestas basadas en productos, servicios, recursos y experiencia.
- Marcar huecos.
- Crear tareas para requisitos pendientes.
- Calcular porcentaje de cumplimiento conocido.
- Exportar a Excel/CSV y PDF.

### 12.3. Estados

- Cumple.
- Cumple parcialmente.
- No cumple.
- No consta.
- Pendiente de revisar.
- No aplica.
- Requiere UTE/subcontratación.
- Requiere aclaración.

---

## 13. Generador de esquema y memoria técnica

Esta es la funcionalidad premium principal.

### 13.1. Objetivo

Generar primero un **esquema estratégico** y después un **borrador editable** de memoria técnica adaptado a:

- Pliego.
- Criterios de puntuación.
- Producto o servicio de la empresa.
- Recursos reales.
- Experiencia acreditada.
- Territorio y contexto local.
- Límites de extensión y formato.

### 13.2. Configuración previa a generar

Formulario con:

- Objetivo de la oferta.
- Producto/servicio principal que se propone.
- Enfoque diferencial.
- Mejoras que la empresa quiere ofrecer.
- Recursos confirmados.
- Personal confirmado.
- Subcontratistas o UTE, si aplica.
- Restricciones internas.
- Tono: técnico, institucional, innovador, operativo.
- Extensión objetivo.
- Plantilla corporativa.
- Documentos de empresa que puede usar la IA.
- Información que no debe utilizar.
- Instrucciones adicionales del técnico.

### 13.3. Esquema generado

Para cada sección:

- Título.
- Criterio de adjudicación asociado.
- Puntuación máxima relacionada.
- Objetivo persuasivo/técnico.
- Contenidos que debe cubrir.
- Evidencias recomendadas.
- Extensión sugerida.
- Riesgos o huecos.
- Prioridad.

El esquema debe poder reordenarse, editarse, aprobarse por secciones y regenerarse parcialmente.

### 13.4. Borrador de memoria

Generar por secciones, no todo de golpe sin control.

Cada sección debe incluir:

- Texto editable.
- Fuentes utilizadas.
- Afirmaciones pendientes de verificar.
- Sugerencias de tablas, gráficos, cronogramas o diagramas.
- Indicador de cobertura del criterio.
- Botones: regenerar, acortar, ampliar, hacer más técnico, hacer más concreto, corregir tono.

### 13.5. Estructura orientativa

Adaptar siempre al pliego, pero una estructura base puede ser:

1. Portada.
2. Índice.
3. Resumen ejecutivo.
4. Comprensión del objeto y contexto local.
5. Metodología de ejecución.
6. Plan de implantación y cronograma.
7. Organización, equipo y responsabilidades.
8. Medios materiales y tecnología.
9. Plan de calidad y control.
10. Gestión de incidencias y tiempos de respuesta.
11. Seguridad y salud.
12. Sostenibilidad y gestión ambiental.
13. Minimización de impacto urbano, comercial y turístico, si aplica.
14. Indicadores de seguimiento y reporting.
15. Mejoras propuestas.
16. Experiencia y referencias.
17. Anexos y evidencias.

### 13.6. Editor

Implementar editor enriquecido o editor por bloques con:

- Guardado automático.
- Versiones.
- Comentarios internos.
- Asignación de secciones.
- Estados: borrador, en revisión, aprobada.
- Contador de palabras/páginas estimadas.
- Control de límite de extensión.
- Búsqueda dentro del documento.
- Exportación a DOCX y PDF.
- Plantilla con logotipo, colores, cabecera, pie y numeración.

Si un editor completo es demasiado para la primera entrega, implementar editor por secciones con Markdown o texto enriquecido básico, pero funcional y exportable.

### 13.7. Verificación de afirmaciones

Antes de exportar, ejecutar revisión:

- Afirmaciones sin fuente.
- Certificaciones no acreditadas.
- Cifras contradictorias.
- Personal o maquinaria no confirmados.
- Compromisos de plazo no validados.
- Requisitos del pliego no cubiertos.
- Criterios puntuables sin sección asociada.
- Repeticiones y texto genérico.
- Posible inclusión accidental de datos de otra empresa o licitación.

Mostrar informe de revisión con semáforos.

### 13.8. Uso para preparar especificaciones de producto/servicio

Incluir un modo separado llamado **“Ficha técnica para administración”** o **“Propuesta de especificaciones”** que genere:

- Descripción funcional del producto/servicio.
- Necesidad que resuelve.
- Requisitos técnicos neutrales.
- Prestaciones mínimas recomendadas.
- Indicadores de calidad.
- Criterios de evaluación sugeridos.
- Riesgos y alternativas.
- Información para consulta preliminar de mercado.

Debe incluir aviso de neutralidad y conflicto de interés: el documento no debe presentarse como pliego redactado por la empresa interesada en adjudicarse el contrato. Su uso legítimo es aportar información técnica transparente a la administración o responder a consultas de mercado.

---

## 14. Pipeline y gestión de oportunidades

### 14.1. Vistas

- Dashboard.
- Lista de guardadas.
- Kanban por estado.
- Calendario de vencimientos.
- Tareas pendientes.

### 14.2. Estados

- Nueva.
- En estudio.
- Pendiente de decisión.
- Preparando documentación.
- Preparando memoria.
- Pendiente de revisión interna.
- Presentada.
- Adjudicada.
- No adjudicada.
- Descartada.
- Desierta/cancelada.

### 14.3. Funciones

- Responsable.
- Prioridad.
- Fecha interna objetivo.
- Notas.
- Checklist.
- Documentos asociados.
- Historial de actividad.
- Recordatorios.
- Resultado final y aprendizaje: precio presentado, posición, adjudicatario, baja y motivos.

---

## 15. Dashboard

Debe mostrar información accionable, no gráficos decorativos.

### 15.1. Bloques

- Oportunidades recomendadas hoy.
- Licitaciones que cierran en 7 días.
- Cambios en licitaciones seguidas.
- Tareas vencidas o próximas.
- Memorias en curso.
- Completitud del perfil de empresa.
- Alertas activas.
- Pipeline por estado.
- Presupuesto total de oportunidades en estudio.
- Próximos vencimientos.

### 15.2. Acciones rápidas

- Buscar licitaciones.
- Crear alerta.
- Subir documento de empresa.
- Analizar pliego.
- Crear memoria.
- Invitar usuario.
- Completar perfil.

---

## 16. Planes y monetización

### 16.1. Plan gratuito

- Búsqueda básica.
- Filtros territoriales.
- 1 empresa.
- 1 usuario.
- 1 alerta.
- Guardar licitaciones limitadas.
- Resumen básico.

### 16.2. Plan Profesional

- Radar adaptativo completo.
- Alertas ilimitadas o amplias.
- Análisis de pliegos.
- Matriz de cumplimiento.
- Pipeline y tareas.
- Varios usuarios.
- Historial y competencia básica.

### 16.3. Plan Premium / Memoria Técnica

- Todo lo anterior.
- Generación de esquemas.
- Borradores de memoria técnica.
- Base documental amplia.
- Revisión de afirmaciones.
- Exportación DOCX/PDF con plantilla.
- Créditos mensuales de generación.
- Soporte prioritario.

### 16.4. Plan Asesoría

- Varias empresas cliente.
- Permisos por cliente.
- Alertas por cartera.
- Informes para clientes.
- Usuarios adicionales.

### 16.5. Implementación de límites

- Definir límites por plan en backend.
- Mostrar consumo y créditos restantes.
- Bloquear funciones premium con mensaje claro y CTA.
- Preparar integración Stripe, aunque el pago real puede quedar simulado en MVP.
- Nunca confiar solo en el frontend para aplicar límites.

---

## 17. API backend

Crear API REST versionada `/api/v1/`.

### 17.1. Autenticación

- `POST /auth/register/`
- `POST /auth/login/`
- `POST /auth/refresh/`
- `POST /auth/logout/`
- `GET /auth/me/`
- `POST /auth/password-reset/`
- `POST /auth/password-reset/confirm/`

### 17.2. Empresas y perfil

- `GET /companies/`
- `POST /companies/`
- `GET /companies/{id}/`
- `PATCH /companies/{id}/`
- `GET /companies/{id}/profile-completeness/`
- `POST /companies/{id}/onboarding/`
- `PATCH /companies/{id}/onboarding/step/{step}/`
- CRUD de sectores, servicios, productos, keywords, CPV, territorios, certificaciones, recursos y experiencia.
- CRUD de documentos de empresa.
- `POST /companies/{id}/documents/{document_id}/reindex/`
- CRUD de miembros e invitaciones.

### 17.3. Territorio y órganos

- `GET /territories/autonomous-communities/`
- `GET /territories/provinces/?community=`
- `GET /territories/islands/?community=`
- `GET /territories/municipalities/?province=&island=`
- `GET /authorities/?community=&province=&island=&municipality=&type=`

### 17.4. Licitaciones

- `GET /tenders/`
  - búsqueda, filtros, ordenación y paginación.
- `GET /tenders/{id}/`
- `GET /tenders/{id}/documents/`
- `GET /tenders/{id}/events/`
- `GET /tenders/{id}/criteria/`
- `GET /tenders/{id}/requirements/`
- `GET /tenders/{id}/similar/`
- `POST /tenders/{id}/save/`
- `DELETE /tenders/{id}/save/`
- `POST /tenders/{id}/feedback/`
- `PATCH /tenders/{id}/pipeline/`

La respuesta de listado debe incluir match de la empresa activa cuando exista.

### 17.5. Recomendaciones y alertas

- `GET /companies/{id}/recommendations/`
- `POST /companies/{id}/recommendations/recalculate/`
- CRUD `/alerts/`
- `POST /alerts/{id}/preview/`
- `POST /alerts/{id}/pause/`
- `POST /alerts/{id}/resume/`
- `GET /notifications/`
- `PATCH /notifications/{id}/read/`

### 17.6. Análisis y matriz

- `POST /tenders/{id}/analysis/`
- `GET /tenders/{id}/analysis/`
- `GET /analyses/{id}/`
- `POST /analyses/{id}/regenerate/`
- `GET /tenders/{id}/compliance-matrix/`
- `PATCH /compliance-items/{id}/`
- `POST /compliance-items/{id}/suggest-evidence/`
- `GET /tenders/{id}/compliance-matrix/export/`

### 17.7. Memoria técnica

- `POST /tenders/{id}/technical-memories/`
- `GET /technical-memories/`
- `GET /technical-memories/{id}/`
- `PATCH /technical-memories/{id}/`
- `POST /technical-memories/{id}/generate-outline/`
- `PATCH /technical-memory-sections/{id}/`
- `POST /technical-memory-sections/{id}/generate/`
- `POST /technical-memory-sections/{id}/regenerate/`
- `POST /technical-memories/{id}/review/`
- `GET /technical-memories/{id}/versions/`
- `POST /technical-memories/{id}/export/`

### 17.8. Administración e ingestión

- `POST /admin/ingestion/run/`
- `GET /admin/ingestion/runs/`
- `POST /admin/tenders/import/`
- Gestión de fuentes y errores.
- Solo superadministradores.

### 17.9. Requisitos API

- Paginación consistente.
- Errores estructurados.
- Validación de entrada.
- Permisos por empresa.
- OpenAPI actualizado.
- Tests de permisos y filtros.
- No exponer documentos privados mediante URLs predecibles sin autorización.


---

## 18. Estructura de frontend

### 18.1. Rutas públicas

- `/`
- `/licitaciones`
- `/licitaciones/:id`
- `/planes`
- `/como-funciona`
- `/login`
- `/registro`
- `/recuperar-contrasena`
- `/licitaciones/comunidad/:slug`
- `/licitaciones/provincia/:slug`
- `/licitaciones/ayuntamiento/:slug`
- `/licitaciones/sector/:slug`

Las páginas SEO pueden ser inicialmente vistas React con metadatos dinámicos básicos. Si se requiere SEO avanzado, documentar una fase posterior de prerenderizado o SSR sin cambiar el stack principal sin aprobación.

### 18.2. Rutas privadas

- `/app/dashboard`
- `/app/onboarding`
- `/app/licitaciones`
- `/app/licitaciones/:id`
- `/app/recomendadas`
- `/app/guardadas`
- `/app/pipeline`
- `/app/calendario`
- `/app/alertas`
- `/app/memorias`
- `/app/memorias/:id`
- `/app/empresa`
- `/app/empresa/documentos`
- `/app/empresa/usuarios`
- `/app/configuracion`
- `/app/suscripcion`
- `/admin` para superadministrador.

### 18.3. Organización de código frontend

```text
frontend/
  src/
    app/
      router.tsx
      providers.tsx
    components/
      ui/
      layout/
      tenders/
      company/
      alerts/
      technical-memory/
    features/
      auth/
      onboarding/
      company-profile/
      tender-search/
      tender-detail/
      recommendations/
      alerts/
      pipeline/
      analysis/
      compliance/
      technical-memory/
      billing/
    hooks/
    lib/
    services/
      api.ts
      auth.ts
      companies.ts
      tenders.ts
      alerts.ts
      analysis.ts
      memories.ts
    stores/
    types/
    utils/
    pages/
```

### 18.4. Organización backend

```text
backend/
  config/
    settings/
      base.py
      development.py
      production.py
    urls.py
    celery.py
  apps/
    accounts/
    companies/
    territories/
    authorities/
    tenders/
    ingestion/
    matching/
    alerts/
    documents/
    analysis/
    compliance/
    technical_memories/
    pipeline/
    billing/
    audit/
  tests/
  manage.py
  requirements.txt o pyproject.toml
```

Cada app debe tener modelos, serializers, vistas, permisos, servicios y tests cuando corresponda. Evitar lógica compleja dentro de vistas: usar servicios de dominio.

---

## 19. Diseño de base de datos e índices

Crear índices para:

- `Tender(status, submission_deadline)`
- `Tender(authority, status)`
- `Tender(autonomous_community, province, municipality)`
- `Tender(contract_type, status)`
- `Tender(budget_without_taxes)`
- `Tender(publication_date)`
- CPV y licitación.
- Empresa y puntuación de match.
- Empresa y estado pipeline.
- Alertas activas y próxima ejecución.
- Documentos por empresa y tipo.
- Búsqueda full-text y trigram.

Usar restricciones únicas para:

- Fuente + identificador externo.
- Empresa + licitación en match/guardada.
- Usuario + empresa en membresía.
- Expediente + órgano cuando sea fiable.

No usar el expediente como único identificador global porque puede repetirse entre administraciones.

---

## 20. Seguridad, privacidad y cumplimiento

### 20.1. Seguridad

- Hash seguro de contraseñas mediante Django.
- JWT con expiración corta y refresh rotativo.
- CORS restringido.
- Rate limiting en login, registro, generación IA y subida de archivos.
- Validación de tipo y tamaño de archivos.
- Escaneo antivirus como extensión recomendada.
- URLs firmadas o descarga autorizada para documentos privados.
- Protección CSRF si se usan cookies.
- Cabeceras de seguridad.
- Secretos solo por variables de entorno.
- Logs sin contraseñas, tokens ni contenido sensible innecesario.
- Backups y restauración documentados para producción.

### 20.2. Privacidad

- Consentimiento y política de privacidad.
- Derecho de acceso, exportación y borrado.
- Retención configurable de documentos.
- No entrenar modelos externos con documentos de clientes sin consentimiento explícito.
- Informar qué proveedor IA procesa documentos.
- Permitir desactivar uso IA de documentos concretos.
- Aislamiento multiempresa probado con tests.

### 20.3. Exactitud administrativa

- Mostrar enlace a fuente oficial.
- Advertir que la información debe verificarse en la plataforma oficial antes de presentar oferta.
- Registrar fecha de sincronización.
- No presentar resúmenes IA como texto oficial.
- Diferenciar datos oficiales, datos extraídos y recomendaciones.

---

## 21. Notificaciones

### 21.1. Internas

- Nueva oportunidad recomendada.
- Licitación seguida modificada.
- Fecha límite próxima.
- Análisis completado.
- Memoria generada.
- Documento indexado o con error.
- Invitación a empresa.
- Límite de plan alcanzado.

### 21.2. Email

Plantillas responsive para:

- Bienvenida.
- Verificación.
- Invitación.
- Alerta diaria/semanal.
- Cambio en licitación seguida.
- Vencimiento próximo.
- Análisis o memoria lista.
- Recuperación de contraseña.

En desarrollo, usar consola o Mailpit. Documentar configuración SMTP.

---

## 22. Analítica de producto

Registrar eventos sin datos sensibles:

- Registro completado.
- Onboarding iniciado/completado.
- Perfil completado por porcentaje.
- Búsqueda realizada.
- Filtros usados.
- Licitación vista/guardada/descartada.
- Alerta creada.
- Análisis solicitado/completado.
- Matriz editada.
- Memoria creada/exportada.
- Upgrade de plan.
- Feedback de recomendación.

Preparar integración con PostHog, Plausible o similar mediante variables de entorno, sin obligar a usarla en local.

---

## 23. SEO y captación

### 23.1. Páginas indexables

Generar páginas públicas útiles, no contenido vacío:

- Licitaciones por comunidad autónoma.
- Licitaciones por provincia e isla.
- Licitaciones por ayuntamiento y cabildo.
- Licitaciones por sector.
- Combinaciones territorio + sector cuando haya suficientes resultados.
- Fichas públicas básicas de licitaciones en plazo.

Cada página debe incluir:

- Título y descripción únicos.
- Número de oportunidades activas.
- Listado real.
- Fecha de actualización.
- Enlaces internos.
- CTA para crear alerta gratuita.

### 23.2. Herramienta gratuita de captación

Implementar o dejar preparada:

**“Analiza un pliego gratis”**

- El visitante sube un PDF o pega una URL oficial.
- Recibe resumen limitado, fecha límite, presupuesto, requisitos principales y riesgos.
- Para matriz completa y memoria, debe registrarse.

Aplicar límites antiabuso y borrado temporal de archivos de invitados.

---

## 24. Fases de implementación

### Fase 0: Base técnica

- Crear monorepo o carpetas `frontend` y `backend`.
- Docker Compose con PostgreSQL y Redis.
- Django + DRF + JWT.
- React + Vite + TypeScript + Tailwind.
- Linting, formato y estructura.
- README inicial.

### Fase 1: Autenticación y empresa

- Registro/login.
- Empresa y membresías.
- Onboarding completo.
- Perfil editable.
- Documentos de empresa.
- Completitud del perfil.

### Fase 2: Datos territoriales y licitaciones

- Modelos territoriales y órganos.
- Modelos de licitación.
- Datos semilla.
- Buscador público y privado.
- Filtros dependientes.
- Detalle de licitación.
- Guardar/descartar.

### Fase 3: Radar adaptativo

- Motor de matching explicable.
- Recomendaciones.
- Feedback.
- Alertas.
- Notificaciones internas y email en desarrollo.
- Dashboard.

### Fase 4: Ingestión

- Adaptador de datos abiertos PLACSP o importador equivalente.
- Importación CSV/JSON.
- Deduplicación.
- Detección de cambios.
- Tareas Celery.
- Panel básico de ingestión para administrador.

Si el acceso real a la fuente requiere investigación adicional, dejar adaptador funcional con fixtures y documentar exactamente qué falta para producción. No inventar endpoints oficiales.

### Fase 5: Análisis y matriz

- Extracción PDF/DOCX.
- Indexación de documentos de empresa.
- Análisis estructurado con proveedor IA o modo demo.
- Requisitos y criterios.
- Matriz editable.
- Checklist y tareas.

### Fase 6: Memoria técnica premium

- Configuración de generación.
- Esquema por criterios.
- Generación por secciones.
- Editor.
- Verificación de afirmaciones.
- Versiones.
- Exportación DOCX/PDF.

### Fase 7: Pipeline, planes y pulido

- Kanban y calendario.
- Límites por plan.
- Página de precios.
- Stripe simulado o integración preparada.
- SEO básico.
- Tests E2E de flujos críticos.
- Revisión responsive y accesibilidad.
- Documentación final.

---

## 25. Criterios de aceptación del MVP

La entrega se considera válida solo si se cumplen estos puntos:

### 25.1. Arranque

- Frontend y backend arrancan con comandos documentados.
- Migraciones funcionan desde base vacía.
- Semillas cargan sin errores.
- Usuario demo puede iniciar sesión.

### 25.2. Onboarding

- Un usuario nuevo puede crear empresa.
- Puede completar actividad, territorio, capacidad, preferencias y documentos.
- El progreso se guarda.
- Al terminar ve recomendaciones adaptadas.
- Puede editar el perfil y recalcular recomendaciones.

### 25.3. Búsqueda

- Puede filtrar por comunidad autónoma, provincia, isla y ayuntamiento.
- Los filtros dependientes funcionan.
- Puede buscar por texto y CPV.
- Puede ordenar por encaje y fecha límite.
- Los filtros se reflejan en URL.
- Hay estados de carga, vacío y error.

### 25.4. Detalle y seguimiento

- El detalle muestra datos económicos, plazos, órgano, documentos y criterios.
- Puede guardar, descartar y cambiar estado pipeline.
- Puede crear tareas y notas.
- Puede ver motivos y riesgos del encaje.

### 25.5. Alertas

- Puede crear alerta desde perfil o búsqueda.
- Puede previsualizar resultados.
- Puede pausar, editar y eliminar.
- Se generan notificaciones internas para coincidencias demo.
- El email se envía o queda registrado en backend de desarrollo.

### 25.6. Análisis

- Puede analizar una licitación demo con documentos.
- Obtiene resumen, requisitos, criterios, riesgos y checklist.
- Cada requisito muestra fuente o indica que no consta.
- Puede corregir datos extraídos.

### 25.7. Matriz

- Se genera matriz inicial.
- Puede editar respuesta, evidencia y estado.
- Se calcula cumplimiento conocido.
- Puede exportar.

### 25.8. Memoria técnica

- Puede configurar enfoque y documentos permitidos.
- Genera esquema relacionado con criterios puntuables.
- Genera borrador por secciones.
- Puede editar y guardar versiones.
- La revisión marca afirmaciones sin verificar.
- Puede exportar DOCX o PDF.
- En modo sin IA, usa plantilla/demo sin romperse.

### 25.9. Seguridad multiempresa

- Un usuario no puede acceder a documentos, análisis ni memorias de otra empresa.
- Los límites de plan se aplican en backend.
- Las rutas privadas redirigen a login si no hay sesión.

### 25.10. Calidad

- No hay errores evidentes en consola.
- No hay botones principales sin acción.
- La interfaz es responsive.
- Tests críticos pasan.
- README permite a otro desarrollador arrancar el proyecto.

---

## 26. Tests mínimos

### Backend

- Registro y login.
- Permisos multiempresa.
- Onboarding y completitud.
- Filtros territoriales.
- Búsqueda por texto/CPV.
- Cálculo de match y explicación.
- Alertas y preview.
- Deduplicación de ingestión.
- Detección de cambios.
- Análisis en modo demo.
- Matriz de cumplimiento.
- Generación de esquema/memoria en modo demo.
- Límites por plan.
- Descarga autorizada de documentos.

### Frontend

- Render de landing.
- Login.
- Onboarding por pasos.
- Filtros dependientes.
- Lista y detalle de licitaciones.
- Guardar/descartar.
- Crear alerta.
- Editor de memoria básico.
- Estados vacío/error.

### E2E recomendado

1. Registro.
2. Crear empresa de jardinería y riego en Canarias.
3. Completar onboarding.
4. Ver recomendación de zonas verdes.
5. Abrir detalle.
6. Analizar pliego.
7. Revisar matriz.
8. Generar esquema.
9. Generar y editar una sección.
10. Exportar memoria.

---

## 27. Variables de entorno

### Backend

```env
DJANGO_SECRET_KEY=
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=postgres://...
REDIS_URL=redis://localhost:6379/0
CORS_ALLOWED_ORIGINS=http://localhost:5173
FRONTEND_URL=http://localhost:5173
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=
AI_PROVIDER=mock
AI_API_KEY=
AI_MODEL=
EMBEDDING_MODEL=
STORAGE_BACKEND=local
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_STORAGE_BUCKET_NAME=
AWS_S3_ENDPOINT_URL=
STRIPE_SECRET_KEY=
STRIPE_WEBHOOK_SECRET=
```

### Frontend

```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_APP_NAME=LicitaRadar
```

Nunca incluir secretos reales en el repositorio.

---

## 28. Datos demo recomendados

### Empresa demo

**VerdeTech Canarias S.L.** — empresa ficticia.

- Sector: jardinería, zonas verdes, riego y telegestión.
- Territorio: Canarias, especialmente Lanzarote, Fuerteventura y Gran Canaria.
- Servicios: mantenimiento de parques, regeneración de zonas verdes, automatización de riego, sensores, caudalímetros, electroválvulas y mantenimiento preventivo.
- Presupuesto objetivo: 30.000 € a 1.500.000 €.
- Certificaciones demo: ISO 9001 e ISO 14001.
- Recursos: ingenieros, jardineros, vehículos, plataforma de telegestión.
- Palabras negativas: catering, limpieza de interiores, servicios funerarios.

### Licitaciones demo

Incluir ejemplos como:

1. Regeneración de zonas verdes urbanas en un ayuntamiento canario.
2. Mantenimiento de parques y jardines de un cabildo.
3. Telegestión de riego municipal.
4. Limpieza viaria.
5. Alumbrado público eficiente.
6. Mantenimiento de edificios municipales.
7. Plataforma software para gestión de incidencias.
8. Suministro de mobiliario urbano.
9. Servicio de ayuda a domicilio.
10. Mantenimiento de instalaciones deportivas.

Cada licitación demo importante debe tener criterios, requisitos y al menos un documento de texto/PDF generado para probar análisis y memoria.

### Usuarios demo

Documentar en README, solo para desarrollo:

- Administrador de empresa.
- Técnico.
- Comercial.
- Superadministrador.

No usar contraseñas débiles en producción ni activar semillas demo automáticamente fuera de desarrollo.

---

## 29. Decisiones que el agente debe tomar sin bloquearse

Si falta información, aplicar estas decisiones por defecto:

- Nombre provisional: LicitaRadar.
- Idioma de interfaz: español de España.
- Moneda: euro.
- Zona horaria base: Europe/Madrid, mostrando Canarias correctamente.
- Mercado inicial: España, con especial atención a Canarias.
- Autenticación: JWT.
- Base de datos: PostgreSQL.
- Cola: Celery + Redis.
- IA: proveedor intercambiable con modo mock.
- Pagos: estructura de planes y límites; Stripe preparado o simulado.
- SEO: páginas públicas React con metadatos básicos; SSR/prerender como mejora posterior.
- Documentos: almacenamiento local en desarrollo, S3 compatible en producción.

No detener el desarrollo por decisiones menores. Documentar supuestos en README.

---

## 30. Qué no debe hacer el agente

- No crear solo una landing.
- No usar datos hardcodeados en componentes como sustituto de API y base de datos.
- No dejar el onboarding como formulario decorativo.
- No hacer recomendaciones sin explicación.
- No inventar datos oficiales.
- No mezclar documentos entre empresas.
- No generar memorias con afirmaciones no verificadas sin marcarlas.
- No prometer adjudicación ni resultados.
- No diseñar el producto para redactar pliegos a medida de una empresa interesada y presentarlo como ventaja oculta.
- No introducir microservicios innecesarios.
- No cambiar React+Vite+Django por otro stack sin justificarlo.
- No entregar sin probar arranque y flujos principales.

---

## 31. Entrega esperada

El agente debe entregar:

1. Código frontend completo.
2. Código backend completo.
3. Migraciones.
4. Datos semilla.
5. Docker Compose para servicios auxiliares.
6. `.env.example`.
7. README con instalación y arranque.
8. Credenciales demo de desarrollo.
9. Descripción de arquitectura.
10. Lista de funcionalidades implementadas.
11. Limitaciones reales y próximos pasos.
12. Resultado de tests ejecutados.
13. Instrucciones para conectar fuentes oficiales e IA real.
14. Instrucciones básicas de despliegue.

---

## 32. Prompt operativo final para el agente

> Implementa la aplicación descrita en este documento usando React + Vite + TypeScript en frontend y Django + Django REST Framework + PostgreSQL en backend. Prioriza un MVP funcional de extremo a extremo: registro, onboarding adaptativo de empresa, búsqueda territorial de licitaciones, recomendaciones explicables, alertas, detalle, análisis de pliego, matriz de cumplimiento, generación de esquema y borrador de memoria técnica, pipeline y planes.
>
> Construye primero la base y los modelos, después la API, después la interfaz y finalmente las integraciones. Usa datos semilla realistas y modo IA mock para que todo funcione sin claves externas. Deja adaptadores preparados para fuentes oficiales de contratación y proveedores IA reales.
>
> No entregues maquetas sin lógica. Verifica manualmente y con tests el flujo completo de una empresa de jardinería, riego y telegestión en Canarias que se registra, configura su perfil, recibe una licitación recomendada de zonas verdes, analiza el pliego, revisa la matriz, genera el esquema y exporta un borrador de memoria técnica.
