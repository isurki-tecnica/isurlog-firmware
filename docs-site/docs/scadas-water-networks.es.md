##5.1. Esquemas de red de agua

La pestaña «Red de agua» de la paleta (junto a «Widgets») contiene los elementos para dibujar el esquema de una red hidráulica: de dónde sale el agua, por dónde va, dónde se almacena, cómo se trata y dónde se consume. Los elementos se unen con tuberías que se dibujan arrastrando entre puertos y que pueden animarse según un dato.


###5.1.1. Funcionamiento de los elementos de red

* Los elementos de red se arrastran al lienzo como cualquier widget (o clic suelto para colocarlos en el centro). Se dibujan sin tarjeta (sin fondo ni borde) para que las tuberías entren en ellos.
* Cada elemento tiene puertos: puntos de su borde donde se conectan las tuberías. En modo edición se ven como círculos pequeños semitransparentes.
* Se enlazan a datos como cualquier widget (isurlog + sensor o variable virtual, o variable del SCADA), pero el enlace es opcional: sin dato, el elemento es solo un dibujo.
* Algunos tienen la opción «Solo ilustrativo».
* Todos usan la alarma del dato: la señal la da el propio dibujo (contorno o valor en rojo), no el borde de una tarjeta. En el depósito, el punto de medición, la planta y el consumo parpadea el contorno; en bomba, compuerta, presa y vertido el dibujo se pone rojo y, si se muestra el valor, es el texto el que parpadea; en la válvula solo se pone rojo el dibujo (sin parpadeo) y en el origen solo parpadea el texto del valor.
* Los elementos de red y las tuberías no tienen diseño para móvil: un esquema no se entiende troceado.
* Algunos elementos conservan la proporción al redimensionarse: bomba, válvula, nudo, final de tubería yconsumo.

**Opciones de los elementos con datos** (todos menos Nudo y Final de tubería):

| **Opción** | **Qué hace** | **Valores / por defecto** |
| --- | --- | --- |
| **«Origen del dato»** | De dónde viene el dato: «Isurlog (sensor o variable virtual)» o «Variable del SCADA». | «Isurlog». |
| **«Isurlog» y «Sensor o variable virtual»** (o «Variable del SCADA») | Qué dato enlazas. Opcional, pero si eliges un ISURLOG hay que elegir también la variable («Elige también la variable (o quita la isurlog para dejarlo sin datos de momento)»). | Sin enlace. |
| **«Modelo»** | Variante del dibujo (ver cada elemento). | La primera de la lista. |
| **«Título»** | Nombre bajo o sobre el dibujo. | Hasta 60 caracteres. |
| **«Unidad» / «Decimales»** | Cómo se muestra el valor. | Unidad hasta 12 caracteres; decimales de 0 a 4. |
| **«Color»** | Color del agua o del dibujo (solo donde se dibuja agua). «Bomba» y «Válvula» no tienen este selector. | «Azul agua». |
| **«Mínimo de la escala» / «Máximo de la escala»** | Solo en «Depósito», «Compuerta» y «Presa»: valores que corresponden a vacío/cerrado y lleno/abierto. | 0 y 100. El máximo debe ser mayor que el mínimo. |
| **«Mostrar el valor o el estado»** | Muestra u oculta el texto con el valor o el estado. En la «Válvula» la casilla aparece pero no tiene efecto (solo se dibuja el título). | Marcada. |
| **«Considerar sin datos tras (minutos)»** | Pasado este tiempo sin dato nuevo, el dibujo se pone en gris y el valor en «—». | 180. |
| **«Alarmas»** | Texto informativo; ver abajo. | — |
| **«Ancho» / «Alto»** | Tamaño. | Según el elemento. |

**Alarmas:**

Con un dato de isurlog, el elemento usa las alarmas reales del sensor (límites bajo y alto, activados en el propio sensor). Con una variable del SCADA (que no tiene alarmas propias) aparecen dos campos: «Alarma si baja de» y «Alarma si sube de» (cada uno opcional; el bajo debe ser menor que el alto). Cuando el dato sale de los límites, el dibujo y el valor parpadean en rojo. Sin datos recientes no hay alarma.
