"""Append daily observations. UTC dates, integer euro cents, null for unverified prices."""
import argparse
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError

import mas
import opencesta

SOURCE = Path(__file__).with_name("historial.json")
OPEN = ("mad1", "bcn1", "vlc1", "alc1", "dia")


def extend(data, day, capture, retail):
    dates, groups = data["dates"], data["series"]
    first = date.fromisoformat(dates[0])
    last = date.fromisoformat(dates[-1])
    if not 0 <= (day - last).days <= 365:
        raise ValueError("Fecha incorrecta o interrupción de más de un año")
    if dates != [(first + timedelta(days=i)).isoformat() for i in range(len(dates))]:
        raise ValueError("Las fechas deben ser consecutivas y únicas")
    if set(groups) != {*OPEN, "mas"}:
        raise ValueError("Fuentes inesperadas")
    for group in groups.values():
        for series in group.values():
            if len(series) != len(dates):
                raise ValueError("Serie dañada")
    while last < day:
        last += timedelta(days=1)
        dates.append(last.isoformat())
        for group in groups.values():
            for series in group.values():
                series.append(None)

    def store(index, group, new):
        rows = groups[group]
        if not isinstance(new, dict) or set(new) - set(rows):
            raise ValueError("Revisar el catálogo de " + group)
        for url, price in new.items():
            if price is None:
                continue
            if type(price) is not int or not 1 <= price <= 999999:
                raise ValueError("Importe inválido")
            if rows[url][index] is not None and rows[url][index] != price:
                raise ValueError("No se puede sustituir una observación guardada")
            rows[url][index] = price

    def missing(index, group):
        return all(s[index] is None for s in groups[group].values())

    # A missing release may be published late. Never backdate a retailer web page.
    for i in range(max(0, len(dates) - 7), len(dates)):
        empty = [g for g in OPEN if missing(i, g)]
        if not empty:
            continue
        try:
            observed = capture(dates[i])
            for group in empty:
                store(i, group, observed.get(group, {}))
        except HTTPError as exc:
            print("Publicación pendiente", dates[i], exc.code)
        except (OSError, ValueError, KeyError) as exc:
            print("Revisar OpenCesta", dates[i], type(exc).__name__)
    if missing(-1, "mas"):
        prices = retail()
        if datetime.now(timezone.utc).date() == day:
            store(-1, "mas", prices)

    totals = {g: sum(row[-1] is not None for row in rows.values()) for g, rows in groups.items()}
    for group, n in totals.items():
        print(day, group, n, "/", len(groups[group]))
    return all(n >= len(groups[g]) * 0.8 for g, n in totals.items())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verifica el último día sin escribir ni consultar MAS")
    args = parser.parse_args()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    today = datetime.now(timezone.utc).date()
    if args.check:
        day = data["dates"][-1]
        rows = opencesta.collect(day)
        for zone in OPEN:
            if rows[zone] != {url: row[-1] for url, row in data["series"][zone].items()}:
                raise ValueError("No coincide " + zone)
        print("Verificadas las observaciones de OpenCesta de", day)
        return
    ok = extend(data, today, opencesta.collect, mas.collect)
    path = SOURCE.with_suffix(".tmp")
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    path.replace(SOURCE)
    if not ok:
        print("Cobertura insuficiente en una fuente. Se conservan los datos comprobados.")
        raise SystemExit(2)


if __name__ == "__main__":
    main()
