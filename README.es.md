# 🎮 PS4 PKG Streamer

🌐 **Idioma:** [English](README.md) | [Português (BR)](README.pt-BR.md) | **Español**

> Envía archivos `.pkg` desde tu PC directamente a tu **PlayStation 4** por red local (HTTP Range Streaming) — **sin USB, sin disco externo y sin copiar archivos dos veces.**

---

## 📸 Vista de la Interfaz

![PS4 PKG Streamer - Interface](Foto%20Demo.png)

---

## 🎬 Demostración en Video

> ▶ **[Haz clic aquí para ver el Video de Demostración (`Video Demo.mp4`)](Video%20Demo.mp4)**

*(Consejo: en GitHub, también puedes descargarlo o reproducirlo directamente haciendo clic en el enlace de arriba.)*

---

## ✨ Qué hace la herramienta

* **Streaming HTTP Range Optimizado:** Servidor HTTP local multihilo en Python con buffer de `4 MB` zero-copy, `TCP_NODELAY` y soporte completo de `Range` (`206 Partial Content`).
* **Autodescubrimiento en la Red:** Escanea tu red local automáticamente en los puertos `12801` y `12800` para encontrar tu PS4 con *Remote Package Installer* abierto (soporte para múltiples consolas o IP manual).
* **Lectura Automática de `param.sfo`:** Extrae el nombre real del juego, `Title ID` (`CUSAxxxxx`), versión y tipo (**Juego**, **Update** o **DLC**) directamente del `.pkg`.
* **Cola Automática y Reordenamiento:** Haz doble clic para añadir juegos a la cola, reordena con botones (`⏫`, `↑`, `↓`), arrastra filas con el mouse u ordena haciendo clic en los encabezados.
* **Sistema Anti-Reposo:** Envía pulsos cada `10s` durante transferencias activas para evitar que tu PS4 entre en modo de reposo.
* **Interfaz Moderna y Multilingüe:** Construida con `CustomTkinter` (tema oscuro con colores estratégicos), **12 idiomas** disponibles y efectos de sonido nativos suaves (desactivables en `⚙ Ajustes`).
* **Datos Limpios en Windows:** Guarda preferencias y biblioteca en `%APPDATA%\PS4PKGStreamer`, manteniendo limpia tu carpeta de juegos.

---

## 🚀 Cómo usar

### Opción 1: Ejecutable Independiente (`.exe`)
1. Descarga la última versión en la pestaña **[Releases](https://github.com/kalilmacedodev/ps4-pkg-streamer/releases)**.
2. En tu PS4, abre la aplicación **Remote Package Installer**.
3. Abre **PS4 PKG Streamer** en tu PC, elige tu idioma en la primera ejecución y haz clic en continuar.
4. El programa detectará tu PS4 automáticamente en la red.
5. Añade tus `.pkg` (o coloca el `.exe` en tu carpeta de juegos), haz **doble clic** para enviarlos a la cola y pulsa **`▶ Enviar Juegos (F9)`**.

### Opción 2: Ejecutar desde el código fuente (Python)
```powershell
git clone https://github.com/kalilmacedodev/ps4-pkg-streamer.git
cd ps4-pkg-streamer
pip install -r requirements.txt
python enviar_pkgs_ps4.py
```

---

## 📋 Requisitos

* **Consola:** PlayStation 4 liberada (GoldHEN / HEN) con **Remote Package Installer** instalado y abierto en pantalla.
* **Red:** PC y PS4 en la misma red local (cable Ethernet Gigabit recomendado para máxima velocidad).
* **PC:** Windows 10/11 (Python 3.10+ y `customtkinter>=5.2.0` si ejecutas desde el código fuente).

---

### ⌨️ Atajos Rápidos
| Atajo | Acción |
| :--- | :--- |
| `Doble clic` | Añadir juego a la Cola / Quitar pendiente |
| `F9` o `Ctrl + Enter` | Iniciar o detener el envío de la Cola |
| `Ctrl + Shift + Enter` | Encolar todos los juegos válidos |
| `Ctrl + F` | Enfocar barra de búsqueda |
| `F2` | Renombrar juego seleccionado |
| `F5` / `Ctrl + R` | Actualizar PKGs en la carpeta |
| `Ctrl + O` / `Ctrl + D` | Añadir archivo PKG / carpeta de juegos |
| `Alt + ↑ / ↓` | Mover elemento en la cola |
| `Del` | Quitar elemento seleccionado |
| `F1` | Abrir ayuda de atajos |

---

## 🛠️ Cómo fue creada

**PS4 PKG Streamer** fue desarrollada en **Python** enfocada en rendimiento, cero fricción y experiencia de usuario:
* **Motor de Streaming Propio:** Servidor `ThreadingTCPServer` + `BaseHTTPRequestHandler` escrito solo con la biblioteca estándar, mapeando URLs cortas (`/pkg_0.pkg`) para evitar errores con espacios o acentos en *Remote Package Installer*.
* **Parser Binario de PKG:** Lectura directa de la cabecera `\x7fCNT` y del `param.sfo` (`\x00PSF`) incrustado en los primeros 2 MB de cada archivo.
* **Interfaz y Audio:** Interfaz construida con [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) y efectos de sonido WAV sintetizados en memoria vía `winsound` + `wave` (sin archivos `.wav` externos).

---

## 👨‍💻 Sobre el Creador

Desarrollado por **Kalil Macedo** ([@kalilmacedodev](https://github.com/kalilmacedodev)).

¡Si este proyecto te ayudó, deja una ⭐ en el repositorio!

---

## 📄 Licencia

Distribuido bajo la licencia **MIT**. Consulta el archivo [LICENSE](LICENSE) para más detalles.
