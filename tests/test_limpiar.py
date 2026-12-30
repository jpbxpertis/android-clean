"""Prueba el flujo completo contra un adb simulado, con datos inventados."""
import json, os, re, stat, subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "android-clean/scripts/limpiar.py"
FALSO = r'''#!@PY@
import sys, os, json, datetime
a = " ".join(sys.argv[1:]); d = os.path.dirname(os.path.abspath(__file__))
open(d + "/log", "a").write(a + "\n")
hoy = datetime.date.today().isoformat()
c = a.split(" shell ", 1)[-1]
def pk(l): print("\r\n".join("package:" + x for x in l))
def us(p, h, f): return f'      package={p} totalTimeUsed="{h}" lastTimeUsed="{f} 10:00:00" x'
if a == "devices": print("List of devices attached\nX1\tdevice")
elif "ro.product.model" in c: print("Prueba 1")
elif "ro.serialno" in c: print(os.environ.get("SERIE", "S1"))
elif "get-current-user" in c: print("0")
elif "list packages" in c and "-3" in c: pk(["com.whatsapp", "com.ejemplo.juego", "com.otro.banco", "com.teclado.raro"])
elif "list packages" in c and "-s" in c: pk(["com.android.systemui", "com.facebook.services", "com.fabrica.rara"])
elif "list packages" in c and "-d" in c: pk([])
elif "default_input_method" in c: print("com.teclado.raro/.Ime")
elif "HOME" in c: print("com.launcher.uno")
elif "usagestats" in c: print('  In-memory yearly stats\n  timeRange="1/1/2026, 0:00 - x"\n' + us("com.whatsapp", "372:10:05", hoy) + "\n" + us("com.ejemplo.juego", "00:00", "1969-12-31"))
elif "diskstats" in c: print('Package Names: ["com.whatsapp","com.ejemplo.juego"]\nApp Sizes: [1000000,5000000]\nApp Data Sizes: [2000000,0]\nCache Sizes: [0,0]')
elif c == "dumpsys meminfo": print("Total RSS by process:\n    204,800K: com.whatsapp (pid 5)\n\nTotal RSS by OOM adjustment:\n    999,999K: com.whatsapp (pid 5)")
elif "/proc/meminfo" in c: print("MemTotal: 4000000 kB\nMemAvailable: 800000 kB\nSwapTotal: 100 kB\nSwapFree: 50 kB")
elif "df -k" in c: print("Filesystem 1K Used Avail Use% M\n/dev/x 100 50 10485760 50% /data")
elif "settings get global" in c: print("null" if "animator" in c else "1.0")
elif "uninstall" in c or "install-existing" in c: print("Success")
'''


class Flujo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        f = self.d / "adb"
        f.write_text(FALSO.replace("@PY@", sys.executable))
        f.chmod(f.stat().st_mode | stat.S_IEXEC)

    def correr(self, *a, **env):
        r = subprocess.run([sys.executable, str(SCRIPT), *a, "--salida", str(self.d / "s")], text=True, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           env={**os.environ, "PATH": f"{self.d}{os.pathsep}{os.environ['PATH']}", **env})
        return r.returncode, r.stdout

    def log(self):
        return (self.d / "log").read_text()

    def leer(self):
        rc, o = self.correr("leer")
        self.assertEqual(rc, 0, o)
        return json.loads((self.d / "s/datos.json").read_text("utf-8"))

    def seleccion(self, *lineas, equipo=None):
        f = self.d / "sel.txt"
        f.write_text(f"# equipo={equipo or self.leer()['id']}\n" + "\n".join(lineas) + "\n", "utf-8")
        return str(f)

    def test_leer_no_cambia_nada_y_filtra(self):
        d = self.leer()
        a = {x["p"]: x for x in d["apps"]}
        self.assertEqual(set(a), {"com.whatsapp", "com.ejemplo.juego", "com.otro.banco", "com.facebook.services"})
        self.assertEqual((a["com.whatsapp"]["mb"], a["com.whatsapp"]["ram"], a["com.whatsapp"]["min"]), (3, 200, 22330))
        self.assertEqual(a["com.otro.banco"]["f"], "cuidado")
        self.assertEqual(a["com.ejemplo.juego"]["f"], "pocouso")
        self.assertNotIn("S1", json.dumps(d))
        self.assertNotRegex(self.log(), r"uninstall|settings put|trim-caches|reboot")

    def test_sin_confirmar_no_borra(self):
        rc, o = self.correr("borrar", self.seleccion("BORRAR\tcom.whatsapp\tWhatsApp"))
        self.assertNotEqual(rc, 0)
        self.assertIn("MUY USADA: 372 h", o)
        self.assertNotIn("uninstall", self.log())

    def test_confirmar_y_restaurar(self):
        s = self.seleccion("BORRAR\tcom.ejemplo.juego\tJuego", "BORRAR\tcom.facebook.services\tFB", "BORRAR\tcom.android.systemui\tUI",
                           "BORRAR\tcom.fabrica.rara\tRara", "BORRAR\tcom.teclado.raro\tTeclado", "AJUSTE\tanimaciones", "QUEDA\tcom.whatsapp\tW")
        cod = re.search(r"--confirmar (\w+)", self.correr("borrar", s)[1])[1]
        self.assertNotEqual(self.correr("borrar", s, "--confirmar", "malo")[0], 0)
        self.assertNotIn("uninstall", self.log())
        rc, o = self.correr("borrar", s, "--confirmar", cod)
        self.assertEqual(rc, 0, o)
        self.assertEqual(re.findall(r"uninstall --user 0 (\S+)", self.log()), ["com.ejemplo.juego", "com.facebook.services"])
        rc, o = self.correr("restaurar")
        self.assertEqual(rc, 0, o)
        self.assertEqual(re.findall(r"install-existing --user 0 (\S+)", self.log()), ["com.facebook.services"])
        self.assertIn("settings put global window_animation_scale 1.0", self.log())
        self.assertIn("settings delete global animator_duration_scale", self.log())

    def test_otro_telefono(self):
        rc, o = self.correr("borrar", self.seleccion("BORRAR\tcom.whatsapp\tW"), SERIE="S2")
        self.assertIn("no es de este teléfono", o)

    def test_rechaza_inyeccion(self):
        rc, o = self.correr("borrar", self.seleccion("BORRAR\tcom.a.b;reboot\tx"))
        self.assertIn("inválida", o)
        self.assertNotIn("reboot", self.log())


if __name__ == "__main__":
    unittest.main()
