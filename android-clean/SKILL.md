---
name: android-clean
description: Acelera y limpia teléfonos Android lentos por ADB, sin root. Lee apps, uso, tamaño y RAM, arma un HTML para elegir qué queda y qué se borra, y desinstala con confirmación y registro. Usar cuando alguien diga que un Android (Motorola, Samsung, Xiaomi u otro) anda lento, quiera sacar bloatware o apps de fábrica, listar o borrar muchas apps, o usar adb / depuración USB o inalámbrica para optimizarlo. Also use for "slow Android phone", "debloat", "remove preinstalled apps with adb".
---

# Limpieza de Android por ADB

El script `scripts/limpiar.py` hace el trabajo repetitivo. Tu parte es conseguir la conexión, identificar apps desconocidas, explicar qué limita al equipo y evitar que la persona pierda datos.

Respondé en el idioma de la persona.

## Antes de empezar: dónde corren los comandos

ADB necesita una computadora con el teléfono por USB o en la misma red WiFi. Un contenedor en la nube no ve ni el USB ni esa red. Si tu terminal no está en la computadora de la persona, no insistas con la conexión: dale los comandos para que los corra ella y pedile los archivos de la carpeta `limpieza/`.

Confirmá que el dueño del teléfono está de acuerdo. El listado muestra bancos, salud y hábitos de uso, así que los archivos quedan en la computadora local y no se publican.

## Pasos

### 1. Conectar

En el teléfono: Ajustes > Acerca del teléfono > tocar 7 veces "Número de compilación". Después, Opciones para desarrolladores > Depuración por USB o Depuración inalámbrica.

```bash
python3 scripts/limpiar.py conectar
```

Por WiFi pide el código de 6 dígitos, así que lo corre la persona en su terminal. Si falla, leé `references/problemas.md`.

### 2. Leer

```bash
python3 scripts/limpiar.py leer --salida limpieza
```

Es de solo lectura. Genera `limpieza/datos.json` y `limpieza/elegir.html`.

Revisá en `datos.json` las apps cuyo nombre (`n`) es igual al paquete (`p`): no están en el catálogo. Identificalas buscando el paquete, escribí un `notas.json` y volvé a leer con `--notas notas.json`:

```json
{"com.ejemplo.app": {"nombre": "Ejemplo", "nota": "Guarda recetas.", "nivel": "cuidado"}}
```

`nivel` puede ser `sugerida`, `cuidado` o no estar. Usá `cuidado` si al borrarla se pierden datos, dinero, acceso o seguridad: chats, bancos, autenticadores, salud, ubicación familiar. Si no pudiste identificar una app, decilo en la nota en vez de adivinar.

### 3. Explicar qué lo hace lento

Mirá `ram_mb`, `ram_libre_mb`, `swap_mb` y `disco_libre_gb`. Con 4 GB o menos y mucho swap, el límite suele ser la RAM: ayuda sacar lo que corre de fondo, no lo que solo ocupa disco. Poco espacio libre (menos del 10 %) también frena. No prometas más que eso.

### 4. Elegir

La persona abre `elegir.html`, toca **Queda** o **Borrar** en cada app y descarga `seleccion.txt`. Lo que no elige no se borra.

### 5. Revisar y borrar

```bash
python3 scripts/limpiar.py borrar seleccion.txt --salida limpieza
```

Sin terminal interactiva, muestra el plan y un código, y no borra nada. Mostrale a la persona la lista completa. Si aparecen apps marcadas **MUY USADA**, preguntá por ellas de forma explícita: suele ser señal de que entendió la selección al revés. No la inviertas por tu cuenta.

Solo con un sí claro a esa lista, repetí el comando con `--confirmar CODIGO`. El código vale para esa lista exacta. La optimización puede tardar 20 minutos o más.

### 6. Cerrar

Contá qué se borró, qué falló y cuánto espacio se liberó. Recordale desactivar la depuración. Para reponer las apps de fábrica y las animaciones:

```bash
python3 scripts/limpiar.py restaurar --salida limpieza
```

Las apps de Play Store se reinstalan a mano y sus datos no vuelven.

## Límites

- De fábrica solo se borra lo que figura en `references/catalogo.json` con `"fabrica": true`. No uses `pm uninstall` a mano para saltear eso: sacar un componente equivocado puede dejar el equipo sin arrancar.
- Si el teléfono es de una empresa o tiene un administrador de dispositivo, frená y consultá.
