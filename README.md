# android-clean

**[Español](#español) · [English](#english)**

---

## Español

Guía para limpiar un teléfono Android (sacar apps preinstaladas que no usás) con **ADB**, desde una computadora. **No necesita root** y se puede revertir.

Las listas de abajo se aplicaron en un Samsung Galaxy S21 FE y en un moto g 2025 (Android 16). En otros modelos los nombres cambian: revisá qué tenés instalado antes de sacar nada.

### Opción automática: el programa

Hace lo mismo que la guía manual, pero eligiendo en una página. Lee qué apps hay, cuánto se usan, cuánto pesan y cuánta RAM ocupan.

Necesitás Python 3.8 o posterior (sin paquetes extra) y `adb`:

- Windows: `winget install Google.PlatformTools`
- macOS: `brew install --cask android-platform-tools`
- Debian y Ubuntu: `sudo apt install adb`

**1. Conectá y leé** (con la depuración activada, paso 1 de la guía). No cambia nada en el teléfono. En Windows usá `python` en lugar de `python3`.

```bash
git clone https://github.com/jpbxpertis/android-clean.git
cd android-clean
python3 android-clean/scripts/limpiar.py conectar
python3 android-clean/scripts/limpiar.py leer
```

**2. Elegí.** Abrí `limpieza/elegir.html`, tocá **Queda** o **Borrar** en cada app y descargá `seleccion.txt`. Lo que no elijas no se borra.

**3. Borrá.** Muestra la lista final y no hace nada hasta que escribas `BORRAR`.

```bash
python3 android-clean/scripts/limpiar.py borrar ~/Downloads/seleccion.txt
```

**4. Deshacer** las apps de fábrica y las animaciones:

```bash
python3 android-clean/scripts/limpiar.py restaurar
```

- Borrar una app de Play Store **borra sus datos y no se deshace**. Hacé antes un backup.
- De fábrica solo ofrece lo que está en [el catálogo](android-clean/references/catalogo.json): Motorola, Facebook y Google. Las de Samsung todavía no; para esas usá la guía manual.
- La carpeta `limpieza/` muestra qué apps usa una persona: no la publiques.
- Probado con un `adb` simulado (`python3 -m unittest discover tests`, en Linux o macOS). El método se usó en un moto g 2025 con una versión anterior; esta versión no se probó en un teléfono real ni en Windows.

**Como skill de Claude:** `cp -r android-clean ~/.claude/skills/` y pedile, por ejemplo, "este teléfono anda lento, ayudame a limpiarlo".

### 1. Preparar el teléfono

1. *Ajustes → Acerca del teléfono → Información de software*: tocar 7 veces **Número de compilación**.
2. *Ajustes → Opciones de desarrollador*: activar **Depuración por USB**.

(Los nombres de los menús son los de Samsung; en otras marcas varían un poco.)

### 2. Preparar la computadora

Bajá [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) (trae `adb`), descomprimilo y abrí una terminal en esa carpeta. En Linux y macOS escribí `./adb` en lugar de `adb`.

Conectá el teléfono por USB, aceptá el aviso que aparece en la pantalla y verificá:

```bash
adb devices
```

Tiene que figurar como `device`. Si dice `unauthorized`, falta aceptar el aviso.

### 3. Hacer un respaldo de la lista (no saltear)

```bash
adb shell pm list packages > paquetes_antes.txt
```

Esto guarda **qué apps había**, no sus datos. Las fotos, chats y archivos respaldalos aparte.

### 4. Sacar un paquete

```bash
adb shell pm uninstall -k --user 0 com.facebook.services
```

- `--user 0`: lo quita solo para el usuario principal. La app sigue en la memoria del sistema, por eso se puede recuperar. No libera el espacio que ocupa esa copia.
- `-k`: conserva los datos de la app.
- `Success`: listo. `Failure [not installed for 0]`: ya no estaba instalada.

Si preferís algo más suave, **deshabilitar** en vez de desinstalar:

```bash
adb shell pm disable-user --user 0 com.facebook.services
```

### 5. Deshacer

Si se desinstaló:

```bash
adb shell cmd package install-existing com.facebook.services
```

Si se deshabilitó:

```bash
adb shell pm enable com.facebook.services
```

Un restablecimiento de fábrica también devuelve todo (pero borra tus datos).

### Qué se puede sacar (Samsung)

| Grupo | Paquetes | Qué perdés |
|---|---|---|
| Facebook preinstalado | `com.facebook.appmanager` `com.facebook.services` `com.facebook.system` | Actualizaciones automáticas de Facebook por fuera de Play Store |
| Bixby | `com.samsung.android.bixby.service` `com.samsung.android.bixby.wakeup` `com.samsung.android.bixby.agent` `com.samsung.android.bixbyvision.framework` `com.samsung.android.visionintelligence` `com.samsung.android.intellivoiceservice` `com.samsung.android.svoiceime` | El asistente Bixby y el dictado de Samsung |
| AR Emoji y stickers | `com.samsung.android.aremoji` `com.samsung.android.aremojieditor` `com.samsung.android.app.camera.sticker.facearavatar.preload` `com.samsung.android.stickercenter` `com.samsung.android.app.dressroom` | Avatares y stickers de la cámara |
| Modo niños y control parental | `com.samsung.android.kidsinstaller` `com.sec.android.app.kidshome` `com.samsung.android.app.parentalcare` | El modo niños. No lo saques si lo usás |
| Telemetría y sugerencias | `com.samsung.android.da.daagent` `com.samsung.android.dqagent` `com.samsung.android.rubin.app` `com.samsung.android.smartsuggestions` `com.samsung.android.knox.analytics.uploader` `com.samsung.android.app.tips` | Sugerencias y consejos de Samsung |
| Enlace a Windows | `com.microsoft.appmanager` `com.samsung.android.mdx` `com.samsung.android.mdx.kit` | Conectar el teléfono con una PC Windows |
| Varios | `com.samsung.android.wallpaper.live` `com.samsung.android.dynamiclock` `com.samsung.android.app.watchmanagerstub` `com.google.android.feedback` | Fondos animados, fondo de bloqueo rotativo, instalador de la app para relojes Galaxy, envío de comentarios a Google |

### Qué se puede sacar (Motorola, moto g 2025)

| App | Paquete | Qué perdés |
|---|---|---|
| Glance | `com.glance.lockscreenM` | Contenido y publicidad en la pantalla de bloqueo |
| Digital Turbine | `com.dti.motorola` | Instalación de apps promocionadas |
| Facebook preinstalado | `com.facebook.appmanager` `com.facebook.services` `com.facebook.system` | Actualizaciones de Facebook por fuera de Play Store |
| Servicios de Verizon | `com.verizon.mips.services` | Funciones de la operadora Verizon (no lo saques si la usás) |
| Avisos de Motorola | `com.motorola.ccc.notification` | Notificaciones de Motorola |
| Google TV | `com.google.android.videos` | La app para ver y alquilar películas |
| Ayuda de Motorola | `com.motorola.genie` | La app de ayuda y soporte |
| Moto Gametime | `com.motorola.gamemode` | El modo juego |
| Espacios | `com.motorola.spaces` | La función Espacios de Motorola |

### Ajustes que también ayudan (sin desinstalar nada)

- Desactivar **RAM Plus**.
- Desactivar los **paneles Edge**.
- Restringir el uso en segundo plano de las apps pesadas (redes sociales, streaming). Ojo: pueden demorar las notificaciones.

### Animaciones, caché y optimización

Animaciones al doble de velocidad, caché limpia, apps optimizadas y reinicio. La optimización puede tardar unos 20 minutos: no está colgado.

```bash
adb shell settings put global window_animation_scale 0.5
adb shell settings put global transition_animation_scale 0.5
adb shell settings put global animator_duration_scale 0.5
adb shell pm trim-caches 999G
adb shell pm bg-dexopt-job
adb reboot
```

Para volver las animaciones a lo normal, repetí los dos primeros comandos con `1.0` y para el tercero usá `adb shell settings delete global animator_duration_scale`.

### Cuidado

- No saques paquetes que no sabés qué hacen. Sacar componentes del sistema (teléfono, SystemUI, teclado, launcher, Google Play Services) puede dejar el equipo inusable.
- Sacá de a un grupo, reiniciá y probá antes de seguir.
- Al terminar, **desactivá la Depuración por USB**.
- Es bajo tu responsabilidad.

---

## English

A guide to cleaning up an Android phone (removing preinstalled apps you don't use) with **ADB**, from a computer. **No root needed**, and it can be undone.

The lists below were applied to a Samsung Galaxy S21 FE and a moto g 2025 (Android 16). Names differ on other models: check what you have installed before removing anything.

### Automatic option: the program

Does the same as the manual guide, but you choose on a web page. It reads which apps are installed, how much they're used, their size and their RAM use. **The program's interface is in Spanish** (*Queda* = keep, *Borrar* = remove).

You need Python 3.8 or later (no extra packages) and `adb`:

- Windows: `winget install Google.PlatformTools`
- macOS: `brew install --cask android-platform-tools`
- Debian and Ubuntu: `sudo apt install adb`

**1. Connect and read** (with debugging on, step 1 of the guide). Nothing changes on the phone. On Windows use `python` instead of `python3`.

```bash
git clone https://github.com/jpbxpertis/android-clean.git
cd android-clean
python3 android-clean/scripts/limpiar.py conectar
python3 android-clean/scripts/limpiar.py leer
```

**2. Choose.** Open `limpieza/elegir.html`, tap **Queda** or **Borrar** on each app and download `seleccion.txt`. Anything you don't choose stays.

**3. Remove.** It shows the final list and does nothing until you type `BORRAR`.

```bash
python3 android-clean/scripts/limpiar.py borrar ~/Downloads/seleccion.txt
```

**4. Undo** preinstalled apps and animations:

```bash
python3 android-clean/scripts/limpiar.py restaurar
```

- Removing a Play Store app **erases its data and can't be undone**. Back up first.
- For preinstalled apps it only offers what's in [the catalog](android-clean/references/catalogo.json): Motorola, Facebook and Google. Not Samsung's yet; use the manual guide for those.
- The `limpieza/` folder shows which apps a person uses: don't publish it.
- Tested with a fake `adb` (`python3 -m unittest discover tests`, on Linux or macOS). The method was used on a moto g 2025 with an earlier version; this version hasn't been tried on a real phone or on Windows.

**As a Claude skill:** `cp -r android-clean ~/.claude/skills/` and ask, for example, "this phone is slow, help me clean it up".

### 1. Set up the phone

1. *Settings → About phone → Software information*: tap **Build number** 7 times.
2. *Settings → Developer options*: turn on **USB debugging**.

(Menu names are Samsung's; other brands differ slightly.)

### 2. Set up the computer

Download [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) (includes `adb`), unzip it and open a terminal in that folder. On Linux and macOS type `./adb` instead of `adb`.

Plug the phone in over USB, accept the prompt on its screen and check:

```bash
adb devices
```

It should be listed as `device`. If it says `unauthorized`, you haven't accepted the prompt.

### 3. Back up the list (don't skip)

```bash
adb shell pm list packages > packages_before.txt
```

This saves **which apps were there**, not their data. Back up photos, chats and files separately.

### 4. Remove a package

```bash
adb shell pm uninstall -k --user 0 com.facebook.services
```

- `--user 0`: removes it for the main user only. The app stays on the system partition, so it can be restored. It doesn't free the space that copy uses.
- `-k`: keeps the app's data.
- `Success`: done. `Failure [not installed for 0]`: it wasn't installed anyway.

For a gentler option, **disable** instead of uninstall:

```bash
adb shell pm disable-user --user 0 com.facebook.services
```

### 5. Undo

If uninstalled:

```bash
adb shell cmd package install-existing com.facebook.services
```

If disabled:

```bash
adb shell pm enable com.facebook.services
```

A factory reset also brings everything back (but erases your data).

### What can be removed (Samsung)

| Group | Packages | What you lose |
|---|---|---|
| Preinstalled Facebook | `com.facebook.appmanager` `com.facebook.services` `com.facebook.system` | Facebook's automatic updates outside the Play Store |
| Bixby | `com.samsung.android.bixby.service` `com.samsung.android.bixby.wakeup` `com.samsung.android.bixby.agent` `com.samsung.android.bixbyvision.framework` `com.samsung.android.visionintelligence` `com.samsung.android.intellivoiceservice` `com.samsung.android.svoiceime` | The Bixby assistant and Samsung voice typing |
| AR Emoji and stickers | `com.samsung.android.aremoji` `com.samsung.android.aremojieditor` `com.samsung.android.app.camera.sticker.facearavatar.preload` `com.samsung.android.stickercenter` `com.samsung.android.app.dressroom` | Camera avatars and stickers |
| Kids mode and parental controls | `com.samsung.android.kidsinstaller` `com.sec.android.app.kidshome` `com.samsung.android.app.parentalcare` | Kids mode. Keep it if you use it |
| Telemetry and suggestions | `com.samsung.android.da.daagent` `com.samsung.android.dqagent` `com.samsung.android.rubin.app` `com.samsung.android.smartsuggestions` `com.samsung.android.knox.analytics.uploader` `com.samsung.android.app.tips` | Samsung's suggestions and tips |
| Link to Windows | `com.microsoft.appmanager` `com.samsung.android.mdx` `com.samsung.android.mdx.kit` | Connecting the phone to a Windows PC |
| Misc | `com.samsung.android.wallpaper.live` `com.samsung.android.dynamiclock` `com.samsung.android.app.watchmanagerstub` `com.google.android.feedback` | Live wallpapers, rotating lock screen, the Galaxy watch app installer, Google feedback |

### What can be removed (Motorola, moto g 2025)

| App | Package | What you lose |
|---|---|---|
| Glance | `com.glance.lockscreenM` | Lock screen content and ads |
| Digital Turbine | `com.dti.motorola` | Installation of promoted apps |
| Preinstalled Facebook | `com.facebook.appmanager` `com.facebook.services` `com.facebook.system` | Facebook updates outside the Play Store |
| Verizon services | `com.verizon.mips.services` | Verizon carrier features (keep it if Verizon is your carrier) |
| Motorola notices | `com.motorola.ccc.notification` | Motorola notifications |
| Google TV | `com.google.android.videos` | The app to watch and rent movies |
| Motorola help | `com.motorola.genie` | The help and support app |
| Moto Gametime | `com.motorola.gamemode` | Game mode |
| Spaces | `com.motorola.spaces` | Motorola's Spaces feature |

### Settings that also help (nothing uninstalled)

- Turn off **RAM Plus**.
- Turn off **Edge panels**.
- Restrict background use for heavy apps (social media, streaming). Note: notifications may be delayed.

### Animations, cache and optimization

Animations twice as fast, cache cleared, apps optimized and a reboot. Optimization can take about 20 minutes: it isn't frozen.

```bash
adb shell settings put global window_animation_scale 0.5
adb shell settings put global transition_animation_scale 0.5
adb shell settings put global animator_duration_scale 0.5
adb shell pm trim-caches 999G
adb shell pm bg-dexopt-job
adb reboot
```

To restore normal animations, run the first two commands again with `1.0`, and for the third use `adb shell settings delete global animator_duration_scale`.

### Be careful

- Don't remove packages you don't understand. Removing system components (phone, SystemUI, keyboard, launcher, Google Play Services) can leave the device unusable.
- Remove one group at a time, reboot and test before going on.
- When you're done, **turn USB debugging off**.
- Use at your own risk.

---

## Licencia · License

[MIT](LICENSE). Hecho por · Made by [Xpertis](https://xpertis.com.ar).
