#!/usr/bin/env python3
"""Limpieza de telefonos Android por ADB, con eleccion en HTML y confirmacion.

  limpiar.py conectar            ve el estado y vincula por WiFi si hace falta
  limpiar.py leer                lee el telefono (no cambia nada) y arma elegir.html
  limpiar.py borrar SELECCION    muestra el plan, pide confirmacion y borra
  limpiar.py restaurar           repone las apps de fabrica y las animaciones

Solo usa la biblioteca estandar de Python 3.8+ y el programa adb.
"""
import argparse, datetime as dt, hashlib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CATALOGO = AQUI.parent / "references" / "catalogo.json"
PAQUETE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+$")
ANIM = ["window_animation_scale", "transition_animation_scale", "animator_duration_scale"]
AJUSTES = {
    "animaciones": "Acelerar las animaciones (0,5x)",
    "cache": "Limpiar la caché de las apps",
    "optimizar": "Optimizar las apps que quedan",
    "reiniciar": "Reiniciar al terminar",
}
# Nunca se tocan, ni aunque aparezcan en una seleccion editada a mano.
INTOCABLES = {
    "android", "com.android.systemui", "com.android.settings", "com.android.phone", "com.android.shell",
    "com.android.vending", "com.google.android.gms", "com.google.android.gsf", "com.google.android.webview",
    "com.android.webview", "com.google.android.packageinstaller", "com.android.packageinstaller",
    "com.google.android.permissioncontroller", "com.android.permissioncontroller", "com.android.keychain",
    "com.google.android.ext.services", "com.google.android.networkstack", "com.android.bluetooth",
    "com.android.nfc", "com.google.android.safetycore", "com.google.android.contactkeys", "com.google.android.ims",
}
DELICADAS = re.compile(r"bank|banco|banking|wallet|billetera|authenticator|2fa|otp|token|passw|health|salud|crypto|\.gob\.|\.gov\.|\.afip\.", re.I)


def fin(msg):
    sys.exit("\n" + msg)


def buscar_adb():
    extra = [Path.home() / "Library/Android/sdk/platform-tools", Path.home() / "Android/Sdk/platform-tools",
             Path("/opt/homebrew/bin"), Path("/usr/local/bin")]
    if os.environ.get("LOCALAPPDATA"):
        extra.append(Path(os.environ["LOCALAPPDATA"]) / "Android/Sdk/platform-tools")
    ruta = os.pathsep.join([os.environ.get("PATH", "")] + [str(p) for p in extra])
    return shutil.which("adb", path=ruta) or fin(
        "No encuentro adb. Instalá Android platform-tools:\n"
        "  macOS:   brew install --cask android-platform-tools\n"
        "  Debian:  sudo apt install adb\n"
        "  Windows: winget install Google.PlatformTools")


def adb(*args, seg=60):
    try:
        r = subprocess.run([ADB, *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=seg)
        return r.stdout.decode("utf-8", "replace").replace("\r", "")
    except subprocess.TimeoutExpired:
        return "ERROR: tiempo agotado"


def equipos():
    out = []
    for l in adb("devices").splitlines()[1:]:
        p = l.split("\t")
        if len(p) == 2:
            out.append((p[0], p[1].strip()))
    return out


def puerto(tipo):
    return next((l.split()[-1] for l in adb("mdns", "services").splitlines() if tipo in l), None)


class Telefono:
    def __init__(self, serial):
        self.s = serial
        self.modelo = self.sh("getprop ro.product.model").strip()
        self.id = hashlib.sha256((self.sh("getprop ro.serialno").strip() or serial).encode()).hexdigest()[:10]
        u = self.sh("am get-current-user").strip()
        self.usuario = u if u.isdigit() else "0"

    def sh(self, cmd, seg=120):
        return adb("-s", self.s, "shell", cmd, seg=seg)

    def paquetes(self, filtro=""):
        t = self.sh(f"pm list packages --user {self.usuario} {filtro}")
        return [l[8:].split()[0] for l in t.splitlines() if l.startswith("package:")]

    def protegidos(self):
        p = set(INTOCABLES)
        for rol in ("HOME", "DIALER", "SMS"):
            p.update(x for x in self.sh(f"cmd role get-role-holders android.app.role.{rol}").split() if PAQUETE.match(x))
        ime = self.sh("settings get secure default_input_method").strip().split("/")[0]
        if PAQUETE.match(ime):
            p.add(ime)
        return p


def elegir_telefono(serial=None):
    eq = equipos()
    if not any(e == "device" for _, e in eq):
        c = puerto("_adb-tls-connect")
        if c:
            adb("connect", c)
            time.sleep(2)
            eq = equipos()
    listos = [s for s, e in eq if e == "device"]
    if serial:
        if serial not in listos:
            fin(f"El teléfono {serial} no está conectado.")
        return Telefono(serial)
    if not listos:
        if any(e == "unauthorized" for _, e in eq):
            fin("Falta aceptar el aviso de depuración en la pantalla del teléfono.")
        fin("No hay ningún teléfono conectado. Probá: limpiar.py conectar")
    tel = [Telefono(s) for s in listos]
    if len({t.id for t in tel}) > 1:  # el mismo equipo puede figurar dos veces (USB y WiFi)
        fin("Hay más de un teléfono. Elegí uno con --serial:\n" + "\n".join(f"  {t.s}  {t.modelo}" for t in tel))
    return tel[0]


def cmd_conectar(a):
    if not any(e == "device" for _, e in equipos()):
        c = puerto("_adb-tls-connect")
        if c:
            adb("connect", c)
            time.sleep(2)
    if not any(e == "device" for _, e in equipos()):
        if any(e == "unauthorized" for _, e in equipos()):
            fin("Aceptá el aviso de depuración en la pantalla del teléfono y repetí el comando.")
        print("Por USB: activá Depuración por USB, conectá el cable y repetí el comando.\n"
              "Por WiFi: abrí Depuración inalámbrica > Vincular dispositivo con código y dejá esa pantalla abierta.")
        if not sys.stdin.isatty():
            fin("La vinculación por WiFi pide un código: corré este comando en tu terminal.")
        print("Buscando el teléfono (2 minutos)...")
        p = None
        for _ in range(60):
            p = puerto("_adb-tls-pairing")
            if p or any(e == "device" for _, e in equipos()):
                break
            time.sleep(2)
        if p:
            print(adb("pair", p, input(f"Encontrado en {p}. Código de 6 dígitos: ").strip()))
            time.sleep(3)
    t = elegir_telefono(a.serial)
    print(f"Conectado: {t.modelo} ({t.s})")


# ---------- lectura ----------
def tamanios(txt):
    def arr(k):
        m = re.search(r"^\s*" + k + r": (\[.*\])", txt, re.M)
        return json.loads(m[1]) if m else []
    return {p: v for p, *v in zip(arr("Package Names"), arr("App Sizes"), arr("App Data Sizes"), arr("Cache Sizes"))}


def uso(txt):
    ult, minutos, desde = {}, {}, ""
    anual = txt.split("In-memory yearly stats")[-1] if "In-memory yearly stats" in txt else ""
    m = re.search(r'timeRange="([^,"]+)', anual)
    if m:
        desde = m[1].strip()
    pat = re.compile(r'package=(\S+) totalTimeUsed="([\d:]+)" lastTimeUsed="(\d{4}-\d\d-\d\d)')
    for m in pat.finditer(txt):
        if m[3] > "1971":
            ult[m[1]] = max(ult.get(m[1], ""), m[3])
    for m in pat.finditer(anual):
        s = 0
        for x in m[2].split(":"):
            s = s * 60 + int(x)
        minutos[m[1]] = max(minutos.get(m[1], 0), s // 60)
    return ult, minutos, desde


def ram(txt):
    r = {}
    b = re.split(r"Total (?:RSS|PSS) by process:", txt)
    b = re.split(r"\n\s*Total (?:RSS|PSS) by", b[1])[0] if len(b) > 1 else ""
    for m in re.finditer(r"^\s+([\d,]+)K: ([\w.]+)[^\n]*\(pid", b, re.M):
        r[m[2]] = r.get(m[2], 0) + int(m[1].replace(",", ""))
    return r


def armar(usuario, sistema, desact, protegidos, tam, us, mem, notas=None):
    cat = json.loads(CATALOGO.read_text("utf-8"))
    cat.update(notas or {})
    ult, minu, _ = us
    limite = (dt.date.today() - dt.timedelta(days=90)).isoformat()
    apps = []
    for p in dict.fromkeys(usuario + sistema):
        fab = p in sistema
        c = cat.get(p, {})
        # De fabrica solo se ofrece lo que esta en el catalogo: el resto puede dejar el equipo sin andar.
        if p in protegidos or (fab and (not c.get("fabrica") or p in desact)):
            continue
        a, d, k = tam.get(p, (0, 0, 0))
        nivel = c.get("nivel", "")
        if not nivel and DELICADAS.search(p):
            nivel = "cuidado"
        if not nivel and not fab and ult and ult.get(p, "") < limite:
            nivel = "pocouso"
        apps.append(dict(p=p, n=c.get("nombre", p), t=c.get("nota", ""), f=nivel, k="s" if fab else "u",
                         mb=round((a + d) / 1e6), ult=ult.get(p, ""), min=minu.get(p, 0), ram=mem.get(p, 0) // 1024))
    return apps


def generar_html(datos, destino):
    j = json.dumps(datos, ensure_ascii=False).replace("<", "\\u003c")
    destino.write_text((AQUI / "plantilla.html").read_text("utf-8").replace("__DATOS__", j), "utf-8")


def cmd_leer(a):
    t = elegir_telefono(a.serial)
    print(f"Leyendo {t.modelo}. No se cambia nada en el teléfono...")
    usr, sis = t.paquetes("-3"), t.paquetes("-s")
    if not usr and not sis:
        fin("No pude leer las apps.")
    us = uso(t.sh("dumpsys usagestats", 180))
    mem = t.sh("cat /proc/meminfo")
    kb = lambda k: int((re.search(k + r":\s+(\d+)", mem) or [0, 0])[1])
    disco = t.sh("df -k /data").strip().splitlines()[-1].split()
    apps = armar(usr, sis, set(t.paquetes("-d")), t.protegidos(), tamanios(t.sh("dumpsys diskstats")), us,
                 ram(t.sh("dumpsys meminfo", 180)), json.loads(Path(a.notas).read_text("utf-8")) if a.notas else None)
    datos = dict(modelo=t.modelo, id=t.id, android=t.sh("getprop ro.build.version.release").strip(),
                 fecha=dt.date.today().isoformat(), desde=us[2], conuso=bool(us[0]), apps=apps, ajustes=AJUSTES,
                 ram_mb=kb("MemTotal") // 1024, ram_libre_mb=kb("MemAvailable") // 1024,
                 swap_mb=(kb("SwapTotal") - kb("SwapFree")) // 1024,
                 disco_libre_gb=round(int(disco[3]) / 1048576) if len(disco) > 3 and disco[3].isdigit() else None,
                 encendido=t.sh("uptime").strip())
    sal = Path(a.salida)
    sal.mkdir(parents=True, exist_ok=True)
    (sal / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1), "utf-8")
    generar_html(datos, sal / "elegir.html")
    print(f"RAM: {datos['ram_mb']} MB, disponibles {datos['ram_libre_mb']} MB, {datos['swap_mb']} MB en swap. "
          f"Disco libre: {datos['disco_libre_gb']} GB.\nApps para elegir: {len(apps)}\n\n"
          f"Abrí {sal / 'elegir.html'}, elegí y descargá seleccion.txt.")


# ---------- borrado ----------
def leer_seleccion(ruta):
    borrar, ajustes, meta = [], [], {}
    for i, l in enumerate(Path(ruta).read_text("utf-8-sig").splitlines(), 1):
        if l.startswith("#") or not l.strip():
            m = re.match(r"#\s*(\w+)=(.*)", l)
            if m:
                meta[m[1]] = m[2].strip()
            continue
        c = l.split("\t")
        if c[0] == "BORRAR":
            if len(c) < 2 or not PAQUETE.match(c[1]):
                fin(f"Línea {i} inválida. No se hizo nada.")
            borrar.append((c[1], c[2] if len(c) > 2 else c[1]))
        elif c[0] == "AJUSTE":
            if len(c) < 2 or c[1] not in AJUSTES:
                fin(f"Ajuste desconocido en la línea {i}. No se hizo nada.")
            ajustes.append(c[1])
        elif c[0] not in ("QUEDA", "SIN_ELEGIR"):
            fin(f"No entiendo la línea {i}. No se hizo nada.")
    return list(dict(borrar).items()), ajustes, meta


def cmd_borrar(a):
    borrar, ajustes, meta = leer_seleccion(a.seleccion)
    t = elegir_telefono(a.serial)
    if meta.get("equipo") != t.id:
        fin(f"Esta selección no es de este teléfono ({t.modelo}). Volvé a correr 'leer'. No se hizo nada.")
    usr, sis, prot = set(t.paquetes("-3")), set(t.paquetes("-s")), t.protegidos()
    cat = json.loads(CATALOGO.read_text("utf-8"))
    plan, fuera = [], []
    for p, n in borrar:
        if p in prot:
            fuera.append(f"{n}: protegida")
        elif p in usr:
            plan.append((p, n, "u"))
        elif p in sis and cat.get(p, {}).get("fabrica"):
            plan.append((p, n, "s"))
        else:
            fuera.append(f"{n}: " + ("de fábrica y fuera del catálogo" if p in sis else "ya no está"))
    ult, minu, _ = uso(t.sh("dumpsys usagestats", 180))
    semana = (dt.date.today() - dt.timedelta(days=7)).isoformat()
    print(f"\nTeléfono: {t.modelo}\nSE VAN A BORRAR {len(plan)} APPS:")
    for p, n, k in plan:
        av = []
        if k == "s":
            av.append("de fábrica")
        if minu.get(p, 0) >= 600:
            av.append(f"MUY USADA: {minu[p] // 60} h")
        elif ult.get(p, "") >= semana:
            av.append("usada esta semana")
        if cat.get(p, {}).get("nivel") == "cuidado" or DELICADAS.search(p):
            av.append("revisar antes")
        print(f"  - {n}" + (f"  [{'; '.join(av)}]" if av else ""))
    for f in fuera:
        print(f"  (se saltea) {f}")
    print("Ajustes: " + (", ".join(AJUSTES[x] for x in ajustes) or "ninguno"))
    print("\nLas apps que no son de fábrica pierden sus datos y eso no se deshace.")
    if not plan and not ajustes:
        fin("No hay nada para hacer.")
    # El codigo depende de la lista exacta: si la lista cambia, la confirmacion anterior no sirve.
    cod = hashlib.sha256(json.dumps([t.id, sorted(x[0] for x in plan), sorted(ajustes)]).encode()).hexdigest()[:8]
    if a.confirmar:
        if a.confirmar != cod:
            fin("El código no corresponde a esta lista. No se hizo nada.")
    elif sys.stdin.isatty():
        if input("Escribí BORRAR para seguir: ").strip() != "BORRAR":
            fin("Cancelado. No se hizo nada.")
    else:
        fin(f"No se hizo nada todavía. Para ejecutar esta lista exacta: --confirmar {cod}")

    sal = Path(a.salida)
    sal.mkdir(parents=True, exist_ok=True)
    reg = dict(equipo=t.id, modelo=t.modelo, fecha=dt.datetime.now().isoformat(timespec="seconds"),
               borradas=[], fallos=[], animaciones=None)
    ruta = sal / f"registro-{dt.datetime.now():%Y%m%d-%H%M%S}.json"
    guardar = lambda: ruta.write_text(json.dumps(reg, ensure_ascii=False, indent=1), "utf-8")
    for p, n, k in plan:
        r = t.sh(f"pm uninstall --user {t.usuario} {p}").strip()
        ok = r.endswith("Success")
        reg["borradas" if ok else "fallos"].append(dict(paquete=p, nombre=n, fabrica=k == "s", respuesta=r))
        guardar()
        print(f"  {'borrada' if ok else 'FALLÓ  '}  {n}" + ("" if ok else f": {r}"))
    if "animaciones" in ajustes:
        reg["animaciones"] = {k: t.sh(f"settings get global {k}").strip() for k in ANIM}
        guardar()
        for k in ANIM:
            t.sh(f"settings put global {k} 0.5")
        print("  animaciones en 0,5x")
    if "cache" in ajustes:
        t.sh("pm trim-caches 999G", 600)
        print("  caché limpia")
    if "optimizar" in ajustes:
        print("  optimizando, puede tardar varios minutos...", flush=True)
        print("  " + (t.sh("pm bg-dexopt-job", 3600).strip().splitlines() or ["listo"])[-1])
    guardar()
    if "reiniciar" in ajustes:
        adb("-s", t.s, "reboot")
        print("  reiniciando")
    print(f"\nListo: {len(reg['borradas'])} borradas, {len(reg['fallos'])} con error. Registro: {ruta}")


def cmd_restaurar(a):
    t = elegir_telefono(a.serial)
    regs = [r for r in (json.loads(f.read_text("utf-8")) for f in sorted(Path(a.salida).glob("registro-*.json")))
            if r["equipo"] == t.id]
    if not regs:
        fin("No hay registros de este teléfono en " + a.salida)
    for p, n in {b["paquete"]: b["nombre"] for r in regs for b in r["borradas"] if b["fabrica"]}.items():
        print(f"  {n}: " + t.sh(f"cmd package install-existing --user {t.usuario} {p}").strip())
    prev = next((r["animaciones"] for r in regs if r["animaciones"]), None)  # la primera es la original
    for k, v in (prev or {}).items():
        if k in ANIM:
            t.sh(f"settings put global {k} {float(v)}" if re.fullmatch(r"[\d.]+", v) else f"settings delete global {k}")
    print("Las apps que no son de fábrica se reinstalan desde Play Store. Sus datos no se recuperan.")


def main():
    global ADB
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    b = argparse.ArgumentParser(add_help=False)
    b.add_argument("--serial", help="teléfono a usar si hay más de uno")
    b.add_argument("--salida", default="limpieza", help="carpeta de trabajo (por defecto: limpieza)")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("conectar", parents=[b])
    s.add_parser("leer", parents=[b]).add_argument("--notas", help="JSON con nombres y notas extra por paquete")
    x = s.add_parser("borrar", parents=[b])
    x.add_argument("seleccion")
    x.add_argument("--confirmar", metavar="CODIGO", help="código que muestra el plan, para uso sin terminal interactiva")
    s.add_parser("restaurar", parents=[b])
    a = p.parse_args()
    ADB = buscar_adb()
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    main()
