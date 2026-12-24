# Conformidad Normativa

La información normativa del ISURLOG en un solo lugar: el fabricante, la declaración UE de conformidad, las bandas de frecuencia y la potencia máxima transmitida, la exposición a radiofrecuencia y cómo desechar el equipo y sus baterías. Para la información de ciberseguridad (actualizaciones de seguridad, notificación de vulnerabilidades), ver [Seguridad](security.md).

## Fabricante

| | |
| :--- | :--- |
| **Fabricante** | Isurki S.L. |
| **Dirección** | Gabiria 2, 1-P, 20305 Irun (Gipuzkoa), España |
| **Teléfono** | (+34) 943-635437 |
| **Correo electrónico** | tecnica@isurki.com |
| **Web** | [www.isurki.com](https://www.isurki.com) |

## Declaración UE de Conformidad

Por la presente, Isurki S.L. declara que el tipo de equipo radioeléctrico ISURLOG (modelos Isurlog, Isurlog-NB e Isurlog-LR) es conforme con la Directiva 2014/53/UE. El texto completo de la declaración UE de conformidad está disponible en la dirección de Internet siguiente: [https://docs.isurlog.isurki.com/es/regulatory-compliance/](https://docs.isurlog.isurki.com/es/regulatory-compliance/)

* **Descarga:** [Declaración UE de Conformidad — ISURLOG, revisión 3, 22 de diciembre de 2026 (PDF)](downloads/ISURLOG_EU_DoC.pdf)

| | |
| :--- | :--- |
| **Modelos** | Isurlog (Wi-Fi/BLE), Isurlog-NB (+ LTE-M/NB-IoT y GPS), Isurlog-LR (+ LoRaWAN) |
| **Versión de hardware** | v3.4 |
| **Versión de firmware** | v2.0.8 o posterior |
| **Unidades cubiertas** | Todas las unidades fabricadas con el firmware v2.0.8 o posterior, a partir del lote 7rzew |
| **Legislación de la Unión** | Directiva 2014/53/UE (equipos radioeléctricos), incluidos los requisitos de ciberseguridad del artículo 3, apartado 3, letras d) y e), aplicables en virtud del Reglamento Delegado (UE) 2022/30; Directiva 2011/65/UE (RoHS), modificada por la Directiva Delegada (UE) 2015/863 |
| **Evaluación de la conformidad** | Anexo II de la Directiva 2014/53/UE (Módulo A, control interno de la producción) |
| **Marcado** | CE, en la etiqueta exterior junto con el modelo, el número de serie y el nombre y la dirección del fabricante |

!!! warning "Condiciones de la conformidad"
    La conformidad del ISURLOG se ha evaluado tal como se describe en esta documentación, con las baterías y fuentes de alimentación especificadas por Isurki y las antenas indicadas en la declaración. Conectar sensores, cables y alimentación como se explica aquí forma parte de la instalación normal. Si se monta una antena distinta o se modifica el hardware, quien haga el cambio es responsable de que el equipo siga cumpliendo; una antena de mayor ganancia puede superar los límites legales de potencia.

    El firmware es de código abierto. El firmware compilado o modificado por terceros **no** está cubierto por la declaración de conformidad: quien lo modifica y comercializa el equipo asume las obligaciones del fabricante. Solo están cubiertas las versiones publicadas por Isurki en la [página de Releases de GitHub](https://github.com/isurki-tecnica/isurlog-firmware/releases).

## Bandas de Frecuencia y Potencia Máxima Transmitida

Todas las unidades llevan la radio del ESP32 (Wi-Fi y Bluetooth). Los modelos Isurlog-NB e Isurlog-LR añaden una radio más, fijada en fabricación; nunca se montan las dos a la vez (ver [Ficha Técnica](technical-specifications.md#conectividad)).

| Radio | Modelos | Banda de frecuencia | Potencia máxima transmitida |
| :--- | :--- | :--- | :--- |
| **Wi-Fi** 802.11 b/g/n | Todos | 2400–2483,5 MHz | 19,91 dBm PIRE |
| **Bluetooth** | Todos | 2400–2483,5 MHz | 11,23 dBm PIRE |
| **LTE Cat-M1 (LTE-M) y Cat-NB (NB-IoT)** | Isurlog-NB | Bandas LTE B1, B3, B8, B20, B28 | 23 dBm (clase de potencia 3); ≤ 28,2 dBm PIRE con la antena suministrada |
| **LoRaWAN** | Isurlog-LR | 863–870 MHz (EU868) | ≤ 14 dBm PRA (16,15 dBm PIRE) |

El Isurlog-NB lleva además un receptor GNSS (GPS L1, 1575,42 MHz). Solo recibe; no transmite. Está apagado por defecto y se usa únicamente para obtener la posición que se envía con la [alerta de vandalismo](reference-parameters.md#alarmas-por-vandalismo).

## Exposición a Radiofrecuencia

!!! warning "Distancia mínima"
    El ISURLOG debe instalarse de forma que quede una distancia mínima de **20 cm** entre las antenas y cualquier persona. El ISURLOG está pensado para instalación fija; no está previsto para llevarlo encima ni usarlo pegado al cuerpo.

## Desecho y Reciclaje

### El Equipo (RAEE)

El símbolo del contenedor de basura tachado en el producto o en su etiqueta indica que el ISURLOG es un aparato eléctrico y electrónico y que no debe desecharse con los residuos domésticos (Directiva 2012/19/UE sobre residuos de aparatos eléctricos y electrónicos, RAEE).

* Al final de su vida útil, el equipo debe llevarse a un punto de recogida autorizado de aparatos eléctricos y electrónicos, o devolverse a Isurki.
* **Retirar primero las baterías** (ver [4.3. Extracción e Inserción de Baterías](installation-commissioning.md#43-extraccion-e-insercion-de-baterias)) y desecharlas por separado, como se indica más abajo.
* Antes de entregar el equipo para su desecho o a un tercero, restaurar su configuración de fábrica (ver [Seguridad](security.md#retirada-y-cesion-del-equipo)).

### Baterías

Las pilas y baterías usadas deben gestionarse conforme al Reglamento (UE) 2023/1542 relativo a las pilas y baterías y sus residuos, y a la normativa nacional aplicable.

* No desechar las baterías con los residuos domésticos. Entregarlas en un punto de recogida selectiva autorizado o devolverlas a Isurki.
* ISURKI es miembro de European Recycling Platform (ERP), certificado de baterías n.º 4598.

Para las instrucciones de seguridad de las baterías, ver [4.1. Advertencias de Seguridad (Baterías de Litio)](installation-commissioning.md#41-advertencias-de-seguridad-baterias-de-litio).

## Documentación Técnica

La documentación técnica del ISURLOG (evaluación de seguridad, exposición a RF y CEM, evaluación de ciberseguridad, certificados de los módulos de radio y declaraciones de los proveedores) la conserva Isurki S.L. en la dirección indicada arriba y está a disposición de las autoridades de vigilancia del mercado si la solicitan.
