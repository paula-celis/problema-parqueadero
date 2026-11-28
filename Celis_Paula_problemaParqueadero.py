"""Simulacion reproducible del sistema de parqueaderos Supercentro.

Ejecutar: python Apellido_Nombre_problemaParqueadero.py
Genera tablas CSV y figuras PNG en la carpeta resultados/.
"""
from pathlib import Path
import csv
import heapq
import math
import random
import statistics

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "resultados"
OUT.mkdir(exist_ok=True)
SEED = 20261123
TIPOS = ["Rapido", "Normal", "Lento", "Muy lento"]
SHARES = [0.25, 0.20, 0.275, 0.275]
SERVICE_MEANS = [1.0, 3.0, 4.0, 6.0]
INTERARRIVAL_MEANS = [3.0, 3.0, 5.0, 7.0]
N_CAJA = 3
MAX_REPS = 300
MIN_REPS = 30
TOL = 0.01
STREAK_REQUIRED = 15


def simulate_cashier(rng, horizon=100_000.0, warmup=500.0):
    """One M/M/1 queue; exponential aggregate arrivals and class-mixed service."""
    t = 0.0
    next_arrival = rng.expovariate(1 / sum(p * m for p, m in zip(SHARES, INTERARRIVAL_MEANS)))
    next_departure = math.inf
    busy = False
    queue = []
    served = 0
    count_by_type = [0] * len(TIPOS)
    service_sum = [0.0] * len(TIPOS)
    total_wait = total_system = 0.0
    pre_services, pre_waits = [], []
    area_n = area_busy = last_t = 0.0
    while True:
        event_t = min(next_arrival, next_departure)
        if event_t > horizon:
            dt = horizon - last_t
            area_n += (len(queue) + int(busy)) * dt
            area_busy += int(busy) * dt
            break
        dt = event_t - last_t
        area_n += (len(queue) + int(busy)) * dt
        area_busy += int(busy) * dt
        last_t = t = event_t
        if next_arrival <= next_departure:
            typ = rng.choices(range(len(TIPOS)), weights=SHARES, k=1)[0]
            if t >= warmup:
                queue.append((t, typ))
            else:
                # Warm-up jobs are processed but excluded from reported statistics.
                queue.append((t, typ, True))
            next_arrival = t + rng.expovariate(1 / sum(p * m for p, m in zip(SHARES, INTERARRIVAL_MEANS)))
            if not busy:
                at, ct, *flag = queue.pop(0)
                busy = True
                next_departure = t + rng.expovariate(1 / SERVICE_MEANS[ct])
                active = (at, ct, bool(flag), t)
        else:
            at, ct, excluded, service_start = active
            service = next_departure - service_start
            wait = service_start - at
            if t < warmup:
                pre_services.append(service)
                pre_waits.append(wait)
            if not excluded and t >= warmup:
                served += 1
                count_by_type[ct] += 1
                service_sum[ct] += service
                total_wait += wait
                total_system += t - at
            if queue:
                at, ct, *flag = queue.pop(0)
                excluded = bool(flag)
                active = (at, ct, excluded, t)
                next_departure = t + rng.expovariate(1 / SERVICE_MEANS[ct])
                busy = True
            else:
                busy = False
                next_departure = math.inf
    mins = horizon - warmup
    rates = [c / mins for c in count_by_type]
    return {
        "served": served, "type_counts": count_by_type, "service_means": [service_sum[i] / count_by_type[i] if count_by_type[i] else 0 for i in range(4)],
        "type_rates": rates, "wait_mean": total_wait / served if served else 0,
        "system_mean": total_system / served if served else 0,
        "queue_mean": max(0, area_n / horizon - area_busy / horizon),
        "utilization": area_busy / horizon, "warmup": warmup,
        "pre_service_mean": statistics.mean(pre_services) if pre_services else 0,
        "pre_wait_mean": statistics.mean(pre_waits) if pre_waits else 0,
    }


def replications():
    rng = random.Random(SEED)
    rows = []
    running = []
    stable_streak = 0
    reference = None
    for rep in range(1, MAX_REPS + 1):
        # Three identical, independent single-server queues per salida.
        results = [simulate_cashier(rng) for _ in range(N_CAJA)]
        avg_service = statistics.mean(sum(x["service_means"][i] * x["type_counts"][i] for i in range(4)) / max(1, x["served"]) for x in results)
        avg_users = [statistics.mean(x["type_counts"][i] for x in results) for i in range(4)]
        row = {"replica": rep, "atencion_prom_min": avg_service, "atencion_con_transitorio_min": statistics.mean(x["pre_service_mean"] for x in results), "espera_con_transitorio_min": statistics.mean(x["pre_wait_mean"] for x in results), "espera_prom_min": statistics.mean(x["wait_mean"] for x in results),
               "sistema_prom_min": statistics.mean(x["system_mean"] for x in results), "utilizacion": statistics.mean(x["utilization"] for x in results),
               **{f"cajero_{j+1}_atencion_min": sum(x["service_means"][i] * x["type_counts"][i] for i in range(4)) / max(1, x["served"]) for j,x in enumerate(results)},
               **{f"usuarios_{TIPOS[i].lower().replace(' ', '_')}": avg_users[i] for i in range(4)}}
        rows.append(row)
        running.append(row["atencion_prom_min"])
        mean = statistics.mean(running)
        if rep >= MIN_REPS and reference is not None and abs(mean - reference) / max(abs(reference), 1e-9) < TOL:
            stable_streak += 1
        else:
            stable_streak = 0
        reference = mean
        if stable_streak >= STREAK_REQUIRED:
            break
    return rows


def simulate_shared_queue(cashiers, seed, horizon=100_000.0, warmup=500.0):
    """Common FCFS queue; same total demand as the three current cashier streams."""
    rng = random.Random(seed)
    lam = 3 / sum(p*m for p,m in zip(SHARES, INTERARRIVAL_MEANS))
    t = rng.expovariate(lam); departures=[]; queue=[]; waits=[]; served=0; busy_area=0.0; last=0.0
    while True:
        dtime=departures[0][0] if departures else math.inf
        if t <= dtime and t <= horizon:
            busy_area += len(departures)*(t-last); last=t
            typ=rng.choices(range(4),weights=SHARES,k=1)[0]
            if len(departures)<cashiers:
                st=t; heapq.heappush(departures,(st+rng.expovariate(1/SERVICE_MEANS[typ]),st,typ))
                if st>=warmup: waits.append(0); served+=1
            else: queue.append((t,typ))
            t += rng.expovariate(lam)
        elif dtime <= horizon:
            busy_area += len(departures)*(dtime-last); last=dtime
            _,st,typ=heapq.heappop(departures)
            if queue:
                at,ct=queue.pop(0); service_start=dtime
                heapq.heappush(departures,(service_start+rng.expovariate(1/SERVICE_MEANS[ct]),service_start,ct))
                if service_start>=warmup: waits.append(service_start-at); served+=1
        else:
            busy_area += len(departures)*(horizon-last); break
    return {"cajeros":cashiers,"espera_prom_min":statistics.mean(waits) if waits else 0,"utilizacion":busy_area/(horizon*cashiers),"atendidos":served}


def write_csv(name, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def font(size=17):
    for path in ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf"]:
        try: return ImageFont.truetype(path, size)
        except OSError: pass
    return ImageFont.load_default()


def axes(title, ylabel):
    im = Image.new("RGB", (1200, 650), "white"); d = ImageDraw.Draw(im)
    d.text((600, 35), title, fill="#162b3c", font=font(26), anchor="mm")
    d.line((120, 100, 120, 530), fill="#526575", width=2); d.line((120, 530, 1120, 530), fill="#526575", width=2)
    d.text((34, 300), ylabel, fill="#34495e", font=font(18), anchor="mm")
    return im, d


def main():
    rows = replications()
    write_csv("resultados_replicas.csv", rows)
    scenarios=[simulate_shared_queue(3,SEED+4000),simulate_shared_queue(4,SEED+5000)]
    with (OUT/"escenarios_fila_comun.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=list(scenarios[0]));w.writeheader();w.writerows(scenarios)
    keys = list(rows[0])
    with (OUT / "resumen.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["Metrica", "Promedio"])
        for key in keys[1:]: w.writerow([key, statistics.mean(x[key] for x in rows)])
    x = [r["replica"] for r in rows]
    y = [r["atencion_prom_min"] for r in rows]
    running = [statistics.mean(y[:i]) for i in range(1, len(y)+1)]
    im, d = axes("Convergencia del promedio de atención", "Minutos por usuario")
    ymax=max(y)*1.15 or 1
    for k in range(1,6):
        yy=530-k*80; d.line((120,yy,1120,yy), fill="#e3e9ee", width=1); d.text((105,yy), f"{ymax*k/5:.1f}", fill="#526575", font=font(14), anchor="rm")
    pts=[]
    for i,v in enumerate(running): pts.append((120+(i/max(1,len(running)-1))*1000,530-(v/ymax)*400))
    if len(pts)>1: d.line(pts, fill="#1f6f8b", width=4)
    # Every fifth replication is marked to keep the chart legible.
    for px,py in pts[::max(1,len(pts)//35)]: d.ellipse((px-3,py-3,px+3,py+3),fill="#e76f51")
    d.text((620,580), "Réplicas", fill="#34495e", font=font(18), anchor="mm"); im.save(OUT/"convergencia_replicas.png")
    # Antes/después: media acumulada completa y después del corte de calentamiento de cada cola.
    # Para gráfica comparativa se muestran 10 min iniciales frente al periodo medido.
    im,d=axes("Tiempo promedio de espera con y sin estado transitorio", "Minutos de espera")
    vals=[statistics.mean(r["espera_con_transitorio_min"] for r in rows),statistics.mean(r["espera_prom_min"] for r in rows)]; vmax=max(vals)*1.25 or 1
    for i,(label,val,color) in enumerate(zip(["Con transitorio","Sin transitorio"],vals,["#9aa8b8","#1f6f8b"])):
        x0=300+i*440; h=val/vmax*390; d.rectangle((x0,530-h,x0+200,530),fill=color); d.text((x0+100,530-h-25),f"{val:.2f}",fill="#162b3c",font=font(18),anchor="mm"); d.text((x0+100,555),label,fill="#34495e",font=font(17),anchor="mm")
    im.save(OUT/"antes_despues_transitorio.png")
    im,d=axes("Usuarios atendidos por tipo y cajero en una réplica típica", "Usuarios")
    vals=[statistics.mean(r[f"usuarios_{t.lower().replace(' ', '_')}"] for r in rows) for t in TIPOS]; vmax=max(vals)*1.2 or 1
    for i,(label,val,color) in enumerate(zip(TIPOS,vals,["#2a9d8f","#457b9d","#e9c46a","#e76f51"])):
        x0=220+i*220; h=val/vmax*390; d.rectangle((x0,530-h,x0+130,530),fill=color); d.text((x0+65,530-h-22),f"{val:.0f}",fill="#162b3c",font=font(17),anchor="mm"); d.text((x0+65,555),label,fill="#34495e",font=font(15),anchor="mm")
    im.save(OUT/"usuarios_por_tipo.png")
    # Compare the measured three separate lines with pooling the same demand.
    vals=[statistics.mean(r["espera_prom_min"] for r in rows)]+[s["espera_prom_min"] for s in scenarios]
    labels=["3 filas\nindependientes","3 cajeros\n+ fila común","4 cajeros\n+ fila común"]
    im,d=axes("Escenarios de espera con igual demanda total", "Minutos de espera"); vmax=max(vals)*1.2 or 1
    for i,(label,val,color) in enumerate(zip(labels,vals,["#9aa8b8","#2a9d8f","#1f6f8b"])):
        x0=190+i*300;h=val/vmax*390;d.rectangle((x0,530-h,x0+170,530),fill=color);d.text((x0+85,530-h-22),f"{val:.1f}",fill="#162b3c",font=font(18),anchor="mm");d.multiline_text((x0+85,555),label,fill="#34495e",font=font(15),anchor="ma",align="center")
    im.save(OUT/"comparacion_escenarios.png")
    print(f"Réplicas: {len(rows)}; archivos en {OUT}")

if __name__ == "__main__": main()
