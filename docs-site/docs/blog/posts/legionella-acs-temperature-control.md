---
date: 2026-12-15
authors:
  - isurki
# categories:
#   - Applications
comments: true
---

# Catching Legionella Risk Before It Becomes a Case: Hot-Water Temperature Control with a Single ISURLOG

<!--
  ESQUELETO DEL POST (borrador). Quitar `draft: true` para publicarlo.
  Título provisional (hay alternativas pendientes de elegir). Estructura calcada de ntn-nrf9151-satellite-iot.md.
  Los [TODO] son datos o texto pendientes.
  Redacción: "ayuda a / aporta evidencia", nunca "evita la legionela" ni "garantiza el cumplimiento".
  Cifras y normativa (límites de temperatura, frecuencia de controles): solo con la fuente enlazada y el texto delante.
-->

![Cover: the pilot installation, with the flow and temperature sensor on a hot-water pipe, the Isurnode with the Hunter valves, the ISURLOG in the false ceiling and the temperature chart](../images/legionella/portada.webp){width="700"}

## Why

Every hot-water system in a hotel, a hospital, a care home or an apartment block makes the same quiet promise: the water stays hot enough, everywhere, all the time. Legionella only needs that promise to slip a little. It grows best between roughly 25 and 45 °C, and can already grow at 20 °C ([CDC](https://www.cdc.gov/control-legionella/php/toolkit/potable-water-systems-module.html)) — so one branch of a recirculation loop sagging a few degrees below where it should be is, for the bacteria, a place to settle in. Nobody opens a tap and feels it.

<!-- more -->

It is not a rare edge case. In 2024, 29 EU/EEA countries reported **15,362 cases** of Legionnaires' disease — **3.4 per 100,000 people** — and **9%** of the 12,041 cases with a known outcome were fatal ([ECDC Annual Epidemiological Report 2024](https://www.ecdc.europa.eu/en/publications-data/legionnaires-disease-annual-epidemiological-report-2024)). Spain reported 2,164 cases (4.5 per 100,000).

Spanish regulation turns the temperature side into concrete numbers. [Real Decreto 487/2022](https://www.boe.es/buscar/act.php?id=BOE-A-2022-10297) asks for **above 50 °C** at every terminal point and in the return line, **daily** temperature controls at the accumulators and the return circuit, **monthly** controls on a rotating sample of taps, and records kept for at least five years, preferably in electronic form. It does not require continuous measurement, but it notes that temperature can preferably be read automatically and continuously (Annex V, Table 3).

Here is the gap. A daily reading shows one moment, in the places someone happened to check. In a field study at a 29-loop hotel ([van der Schee & Scheffer, CIB W062 Symposium 2018](https://www.irbnet.de/daten/iconda/CIB_DC32030.pdf)), the end of a monitored loop dropped to 39 °C in the afternoon and nobody noticed. And the device that is supposed to keep the return hot is often a mechanical thermostatic valve, set by hand with a knob and a coarse scale: the valve examined in that study states a tolerance of **± 2 K**, in 2 °C steps, so a valve set to 50 °C may sit at 48 °C and still be within its tolerance (that arithmetic is ours; other valves differ). In the same study, a loop with a thermostatic valve behaved almost exactly like one with a plain static valve. It is a single case study, not extensive research.

What this calls for is not one more thermometer on the wall. It is to measure the return continuously, where the water actually moves; to act on it when it drifts, instead of waiting for the next round; and to keep a timestamped record that can be shown to an inspector. A single ISURLOG, reporting over LoRaWAN, can do it. This post presents a pilot of exactly that on a hot-water ring in a hospital: what is installed, how it works, what it costs and what the data looks like.

| | Manual rounds | ISURLOG |
| :--- | :--- | :--- |
| **Frequency of measurement** | Daily at accumulators and return; monthly on a rotating sample of taps (RD 487/2022, Annex IV) | Every measurement cycle — every 5 minutes in the pilot (configurable) |
| **Time to notice a deviation** | Until the next round | At the next transmission — every 5 minutes in the pilot |
| **Correcting a deviation** | A person turns the knob of a mechanical valve, once they notice | The valve opens on its own when the return temperature falls below 50 °C |
| **Record and evidence** | Paper or electronic log, kept at least five years | Timestamped readings stored in IsurDASH |
| **Cost and workload** | Staff time on every round, at every point, by hand | A one-off installation; after that, the readings arrive on their own |

## The solution at a glance

![Diagram of a hot-water branch with the ISURLOG, the Isurnode, the flow and temperature sensors and the valve](../images/legionella/ring-diagram.png){width="800"}

*Hot water rises through the building and goes round each floor or branch in a loop (the horizontal U). The valve sits at the end of the branch, before the return to the plant.*

The installation is small and sits on a single point of the return:

* An **Autosen AS008** flow meter measures the **flow** and the **temperature** of the water inside the return pipe. A second AS008 on the supply is optional: it only reports, it does not act on anything.
* A **Hunter ICV-101-G** valve with a latching solenoid sits on the return, **in the place of the thermostatic valve**.
* An **ISURLOG** datalogger reads the sensors and reports over LoRaWAN, and an **Isurnode** expansion module drives the valve.

The control is a single rule: **if the return temperature falls below 50 °C, the valve opens**, the water circulates through the whole branch, and the hot water brings the temperature back up. When the return is back above the threshold, the valve closes. The threshold is configured by the user, from **IsurDASH**, the platform used to configure and visualize ISURLOG devices. No custom firmware is needed.

Two more things come with it. If a temperature leaves its range, an **alarm** reaches a person by email, Telegram or SMS (in the pilot, below 45 °C or above 55 °C). And every reading and every valve state is stored with its timestamp. A latching solenoid only needs a short pulse to open or close and then draws no power, which is what makes it possible to drive it from a datalogger that may run on batteries.

## What you'll need

| Item | From Isurki | Bring your own |
| :--- | :--- | :--- |
| **ISURLOG datalogger** — LoRaWAN version (868 MHz, antenna included), with 4× 4–20 mA analog inputs | **€330** | *No alternative — this is the core hardware* |
| **Isurnode expansion module** — talks to the ISURLOG over Modbus RTU, 4 outputs for latching solenoids | **€99** | *No alternative — this is the core hardware* |
| **Autosen AS008 vortex flow meter** (on the return) — two 4–20 mA outputs: flow 3.5–50 l/min and temperature −25 to 125 °C | **€146** | [Autosen AS008](https://autosen.com/es/Sensores-de-proceso/Sensores-de-flujo-y-caudalimetros/Caudalimetro-Vortex-G3-4A-AS008) — **€87.90** |
| **Autosen AS008** (on the supply) *(optional)* — flow and temperature on the supply side, for information only | **€146** | [Autosen AS008](https://autosen.com/es/Sensores-de-proceso/Sensores-de-flujo-y-caudalimetros/Caudalimetro-Vortex-G3-4A-AS008) — **€87.90** |
| **Hunter ICV-101-G valve (1" BSP) with latching DC solenoid** | **€199** | [Hunter ICV](https://www.hunterriego.com/ICV) |
| **5 V / 1 A wall power adapter** *(optional)* — powers the ISURLOG through its USB-C port, which is what allows Class C | **€20** | [Example adapter](https://www.amazon.es/dp/B01J2G52O6?ref=fed_asin_title&th=1) |
| **USB-A to Micro-USB cable** *(optional)* — only needed to power the ISURLOG through the **PIN** terminals instead of USB-C | **€10** | [Amazon Basics USB-A 2.0 to Micro-USB, 3 m](https://www.amazon.es/dp/B071S5NTDR?ref=fed_asin_title&th=1) |
| **LoRaWAN network** — gateway and network server | — | The pilot uses the hospital's own LoRaWAN network: two RAK gateways and its own ChirpStack server. If you do not have a network, see [5. LoRaWAN with a Self-Hosted ChirpStack Server](https://docs.isurlog.isurki.com/chirpstack-integration/). |
| **Enclosure** — 3D-printed enclosure (PETG, IP67) and pole mount | **€53** (€35 + €18) | Print it yourself: the files are on [MakerWorld](https://makerworld.com/en/models/3392577-isurlog-enclosure-iot-datalogger-ip66-box), see [Print it yourself](https://docs.isurlog.isurki.com/enclosure/#25-print-it-yourself) |

**Total hardware cost:** **€827** *(excl. VAT)* without the optional supply meter, or **€973** with it, buying everything from Isurki and without the optional power items. All "From Isurki" prices are in EUR and exclude VAT. For the full accessory catalog, see [Parts and Accessories](https://docs.isurlog.isurki.com/parts-and-accessories/).

## Installing it

![The ISURLOG and the Isurnode, in their enclosures, installed in the ceiling void next to the pipes, with the sensor and valve cables labelled](../images/legionella/isurlog-isurnode-installed-ceiling-void.jpg){width="700"}

*The pilot installation: the ISURLOG and the Isurnode in the ceiling void, close to the pipes.*

The supply and the return of a branch run side by side, so everything fits in one spot. In four steps:

1. **Fit the flow meter and the valve in line on the return pipe.** In the pilot the pipes run above a false ceiling, so the working space is tight.
2. **Mount the ISURLOG and the Isurnode nearby** and power them from a 5 V charger plugged into a mains socket.
3. **Wire them.** The AS008 goes to the analog inputs of the ISURLOG, the Isurnode takes its power and its Modbus communication from the ISURLOG over four wires, and the valve goes to Isurnode output 0 (next section).
4. **Configure them in IsurDASH:** the scale and the alarms of each sensor, and one activation condition on the valve: return temperature below 50 °C (next section).

![An Autosen AS008 flow meter installed in line on a hot-water pipe, between two brass compression unions, with its cable running down from the connector](../images/legionella/autosen-as008-installed-on-pipe.jpg){width="700"}

*An AS008 installed in line on one of the pipes. The pipes run through the ceiling void, so the working space is tight.*


## Wiring the sensor, the Isurnode and the valve

![The complete installation connected on the bench: the ISURLOG, the AS008 flow meter, the Isurnode and the solenoid of the valve](../images/legionella/installation-complete-on-bench.jpg){width="600"}

*The complete installation, connected on the bench: the ISURLOG (bottom right), the AS008 flow meter, the Isurnode (top left) and the solenoid of the valve.*

### The flow meter to the ISURLOG

Each AS008 has two 4–20 mA outputs, one for the flow and one for the temperature. The ISURLOG powers the sensors (the AS008 accepts 10–33 V DC), so they are wired as passive sensors: the supply goes to **VDC** and each output goes to its **AINx** terminal ([1.1 Analog Inputs](https://docs.isurlog.isurki.com/sensor-connections/#11-analog-inputs-4-20ma)). The AS008 has a 4-pin M12 connector, and only three of its pins are used. According to the manufacturer's connection diagram:

| M12 pin | Wire | AS008 signal | ISURLOG terminal (supply meter) | ISURLOG terminal (return meter) |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Brown | Supply, 10–33 V DC (+) | VDC | VDC |
| 2 | White | Temperature output, 4–20 mA | AIN0 | AIN2 |
| 4 | Black | Flow output, 4–20 mA | AIN1 | AIN3 |

![Inside the ISURLOG: the AS008 cable on the VDC and analog input terminals, and the Isurnode cable with the power and the Modbus A and B wires](../images/legionella/isurlog-wiring-as008-and-isurnode.jpg){width="600"}

*Inside the ISURLOG: the sensor cable (black) on the analog terminals, and the cable to the Isurnode (grey), with its power wires and its Modbus A and B wires.*

### The Isurnode to the ISURLOG

The Isurnode takes both its power and its communication from the ISURLOG, over a short cable with four wires:

| ISURLOG terminal | Isurnode terminal | Purpose |
| :--- | :--- | :--- |
| VDC | PIN **+** | Power |
| GND | PIN **−** | Power |
| A | A | Modbus RTU (RS485) |
| B | B | Modbus RTU (RS485) |

The Isurnode accepts 3 to 17 V on its **PIN** input, but it cannot step the voltage up: it passes on the supply it receives from the ISURLOG, so the same voltage reaches the solenoid. Since the ISURLOG's **VDC** output can be set to 9, 12, 18 or 24 V ([Sensor Supply Voltage](https://docs.isurlog.isurki.com/reference-parameters/), ISURLOG v3.0 and later), and the AS008 needs at least 10 V, **12 V** is the only setting that suits the flow meters and the Isurnode at the same time. The ISURLOG already has a 120 Ω termination resistor built in; the Isurnode has its own, enabled with a jumper, and it is enabled in the pilot, since the Isurnode is the last device on the bus ([1.3 Modbus Input](https://docs.isurlog.isurki.com/sensor-connections/#13-modbus-input-rs485)).

The solenoid of the valve has two leads, red and black, and goes to Isurnode output **0**: the red lead to **EV0+** and the black lead to **EV0−**.

![Inside the Isurnode: the power wires on the PIN terminal, the Modbus A and B wires, and the solenoid of the valve on the EV0 terminals](../images/legionella/isurnode-wiring-one-valve-ev0.jpg){width="600"}

*Inside the Isurnode: power on the PIN terminal (bottom left), communication on the MODBUS terminal block, and the valve on the EV0 terminals (top left, blue ferrules).*

Keep the polarity: a latching solenoid is switched by the direction of a short pulse, so swapped leads would invert open and closed. Once everything is wired, it is worth checking the valve once from IsurDASH with **Force state** before leaving it in automatic mode.

## Configuring the sensors in IsurDASH

In the device's configuration page, the analog inputs are set up one by one. Each AS008 uses two inputs — temperature and flow — so the supply meter (optional) and the return meter take all four of the ISURLOG's 4–20 mA inputs: **0 and 1 for the supply pipe, 2 and 3 for the return**.

The supply temperature goes on analog input **0**:

![IsurDASH sensor configuration for analog input 0, described as "Temperatura ida", in °C, with zero at −25 and full scale at 125](../images/legionella/isurdash-analog-0-supply-temperature.png){width="700"}

*Analog input 0 — the supply temperature from the AS008, scaled from −25 to 125 °C.*

and the supply flow on input **1**:

![IsurDASH sensor configuration for analog input 1, described as "Caudal ida", in l/min, with zero at 0 and full scale at 50](../images/legionella/isurdash-analog-1-supply-flow.png){width="700"}

*Analog input 1 — the supply flow from the same AS008, scaled from 0 to 50 l/min.*

The return pipe's AS008 is configured the same way: temperature on input **2** and flow on input **3**.

![IsurDASH sensor configuration for analog input 2, described as "Temperatura retorno", in °C, with zero at −25 and full scale at 125](../images/legionella/isurdash-analog-2-return-temperature.png){width="700"}

*Analog input 2 — the return temperature.*

![IsurDASH sensor configuration for analog input 3, described as "Caudal retorno", in l/min, with zero at 0 and full scale at 50](../images/legionella/isurdash-analog-3-return-flow.png){width="700"}

*Analog input 3 — the return flow.*

For each input, IsurDASH asks for the same few things ([Analog Sensor parameters](https://docs.isurlog.isurki.com/reference-parameters/)): the input number (0–3), a description, the units, the engineering value that corresponds to **4 mA** ("Zero") and to **20 mA** ("Full Scale"), and optional low and high alarms. For the AS008 the scaling comes from the sensor's own ranges:

| Input | Signal | Units | Zero (4 mA) | Full Scale (20 mA) |
| :--- | :--- | :--- | :--- | :--- |
| 0 | Supply temperature | °C | −25 | 125 |
| 1 | Supply flow | l/min | 0 | 50 |
| 2 | Return temperature | °C | −25 | 125 |
| 3 | Return flow | l/min | 0 | 50 |

The pre-acquisition time is set to 2000 ms on all four: the ISURLOG powers the sensor and waits two seconds before taking the reading, so the AS008 has time to settle.

**Alarms.** Every input also has a low and a high threshold. When an alarm is enabled and a reading goes out of range, the platform records it and sends a notification by **email, Telegram or SMS**. The temperature alarms are the Legionella side of the job: they say that the supply or the return has left the band it should be in. The flow alarms are a second use of the very same hardware — an unusually high flow in a hot-water ring is a sign of a **leak or a burst pipe** — so the sensor that watches the temperature also watches for water loss.

By default an alarm reaches the platform with the next scheduled transmission. Enabling the "alarm condition" options on an input makes the ISURLOG transmit immediately when that threshold is crossed, with the sending mode set to *Conditional* ([details](https://docs.isurlog.isurki.com/reference-parameters/)).

In the pilot, the temperature alarms are set at **45 °C** (low) and **55 °C** (high) on both pipes, and the flow alarms at **30 l/min** (high) on both. There are no low-flow alarms, since zero flow is normal when nobody is drawing water. The "alarm condition" options are left off: the ISURLOG measures and transmits every **5 minutes**, so an alarm reaches the platform with the next transmission, within about one cycle.

### The valve and its single condition

With the sensors in, the valve comes next. The Isurnode's outputs are configured from their own section of the same page, **Sensores Isurnode** (*Isurnode sensors*), where the valve is an **On/Off solenoid valve**, on output **0**:

![IsurDASH Isurnode on/off solenoid valve configuration for output 0, described as "Válvula retorno", with one activation condition: low activation threshold 50, enabled, and high threshold disabled](../images/legionella/isurdash-valve-output-0-return-valve.png){width="700"}

*Isurnode output 0 — the return valve ("Válvula retorno"), with its activation condition: low threshold 50, high threshold disabled.*

Each output asks for its number, a description and a logical operator, plus a list of **activation conditions**: the rules that tell the valve when to act, built on the readings configured above. An output accepts up to two conditions. This control needs **one**: the return temperature (analog input 2) with a **low activation threshold of 50 °C** and the high threshold disabled. With a single condition, the logical operator makes no difference. The valve is *active* — state **1**, open — whenever the return temperature is below 50 °C, and closes again above it.

The condition is evaluated on every measurement cycle — every **5 minutes** in the pilot, a period that is also configurable from IsurDASH — and the valve only receives a pulse when its state has to change. Being a latching valve, it then holds that position with no power at all. The activation threshold and the alarms work as a pair: the valve acts at **50 °C**, and the temperature alarm only fires at **45 °C**. If the valve does its job, the temperature recovers and nothing sounds; if it keeps falling anyway, the alarm notifies a person. The state of the valve, like every reading, is visible in the device's **Visualización** tab.

## Results

The charts cover one week of the pilot with the valve on the return, from **30 November 2026 at 23:05 to 7 December at 23:00**: one reading every 5 minutes. The dotted lines mark the thresholds: the 50 °C control threshold and the 45 °C and 55 °C alarms. These are **real readings from the pilot**. The charts are labelled in Spanish: *Ida* is the supply, *Retorno* the return, *abierta* / *cerrada* open / closed. The values quoted in the text are read from the charts and rounded.

![Supply and return temperature over the week: the return stays in a narrow band around 50 °C, and the supply between about 51.5 and 54 °C](../images/legionella/results-supply-vs-return.png){width="700"}

*Supply (red) and return (purple), with the 45 °C and 55 °C alarm lines and the 50 °C control line.*

The return stays in a narrow band around the 50 °C threshold, between roughly 49.4 and 52 °C, and never gets close to the 45 °C alarm. The supply, which does not decide anything, is warmer, between about 51.5 and 54 °C, with the same daily rhythm every day: warmer by day, cooler at night.

![State of the return valve over the week: the valve opens and closes almost continuously](../images/legionella/results-valve.png){width="700"}

*State of the return valve.*

The valve opens and closes almost continuously: every time the return crosses 50 °C the condition changes, so the panel looks solid. That switching is what keeps the return around the threshold.

## Limitations

This is a pilot, not a finished product, so it is worth being upfront about the real gaps.

* **Monitoring is not the same as guaranteeing.** Temperature is only an indicator: the absence of Legionella can only be confirmed by laboratory analysis. This system provides information and helps to keep the water temperature under control, but it does not replace the maintenance and control plan, or the legal responsibility of whoever runs the installation.
* **Limited evidence.** The results come from one branch of one ring, and cover a short period.
* **One reading every five minutes.** A shorter event, such as a brief temperature dip or a short leak, can fall between two readings.
* **Thermal disinfection has not been tested.** How the system behaves with water at 70 °C has not been evaluated, and the high temperature alarm would go off.

## Bonus track: the same data as a record and as a leak alert

**A record that can be shown to an inspector.** RD 487/2022 asks for daily temperature checks and for the records to be kept for at least five years, preferably in electronic form. In the pilot, every 5-minute reading and the state of the valve is stored as a timestamped series that can be retrieved fully decoded through the [InfluxDB API](https://docs.isurlog.isurki.com/historical-data-influxdb/). It is documentation that helps show how the ring actually behaved; it does not replace the maintenance plan or the laboratory analysis.

**A leak alert.** A flow alarm is configured with a high threshold of 30 l/min, and it is notified by email, Telegram or SMS like the temperature alarms. In the week shown above, on 4 December at around 03:10, the pilot recorded a single reading of about 41 l/min on the supply and about 38 l/min on the return, far above the usual peaks of up to about 25 l/min. With one reading every five minutes it is not possible to say what caused it: a flush, cleaning work or a leak. It is the kind of event those alarms exist for: it gets flagged, and someone can go and check.

<!--
  FUENTES Y VERIFICACIÓN (qué se leyó directamente y dónde):
  - ECDC AER 2024 (PDF leído): 15 362 casos / 29 países / 3,4 por 100 000 (2023: 3,2; 2020: 8 432 casos, 1,9); 1 117 de 12 041 con desenlace conocido = 9 %;
    España 2 164 casos, 4,5 por 100 000; FR+DE+IT+ES = 71 % con ~50 % de la población; fuente hallada en 5 de 31 brotes; "important cause of preventable morbidity and mortality in Europe".
  - BOE RD 487/2022 consolidado (PDF leído): Anexo III I.A.7.f ("por encima de 50 ºC ... utilizando un equilibrado por temperatura"; 70 ºC); Anexo IV B.2 (control diario en depósitos finales ≥60 ºC y retorno ≥50 ºC; mensual en grifos, muestra rotatoria);
    art. 8 (registros preferentemente informáticos, conservar ≥5 años); Anexo V Tabla 3 nota (2) ("preferentemente con lectura automática en continuo"). No exige medida continua.
    Pendiente: confirmar que el texto consolidado vigente incluye el RD 614/2024 en esos apartados.
    Ambigüedad: la frase de Anexo IV B.2 sugiere control diario también en el circuito de retorno, pero el texto no lo separa de forma explícita.
  - van der Schee & Scheffer, CIB W062 2018 (PDF leído): ±2 K, escala de 2 °C con ranuras de 1 °C, 60,87 °C "quite a challenge", hotel de 29 bucles, 39 °C (−23 °C) a las 14:00, muestreo < 100 kve/l (= CFU/L), conclusiones. Es un caso de estudio (lo dicen los autores) y de un solo modelo de válvula.
  - Caleffi ficha 01325, series 1161/1162 (PDF leído): 35–60 °C (DN15–20), calibración de fábrica 52 °C, "al bloquear la regulación se pierde la referencia de las temperaturas en el mando", termómetro cód. 116010 y vaina Ø10 mm; no declara tolerancia de temperatura (solo Kv mín ±20 %).
  - CDC (resultado de búsqueda, NO leída la página completa): crece mejor 25–45 °C, puede crecer desde 20 °C; almacenar >60 °C y recircular >49 °C.
  NO ENCONTRADO: ningún estudio independiente a gran escala que cuantifique deriva o desajuste de válvulas termostáticas de retorno. Lo de la cal y la deriva no se ha podido sostener con fuente; no se afirma en el texto.
-->

## Want to Run a Pilot?

If you look after a hot-water ring — in a hospital, a care home, a hotel or a large building — and you would like to see how this works on your own installation, we'd like to propose an evaluation program: **one year of testing, free of charge, with the complete installation included**. It is limited to **one unit per client**.

**What Isurki provides:**

* **The complete installation, for one year, at no cost** — everything needed to control one hot-water branch: an ISURLOG datalogger, an Isurnode valve-control module, one or two flow and temperature sensors and the valve with its solenoid.
* **IsurDASH access** — configuration of the sensors, the valves and their conditions, plus the alarms (email, Telegram or SMS) and the data history, for the whole evaluation.
* **Technical support** — help to set up the sensors, valves and activation conditions as described in this post.

**What you provide:**

* **A real installation** — a hot-water ring or branch where the equipment can be installed and where temperature control genuinely matters.
* **The plumbing work** — fitting the flow meters and the valves in line on the pipes, done by your maintenance team or your installer.
* **Connectivity** — either a LoRaWAN network that reaches the installation, with your own gateways (Isurki can supply them if you need them), or, with the NB-IoT version of the ISURLOG, no network of your own is needed, and the NB-IoT data contract can be supplied by Isurki or by you. The rest of the installation is the same in both cases.
* **Continuity and maintenance** — keeping the system powered and running for the whole year, and looking after the sensors and valves.

**Program terms:**

1. **One unit per client** — the program is limited to a single installation for each client.
2. **Deployment** — commit to installing and activating the equipment within a reasonable time after receiving it.
3. **Operation** — keep the system active and perform preventive maintenance on the datalogger, the sensors and the valves throughout the year.
4. **After the year, you decide** — you can keep the installation by paying its full cost, or return the equipment.
5. **Technical fit** — the installation must be a hot-water circuit with recirculation, with accessible points to measure the temperature and the flow of the supply and the return.
6. **Monitoring, not compliance** — the system provides information and helps to keep the temperature under control. It does not replace your Legionella control plan, your maintenance, laboratory analysis or legal responsibilities.
7. **Results** — Isurki may share the results of the evaluation in anonymized form. We will ask for your permission before doing so.

Interested? [Reply to us](mailto:tecnica@isurki.com?subject=ISURLOG%20Legionella%20-%20Pilot%20Program) and we'll follow up to coordinate the details.
