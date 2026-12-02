# The Anarchist Database — Versión Estable v1.0 (CC0 / Dominio Público)

Aplicación *Local-First* de biblioteca filosófica verificada, buscador booleano FTS5 sin sesgos algorítmicos, imprenta *offline*, agregador RSS limpio y motor de cálculo entero (`TOKEN_ECONOMY = 0`) con verificación criptográfica **SHA-256** fragmento a fragmento.

Disponible tanto como **aplicación nativa para Android (`.apk`)** como en **paquete ejecutable para Windows, Apple (macOS), Linux y Termux**.

---

## 1. Requisitos por plataforma

| Plataforma | Requisitos mínimos | Espacio libre necesario |
| :--- | :--- | :--- |
| **Android (App Nativa `.apk`)** | Android 8.0 o superior. No requiere Termux ni internet. | ~250 MB |
| **Windows (10 / 11)** | Python 3.9+ instalado (*"Add Python to PATH"*). | ~220 MB |
| **Apple / macOS (11+)** | Python 3.9+ (`python3` con soporte SQLite FTS5). | ~220 MB |
| **Linux / Android Termux** | Python 3.9+ (`python3` con soporte SQLite FTS5). | ~220 MB |

---

## 2. Instalación y uso en Android (App Nativa `.apk`)

1. Descarga **`app-debug.apk`** y el cartucho **`cerebro_filosofico_limpio.sqlite.gz`** (50,5 MB) desde [GitHub Releases `v1.0`](https://github.com).
2. Instala **`app-debug.apk`** desde el gestor de archivos de Android.
3. Abre **The Anarchist Database**, entra en **VI. Ajustes**, pulsa **`Importar cartucho (.sqlite / .sqlite.gz)`** y selecciona **`cerebro_filosofico_limpio.sqlite.gz`**.
4. La aplicación descomprime el cartucho en su almacenamiento interno privado, lo activa automáticamente y queda lista para usar sin conexión.

---

## 3. Instalación y uso en Windows, Apple (macOS) y Linux

1. Descarga y descomprime **`the-anarchist-database-v1.0.zip`**.
2. Coloca el archivo **`cerebro_filosofico_limpio.sqlite.gz`** dentro de la subcarpeta **`cartuchos/`**.
3. Inicia la aplicación según tu sistema operativo:
   - **Windows:** haz doble clic sobre **`Arrancar_Windows.bat`**.
   - **Apple / macOS:** haz doble clic sobre **`Arrancar_macOS.command`** *(la primera vez: clic derecho > Abrir)*.
   - **Linux / Termux:** ejecuta **`bash arrancar_linux_termux.sh`**.
4. El lanzador descomprime automáticamente el cartucho `.sqlite.gz`, inicia el servidor local en `http://127.0.0.1:8080` y abre la interfaz en tu navegador.

---

## 4. Cartucho Filosófico Limpio v1.0 y verificación SHA-256

* **Contenido verificado:** 740 obras auditadas en Dominio Público o licencias Creative Commons, organizadas en **5.022 capítulos reales** y **54.112 párrafos íntegros** con metadatos completos (`autor`, `titulo`, `capitulo`, `idioma`, `anno`, `licencia`, `uso_permitido`, `cita` y `sha256_fragmento`).
* **Integridad:** Comprueba las huellas criptográficas antes de importar mediante **`SHA256SUMS.txt`** en [Releases `v1.0`](https://github.com).

## 5. Arquitectura de Cerebros Compartidos (Capa de Datos Transversal)

Los **cerebros** (cartuchos `.sqlite` / `.sqlite.gz` y sus particiones) no pertenecen a una única aplicación ni a una sola vista de la web: constituyen la **capa de datos común y desacoplada** de todo el ecosistema. Cualquier herramienta presente o futura —la app nativa Android (`.apk`), el cliente de escritorio, los módulos web en navegador (`sql.js` en `nosaverguenzan.org`), verificadores criptográficos o agentes autónomos— consume los mismos cerebros bajo un **contrato de esquema único**:

* **`tomos_maestros`:** registro de particiones (`archivo`, `caracteres`, `sha256_tomo`, `estado`).
* **`obras` (27 columnas de metadatos enriquecidos):** `id`, `archivo`, `letra`, `autor`, `titulo`, `tomo`, `tomo_num`, `total_capitulos`, `frag_inicio`, `frag_fin`, `idioma`, `anno`, `anno_texto`, `traductor`, `editorial`, `fuente_obra`, `temas`, `notas`, `estado_legal`, `uso_permitido`, `licencia`, `condiciones`, `autor_fecha_muerte`, `via_de_libertad`, `motivo`, `cita`, `sha256_original`.
* **`capitulos`:** mapa estructural real por obra (`obra_id`, `num_capitulo`, `capitulo`, `titulo_cap`, `frag_inicio`, `frag_fin`).
* **`corpus_doctrinal`:** párrafos íntegros indexados por **folios absolutos** (`0..N`) con sello `sha256_fragmento = sha256(contenido)` y metadatos desnormalizados para consultas directas sin `JOIN`.
* **`corpus_fts`:** índice booleano FTS5 (`unicode61 remove_diacritics 2`) sincronizado con `corpus_doctrinal`.

Gracias a este estándar único, un mismo cerebro (`cerebro_filosofico_limpio.sqlite.gz`, `cerebro_legal.sqlite.gz` u otros futuros) puede montarse indistintamente en móvil, escritorio, navegador o pipelines de cotejo cruzado sin adaptadores específicos.

## Licencia
Código fuente, manifiestos (`llms.txt`) y lanzadores entregados al **Dominio Público (CC0 1.0)** sin reserva de derechos.

## Organización del repositorio

- `app/`: aplicación Android (Java) con el motor Python embebido en `app/src/main/python/` (`src/app_offline.py` y módulos, `feeds_rss.json`, `config_nodo.json`, `llms.txt`).
- `escritorio/`: lanzadores para Windows, macOS, Linux y Termux, y su README. El flujo `build_apk.yml` empaqueta el motor y los lanzadores en `the-anarchist-database-escritorio.zip` y lo publica en Releases junto a la APK y `SHA256SUMS.txt`.
- La lista de fuentes RSS es la misma que usa la web (`nosaverguenzan.github.io/assets/rss/fuentes.json`).
