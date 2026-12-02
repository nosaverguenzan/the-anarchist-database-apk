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

## Licencia
Código fuente, manifiestos (`llms.txt`) y lanzadores entregados al **Dominio Público (CC0 1.0)** sin reserva de derechos.
