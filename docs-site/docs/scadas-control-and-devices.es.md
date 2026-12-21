##4.1. Control programable

Un control programable es un elemento que el usuario puede programar en el SCADA: pulsar un botón, mover un interruptor, arrastrar un slider, elegir una opción de una lista o escribir un valor, conectandolo con la programacion Node-RED que hay detras. 

* El control, por sí solo, no hace nada en ningún equipo. Lo único que hace es avisar al flujo de Node-RED de ese SCADA de que alguien lo ha usado y con qué valor.
* Lo que ocurre después se decide usando el control programable como desencadenante de un flujo o usando el valor que devuelve (botón «Programación» del editor): enviar una orden a una electroválvula, cambiar un parámetro, escribir una variable, mandar una alerta...
* El widget solo se ocupa de cómo se ve y cómo se usa: texto, icono, color, rango, opciones, confirmación.

Hay cinco tipos de controles, cada uno con su propio icono en el grupo «Control» de la paleta (pestaña «Widgets»):

| **Widget** | **Qué muestra** | **Valor que recibe el flujo** |
| --- | --- | --- |
| **«Botón programable»** | Un botón grande con icono y texto. | Siempre `1` (número). |
| **«Interruptor programable»** | Texto con un interruptor ON/OFF. | `1` al encender, `0` al apagar. |
| **«Slider programable»** | Barra deslizante con flechas, valor y botones ✔ / ✖. | El número elegido (entre el mínimo y el máximo). |
| **«Selectbox programable»** | Lista desplegable de opciones. | El valor de la opción elegida (número o texto). |
| **«Input programable»** | Caja de texto o de número. | Lo escrito (número o texto). |


###4.1.1. Conexión con Node-RED

Cada SCADA tiene la posibilidad de poner en ejecucion un Node-RED por detras enlazando elementos y datos, entre ellos, los controles programables. Asi es como un control programable importado en Node-RED funciona y comunica con el SCADA:

1. El usuario usa el control en el SCADA.
2. IsurDash comprueba el valor contra la configuración guardada del control (rango, opciones, longitud...).
3. IsurDash avisa al Node-RED de ese SCADA.
4. En el flujo de Node-RED, el nodo «control» (grupo de nodos de IsurDash) recibe el aviso y lanza un mensaje al resto del flujo.
5. IsurDash guarda el último valor (en interruptor, slider, selectbox e input) para que el control lo muestre.

###4.1.2. Añadir y configurar un control

Para usar un control programable y hacer que funcione con Node-RED se deben seguir estos pasos:

1. En el editor, arrastra el control desde el grupo «Control» de la paleta hasta el lienzo (o haz un clic suelto en su icono para colocarlo en el centro).
2. Selecciona el control y pulsa la rueda «Configurar» (o haz doble clic sobre él).
3. Se abre el diálogo «Configurar widget: ...». Arriba verás un aviso azul: «Este control se programa en la ventana Programación del SCADA (Node-RED), con el nodo «control». Aquí solo se configura cómo se ve.»
4. Rellena las opciones (tablas de abajo) y pulsa «Aceptar».
5. Guarda el SCADA. Un control recién añadido no se puede usar hasta que el SCADA se haya guardado (verás «Guarda el SCADA para poder usarlo»), porque el servidor busca el control por su identificador guardado.
6. Abre «Programación» y conecta el nodo «control» (ver capítulo 7 (Programar con Node-RED)).


##4.2. Electroválvulas

Los widgets de electroválvulas son widgets que sí actúan directamente sobre el equipo (la Isurlog), específicamente sobre una electroválvula configurada en una Isurnode, sin pasar por Node-RED. Hay tres controles de electrovalvulas diferentes:


| **Widget** | **Qué hace** |
| --- | --- |
| **«Estado de electroválvula»** | Solo muestra si una electroválvula on/off está en ON u OFF. |
| **«Forzar electroválvula»** | Muestra el estado y permite forzar la electroválvula a ON u OFF. |
| **«Parámetro de electroválvula proporcional»** | Slider que cambia la consigna, la tolerancia o el tiempo de activación de una electroválvula proporcional. |

!!! note "NOTA. «Forzar electroválvula» y los dos sliders de parámetros modifican equipos reales. Un valor mal elegido puede abrir una válvula, falsear una medida o desactivar una alarma. Úsalos solo con usuarios que sepan lo que hacen y no los publiques en vistas compartidas (en ellas, «Forzar electroválvula» pasa a ser un simple «Estado de electroválvula» y los dos sliders de parámetros desaparecen; ver abajo)."


###4.2.1 Estado de electroválvula

Muestra una electroválvula **on/off** de una isurlog: un icono de válvula y la palabra ON (verde) o OFF (gris). Si no hay datos recientes se ve «—» en gris. Debajo, hace cuánto llegó el último dato (por ejemplo «hace 5 min» o «ahora mismo»), «Sin datos recientes · ...» si ya es antiguo, o «Sin datos» si no ha llegado nunca ninguno.

* ON se pinta cuando el dato es 0,5 o más; OFF cuando es menor.
* El estado llega como cualquier otro dato del equipo: se actualiza cuando el dispositivo transmite (y el SCADA lo vuelve a pedir cada 30 segundos aproximadamente).
* Solo se pueden enlazar electroválvulas on/off de la isurlog (no las proporcionales).

| **Opción** | **Qué hace** | **Valores / por defecto** |
| --- | --- | --- |
| **«Isurlog»** | Equipo al que pertenece la electroválvula. | Obligatorio. |
| **«Electroválvula (on/off)»** | Cuál de las electroválvulas on/off de ese ISURLOG. | Si no hay, sale «Esta isurlog no tiene electroválvulas on/off». |
| **«Título»** | Nombre sobre el icono. | Hasta 60 caracteres. |
| **«Considerar sin datos tras (minutos)»** | Pasado este tiempo sin dato nuevo, el widget pasa a «—» y avisa de cuánto hace. | 180. |
| **«Color de fondo», «Ancho» / «Alto»** | Ver capítulos 3 y 4 (editor y widgets). | — |

Este widget no tiene alarmas propias ni selector de color.


###4.2.2 Forzar estado de electroválvula

Muestra el estado de una electroválvula on/off junto al control para poder cambiar el estado y enviar el nuevo valor al ISURLOG. El mismo diálogo, con una opción más:

| **Opción** | **Qué hace** | **Valores** |
| --- | --- | --- |
| **«Control»** | Forzar un estado concreto. | «Dos botones (ON y OFF)» (por defecto) o «Interruptor». |

* Dos botones: «ON» y «OFF». El botón del estado actual aparece relleno.
* Interruptor: «OFF» — interruptor — «ON».

**Permisos y seguridad:**

* Hace falta tener acceso a esa Isurlog (administrador, o usuario al que se la hayan asignado). Si no, error «No tienes acceso a este dispositivo». 
* En la vista compartida este widget se convierte en «Estado de electroválvula»: se ve el estado, pero los botones no existen. Es una protección intencionada.
* Al editar, los botones están desactivados.
* Al guardar, el servidor comprueba que la electroválvula elegida existe de verdad en esa Isurlog («La electroválvula elegida no existe en esa Isurlog»).


###4.2.3. Electroválvula proporcional

Widget con slider para poder cambiar un parámetro de configuración de una electroválvula proporcional y enviar el nuevo valor al ISURLOG.

* Muestra el valor que hay guardado en la configuración de la isurlog (se vuelve a leer cada 30 segundos aproximadamente).
* Mover el slider o las flechas solo no aplica automáticamente el cambio de valor. Para aplicar hay que pulsar el check.
* Con confirmación activa se abrirá una pestaña de confirmación cada vez que se cambie un valor con «Cancelar» y «Cambiar».. El nuevo valor se guardará en la configuración de la Isurlog y se enviará al dispositivo.
* Al aplicar, el servidor hace tres cosas en este orden: (1) valida el valor contra lo que admite este dispositivo según su firmware y hardware; (2) lo guarda en la configuración de la isurlog; (3) lo envía al equipo, igual que lo hace la pantalla de configuración de la isurlog.
* Si el envío falla, el valor guardado vuelve a como estaba y sale «No se pudo cambiar» con el motivo y «El valor se ha dejado como estaba.». Si va bien: «Guardado y enviado a la isurlog».
* El valor se redondea a lo que el dispositivo es capaz de guardar (sus decimales).

| **Opción** | **Qué hace** | **Valores / por defecto** |
| --- | --- | --- |
| **«Isurlog»** | Equipo al que se aplica el cambio. | Obligatorio. |
| **«Electroválvula proporcional»** | Qué electroválvula. | Lista con «nombre · tipo». |
| **«Parámetro»** | Qué parámetro cambia. | Solo salen los que admite este dispositivo. |
| **«Título»** | Texto sobre el valor. | Se propone «sensor · parámetro». |
| **«Unidad» / «Decimales»** | Unidad y decimales a mostrar. | Se proponen los del parámetro. |
| **«Color»** | Color de la barra. | Color principal del tema. |
| **«Mínimo del slider» / «Máximo del slider»** | Extremos de la barra. | Dentro de lo que admite el dispositivo. |
| **«Paso del slider»** | Lo que avanza al arrastrar. Las flechas avanzan de uno en uno en el decimal más pequeño (por ejemplo, de 0,1 en 0,1 con un decimal). | Mayor que 0 y no mayor que el rango. |
| **«Pedir confirmación antes de cambiar»** | Muestra la ventana «Cambiar configuración» antes de enviar. | Marcada. |
| **«Ancho» / «Alto», «Color de fondo»** | Ver capítulos 3 y 4 (editor y widgets). | — |

!!! warning "El slider nunca puede superar los límites que admite el dipositivo para ese parámetro. Por eso, el slider ajusta el mínimo, máximo, el paso, los decimales y la unidad automáticamente cuando se le asigna el parámetro que va a cambiar."

!!! note "NOTA: Solo se puede configurar si la electroválvula tiene exactamente una condición de activación; si no, el diálogo dice «Necesita exactamente una condición de activación para poder configurarla»."
!!! note "NOTA: «Consigna» y «Tolerancia» no son parámetros independientes del equipo: lo que se envía son los dos umbrales «consigna − tolerancia» y «consigna + tolerancia». La tolerancia no puede ser negativa."

**Permisos y seguridad:**

* Solo pueden cambiar la configuración los administradores y los ingenieros, igual que en la pantalla de configuración de la isurlog. Los demás ven el slider bloqueado con el aviso «Solo lectura: hace falta ser administrador o ingeniero».
* Hace falta además acceso a la isurlog («No tienes acceso a esa isurlog»).
* En la vista compartida estos dos widgets no aparecen: el servidor los quita.
* Al editar están desactivados.
* Mensajes del propio slider mientras no se puede usar: «Elige el parámetro con la rueda de configuración», «Cargando...», «Este dispositivo no admite este parámetro», «Sin valor configurado todavía».


###4.3. Parametros de ISURLOG y sensores

Son sliders proporcionales para cambiar valores de configuración de una Isurlog o de un sensor de una isurlog. 

* Muestran el valor que hay guardado en la configuración de la isurlog o del sensor (se vuelve a leer cada 30 segundos aproximadamente).
* Mover el slider o las flechas solo no aplica automáticamente el cambio de valor. Para aplicar hay que pulsar el check.
* Con confirmación activa se abrirá una pestaña de confirmación cada vez que se cambie un valor con «Cancelar» y «Cambiar».. El nuevo valor se guardará en la configuración de la Isurlog y se enviará al dispositivo.
* Al aplicar, el servidor hace tres cosas en este orden: (1) valida el valor contra lo que admite este dispositivo según su firmware y hardware; (2) lo guarda en la configuración de la isurlog; (3) lo envía al equipo, igual que lo hace la pantalla de configuración de la isurlog.
* Si el envío falla, el valor guardado vuelve a como estaba y sale «No se pudo cambiar» con el motivo y «El valor se ha dejado como estaba.». Si va bien: «Guardado y enviado a la isurlog».

| **Opción** | **Qué hace** | **Valores / por defecto** |
| --- | --- | --- |
| **«Isurlog»** | Equipo al que se aplica el cambio. | Obligatorio. |
| **«Parámetro Isurlog/sensor»** | Elegir entre un parámetro del ISURLOG o un sensor. | Lista con «nombre · tipo». |
| **«Parámetro»** | Qué parámetro cambia. | Solo salen los que admite este dispositivo. |
| **«Título»** | Texto sobre el valor. | Se propone «sensor · parámetro». |
| **«Unidad» / «Decimales»** | Unidad y decimales a mostrar. | Se proponen los del parámetro. |
| **«Color»** | Color de la barra. | Color principal del tema. |
| **«Mínimo del slider» / «Máximo del slider»** | Extremos de la barra. | Dentro de lo que admite el dispositivo. |
| **«Paso del slider»** | Lo que avanza al arrastrar. Las flechas avanzan de uno en uno en el decimal más pequeño (por ejemplo, de 0,1 en 0,1 con un decimal). | Mayor que 0 y no mayor que el rango. |
| **«Pedir confirmación antes de cambiar»** | Muestra la ventana «Cambiar configuración» antes de enviar. | Marcada. |
| **«Ancho» / «Alto», «Color de fondo»** | Ver capítulos 3 y 4 (editor y widgets). | — |

!!! warning "El slider nunca puede superar los límites que admite el dipositivo para ese parámetro. Por eso, el slider ajusta el mínimo, máximo, el paso, los decimales y la unidad automáticamente cuando se le asigna el parámetro que va a cambiar."

**Permisos y seguridad:**

* Solo pueden cambiar la configuración los administradores y los ingenieros, igual que en la pantalla de configuración de la isurlog. Los demás ven el slider bloqueado con el aviso «Solo lectura: hace falta ser administrador o ingeniero».
* Hace falta además acceso a la isurlog («No tienes acceso a esa isurlog»).
* En la vista compartida estos dos widgets no aparecen: el servidor los quita.
* Al editar están desactivados.
* Mensajes del propio slider mientras no se puede usar: «Elige el parámetro con la rueda de configuración», «Cargando...», «Este dispositivo no admite este parámetro», «Sin valor configurado todavía».
