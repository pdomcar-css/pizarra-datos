"""Descarga los precios oficiales de carburantes (Ministerio para la Transición
Ecológica, datos abiertos) y los guarda en un archivo JSON compacto por provincia.

Uso:  python scripts/gasolineras.py <carpeta_salida>

Hace UNA sola petición con todas las estaciones de España (en vez de 52) para
no cargar el servicio del Ministerio.
"""
import json, os, sys, time, urllib.request, urllib.error

URL = "https://sedeaplicaciones.minetur.gob.es/ServiciosRESTCarburantes/PreciosCarburantes/EstacionesTerrestres/"
UA = "PizarraSolidaria/1.0 (+https://www.pizarrasolidaria.com/datos-en-directo/)"
CAMPOS = {
    "g95": "Precio Gasolina 95 E5",
    "g98": "Precio Gasolina 98 E5",
    "goa": "Precio Gasoleo A",
    "gop": "Precio Gasoleo Premium",
    "glp": "Precio Gases licuados del petróleo",
}


def descargar():
    ultimo = None
    for intento in range(3):
        try:
            req = urllib.request.Request(URL, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode("utf-8-sig"))
        except urllib.error.HTTPError as e:
            ultimo = f"HTTP {e.code}: {e.read()[:300]!r}"
        except Exception as e:  # red, tiempo de espera, JSON roto…
            ultimo = repr(e)
        print(f"Intento {intento + 1} fallido: {ultimo}", flush=True)
        time.sleep(20 * (intento + 1))
    sys.exit(f"No se pudo descargar del Ministerio: {ultimo}")


def num(s):
    s = str(s or "").strip().replace(",", ".")
    try:
        v = float(s)
    except ValueError:
        return None
    return v if v > 0 else None


def procesar(datos):
    """Devuelve {provincia: {fecha, estaciones: [...]}} con el mismo formato que api.php."""
    fecha = datos.get("Fecha", "")
    por_prov = {}
    for e in datos.get("ListaEESSPrecio", []):
        p = {k: v for k, campo in CAMPOS.items() if (v := num(e.get(campo))) is not None}
        prov = str(e.get("IDProvincia", "")).zfill(2)
        if not p or not prov.strip("0"):
            continue
        por_prov.setdefault(prov, []).append({
            "id": e.get("IDEESS", ""), "r": e.get("Rótulo", ""), "d": e.get("Dirección", ""),
            "l": e.get("Localidad", ""), "m": e.get("Municipio", ""), "cp": e.get("C.P.", ""),
            "h": e.get("Horario", ""),
            "la": num(e.get("Latitud")) or 0,
            "lo": float(str(e.get("Longitud (WGS84)", "0")).replace(",", ".") or 0),
            "p": p,
        })
    return {prov: {"fecha": fecha, "estaciones": est} for prov, est in por_prov.items()}


def main():
    salida = os.path.join(sys.argv[1] if len(sys.argv) > 1 else "salida", "gasolineras")
    os.makedirs(salida, exist_ok=True)
    resultado = procesar(descargar())
    if len(resultado) < 40:
        sys.exit(f"Datos incompletos: solo {len(resultado)} provincias. No se publica nada.")
    for prov, contenido in resultado.items():
        with open(os.path.join(salida, f"{prov}.json"), "w", encoding="utf-8") as f:
            json.dump(contenido, f, ensure_ascii=False, separators=(",", ":"))
    total = sum(len(v["estaciones"]) for v in resultado.values())
    with open(os.path.join(salida, "index.json"), "w", encoding="utf-8") as f:
        json.dump({"fecha": next(iter(resultado.values()))["fecha"], "provincias": len(resultado), "estaciones": total}, f)
    print(f"OK: {total} gasolineras en {len(resultado)} provincias.")


if __name__ == "__main__":
    main()
