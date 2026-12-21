##3.1. Asignación y origen de datos

La mayoría de widgets sirven para representar datos o valores de diferentes formas. Esos datos se asignan en la pestaña de configuración y hay dos tipos:

| **Tipo** | **Cómo funciona** |
| --- | --- |
| **«Isurlog (sensor o variable virtual)»** | El dato viene de un ISURLOG del usuario. Se elije el ISURLOG y después el sensor o la variable virtual de la cual se quiera mostrar el valor. |
| **«Variable del SCADA»** | El dato es una variable creada por la programación del SCADA (nodo «exportar variable» de Node-RED). Solo valen las de tipo `Number` y `Boolean` (un `Boolean` vale 1 si es `true` y 0 si es `false`). |


##3.2. Configuración de widgets

La mayoría de los widgets comparten el mismo diálogo de configuración y la misma estructura de configuración. Aprenderlas una vez sirve para todos.

La configuración se abre con la rueda (o doble clic). El título es «Configurar widget: nombre del tipo» (o «Configurar elemento: ...» si el elemento no muestra ningún dato, como Texto, Imagen, Fecha y hora o Icono). No tiene pestañas: es un único formulario que se desplaza, con los campos agrupados en este orden, de arriba abajo (según el widget, algunos faltan):

1. Origen del dato, isurlog y sensor/variable.
2. Título, unidad y decimales.
3. Color y opciones de dibujo del widget.
4. Rango de la escala (mínimo y máximo).
5. Opciones propias del widget (casillas, selectores, iconos...).
6. Color de fondo de la tarjeta.
7. Ancho y alto.
8. Periodo (horas o días), número de filas.
9. «Considerar sin datos tras (minutos)».
10. Alarmas.

Abajo, «Cancelar» y «Aceptar». Si algo no es válido, una franja roja arriba explica qué falta.

![Configuración de widget](images/8-widget-configuration.png)


###3.2.1. Título, unidad y decimales

| **Campo** | **Qué hace** | **Valores / por defecto** |
| --- | --- | --- |
| **Título** | Texto pequeño sobre o junto al valor. En las tablas se llama «Título de la tabla (opcional)». En el gráfico circular, «Título (opcional)». | Hasta 60 caracteres. Se propone el nombre del sensor. |
| **Unidad** | Texto que sale junto al número (°C, %, bar...). Se oculta si el dato está desactualizado. | Hasta 12 caracteres. Vacío por defecto. |
| **Decimales** | Cuántos decimales se muestran. | De 0 a 4. Por defecto 1 (según el widget puede variar). |


###3.2.2. Rango y escala (mínimo y máximo)

Los widgets que dibujan una proporción («Reloj», «Barra», «Barra horizontal», «Anillo de progreso», «Termómetro» y los elementos de red) tienen «Mínimo de la escala» y «Máximo de la escala» (por defecto 0 y 100). El máximo tiene que ser mayor que el mínimo; si no, sale «El máximo tiene que ser mayor que el mínimo».

Un valor fuera de rango no rompe el dibujo: se queda en el extremo. El «Círculo con indicador» tiene su propia escala (ver su sección).


###3.2.3. Color y color de fondo

* Color: Es el color del dibujo del widget (el arco del reloj, el relleno de la barra, la línea de la gráfica, la franja del widget de valor...). Es un botón que enseña el color elegido y abre una ventanita con: el predeterminado (el color principal del tema) o un color personalizado para el widget.

* Color de fondo (tarjeta): Además, existe la opcion de personalizar el color del fondo del wifget con las mismas dos opciones: el color del tema, o un color personalizado para el widget seleccionado.

!!! tip "Consejo: Con un fondo propio, el texto y los bordes se adaptan solos para leerse bien: claros u oscuros según lo claro que sea el fondo."


###3.2.4. Iconos

Muchos widgets tienen la opcion de poner un icono «Icono» (un botón con el icono elegido que, al pulsarlo, abre una cuadrícula). La primera casilla, «Ø», es «Sin icono». Hay 67 iconos, agrupados de forma natural.


###3.2.5. «Datos antiguos»: «Considerar sin datos tras (minutos)»

Todos los widgets que muestran un último valor tienen este campo (por defecto 180 minutos, mínimo 1). Si el último dato lleva más de ese tiempo sin actualizarse, el widget pasa a modo «sin datos recientes»:

Los widgets del equipo (temperatura y humedad internas, batería) usan este mismo criterio con 180 minutos fijos, que no se pueden cambiar. Las gráficas y las tablas no lo usan.


###3.2.6. Alarmas por widget

Los widgets no definen sus alarmas: usan los límites de alarma reales del sensor o de la variable virtual (límite bajo y límite alto, cada uno con su activación), que se configuran en el propio sensor. Si el valor baja del límite bajo o sube del alto y esa alarma está activada, el estilo del widgets cambia para mostrar un estado de alarma. 


!!! note "Excepción: variables del SCADA: Una variable del SCADA no tiene alarmas propias, así que se definen a mano en el widget: «Alarma si baja de» y «Alarma si sube de». Cada una es opcional (la que dejes vacía no se vigila); si pones las dos, la baja tiene que ser menor que la alta."


###3.2.8. Opciones propias de cada widget

Además de los campos mencionados hasta ahora, muchos widgets tienen opciones propias: casillas, selectores, números, textos, colores e iconos. Aparecen en el diálogo, en el bloque de opciones, justo antes del color de fondo y el tamaño. Reglas útiles:

* Cada opción lleva su valor de partida (el «por defecto» de las tablas de abajo).
* Algunas solo aparecen cuando tienen sentido: por ejemplo, «Color del icono» solo si has elegido icono, o «Mostrar los segundos» solo si el formato muestra la hora.
* Si un número queda fuera de su rango, el diálogo no te deja aceptar: «Opción: tiene que ser un número entre X y Y».
* Se guardan con el widget, y el servidor las comprueba también al guardar.

