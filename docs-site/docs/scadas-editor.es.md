Los SCADAs aparecen en el menú lateral, en el panel de ingeniero, con el nombre «SCADAs». Cada usuario solo ve y gestiona sus propios SCADAS.

En este apartado del menu el usuario podra ver una lista de sus SCADAs ordenador por orden crolonológico, actuar sobre ellos o crear nuevos SCADAs.


##2.1. Crear un SCADA

Pulsa el botón azul con el icono «+» (al pasar el ratón: «Añadir SCADA»), a la derecha del buscador.

![Create Scada](images/8-create-scada.png)

| **Campo** | **Qué hace** | **Valores / por defecto** |
| --- | --- | --- |
| **Nombre del SCADA** | Nombre con el que lo verás en el listado y en la cabecera del editor. | Obligatorio: si lo dejas vacío sale «El nombre es obligatorio».<br>Hasta 100 caracteres. |
| **Descripción** | Texto libre para recordar para qué sirve. | Opcional.<br>Hasta 500 caracteres.<br>Varias líneas. |

Pulsa «Crear». Si todo va bien aparece «SCADA creado correctamente», el diálogo se cierra solo al cabo de un segundo y el SCADA nuevo aparece en el listado. No se abre solo: pulsa su fila para entrar. «Cancelar» cierra sin crear nada.

Un SCADA recién creado trae ya una primera página llamada «Página 1», vacía, para que puedas empezar a colocar widgets.

##2.2. Abrir un SCADA

Al pulsar la fila entras en la pantalla del SCADA, en modo vista (solo ver). Arriba tienes el nombre del SCADA y, debajo, su descripción; a su izquierda, una flecha («Volver a la lista»).


##2.3. Modo vista y modo edición

La pantalla del SCADA tiene dos modos. Se cambian con el botón de la derecha de la barra superior.

| | **Modo vista** | **Modo edición** |
| --- | --- | --- |
| **Botón para cambiar** | «Editar» (con un lápiz) | «Terminar edición» |
| **Botones de la barra** | «Tema», «Servir», «Alertas», «Borrar», «Editar» | «Guardar», «Programación» (solo si Node-RED está activo y puedes programar), «Terminar edición» |
| **Lienzo** | Fijo: se ve la página entera encajada. No se puede mover ni hacer zoom. Los widgets de control sí funcionan (botones, interruptores, sliders...). | Se pueden colocar, mover, redimensionar y configurar widgets. Los widgets muestran un contorno discontinuo y no responden al ratón (para que puedas arrastrarlos desde cualquier punto). Se ve una cuadrícula de puntos y el borde del lienzo. |
| **Páginas** | Solo cambiar de pestaña. | Además: crear, renombrar y borrar páginas. |


Botones de modo edición:

| **Botón** | **Qué hace** |
| --- | --- |
| **Flecha** (tooltip «Volver a la lista») | Vuelve al listado. Si hay cambios sin guardar pregunta antes (ver 3.7). |
| **«Guardar»** | Guarda los cambios de las páginas modificadas. Está desactivado si no hay nada que guardar, y mientras guarda dice «Guardando...». |
| **«Programación»** | Abre la programación del SCADA con Node-RED. Ver el capítulo 7 (Programar con Node-RED). |
| **«Tema»** | Cambia colores y aspecto del SCADA. Ver capítulo 9 (Tema y aspecto). |
| **«Servir»** | Publica el SCADA con un enlace. Ver capítulo 10 (Publicar y compartir un SCADA). |
| **«Alertas»** | Gestiona los avisos por correo y Telegram. Ver capítulo 8 (Alertas). |
| **«Borrar»** (rojo) | Borra el SCADA entero (ver 3.4.3). |
| **«Editar» / «Terminar edición»** | Entra o sale del modo edición. |

Los mensajes de resultado («Cambios guardados», o el motivo de un error) aparecen en una franja bajo la barra, con una cruz para cerrarla.


##2.4.- Borrar un SCADA

Desde el listado (icono de papelera) o desde el editor (botón «Borrar», solo en modo vista). Sale un diálogo con el título «Borrar «nombre»». 

El texto advierte: **se borra el SCADA entero: sus páginas, sus elementos, las variables de sus controles y su dirección compartida. No se puede deshacer**. Si el SCADA se está sirviendo y lo borras desde el listado, el diálogo añade en naranja: «Ahora mismo se está sirviendo: su dirección dejará de funcionar.» (Desde el editor
ese aviso no sale, aunque el efecto es el mismo.)

Botones: «Cancelar» y «Borrar definitivamente» (mientras trabaja dice «Borrando...»). Desde el listado, después aparece ««nombre» borrado.»; desde el editor, vuelves al listado. Las imágenes que subiste y que ningún otro SCADA usa también se eliminan; el registro de acciones de los controles se conserva para auditoría.


##2.5. Paginas de un SCADA

Las pestañas de las páginas están justo encima del lienzo (si hay muchas, se desplazan con flechas). Pulsa una pestaña para ver esa página. Una pestaña con un punto «•» tras el nombre tiene **cambios sin guardar**.

En **modo edición** aparecen tres iconos a la derecha de las pestañas:

| **Icono** | **Qué hace** |
| --- | --- |
| **«Nueva página»** (+) | Pide el nombre («Nombre de la página», hasta 100 caracteres), con «Cancelar» y «Aceptar» (también vale pulsar Intro). La página nueva se crea al final y pasa a ser la activa. |
| **«Renombrar página»** (lápiz) | Cambia el nombre de la página activa. |
| **«Borrar página»** (papelera) | Pide confirmación («Se borrará la página “X” con todos sus widgets. No se puede deshacer.», botón «Borrar»). Está desactivado si solo queda una página: «Un SCADA necesita al menos una página». |


Factores importantes:

* Crear, renombrar o borrar una página se aplica al momento en el servidor; no hace falta pulsar «Guardar» (que es solo para el contenido de los lienzos).
* No hay opción para reordenar las páginas: salen en el orden en que se crearon. Si necesitas otro orden, crea las páginas en ese orden.
* Máximo 20 páginas por SCADA.
* Los cambios sin guardar de cada página se conservan mientras cambias de pestaña; se guardan todos
juntos con «Guardar».


##2.6. El lienzo

Cada página es un lienzo de **2560 × 1440 píxeles** lógicos **(proporción 16:9)**. Todas las posiciones y tamaños se miden en estos píxeles, no en píxeles de tu pantalla: el lienzo siempre se encaja entero en el recuadro visible, así que se verá más pequeño o más grande según tu pantalla, pero la colocación es la misma. Un widget no puede salir del lienzo.


###2.6.1. Cuadricula e iman

En modo edición se ve una cuadrícula de puntos y un borde que marca el límite del lienzo (lo de fuera se ve algo más oscuro).

Al mover widgets, se encajan a una rejilla de 10 píxeles (los widgets quedan en posiciones múltiplos de 10px). Al soltar un widget nuevo desde la paleta también se encaja.

No hay guías ni imán entre widgets, ni herramientas de alinear o distribuir: para alinear, aprovecha la rejilla de 10 px (o escribe el mismo ancho/alto en el diálogo de configuración explicado después).


###2.6.2. Movimiento por el lienzo

| **Acción** | **Cómo** |
| --- | --- |
| **Zoom** | Ctrl (o Cmd en Mac) + rueda del ratón; o pellizcar con dos dedos en pantallas táctiles; o los botones de acercar (+) y alejar (−) de los controles que salen en la esquina inferior izquierda del lienzo (sus textos de ayuda están en inglés: «Zoom In», «Zoom Out» y «Fit View»). El zoom va de 0,1× a 2×. |
| **Encajar todo** | El botón de encajar («Fit View») de los mismos controles vuelve a mostrar el lienzo entero. También se encaja solo al salir del modo edición. |
| **Desplazar lienzo** | Arrastra con el botón derecho o con el central (rueda) del ratón, o mantén pulsada la barra espaciadora y arrastra. Con dos dedos en una pantalla táctil también se mueve. |
| **Rueda sin Ctrl** | No hace zoom: desplaza la página del navegador con normalidad. |

En **modo vista** no hay nada de esto: la página es fija y siempre se ve entera.


###2.6.3. La paleta de elementos

Al entrar en modo edición, en el borde izquierdo del lienzo (en pantallas grandes) está la paleta. Una pestañita con una flecha en su borde la oculta o la muestra (tooltips «Ocultar elementos» / «Mostrar elementos»). En pantallas pequeñas empieza oculta, para no tapar el lienzo.

![Paleta de widgets](images/8-palette.png)

La paleta tiene dos pestañas:

| **Pestaña** | **Contenido** |
| --- | --- |
| **«Widgets»** | Los grupos: «Elementos», «Widgets», «Indicadores», «Equipo (isurlog)», «Electroválvulas», «Gráficos», «Control» y «Configuración». |
| **«Red de agua»** | Los elementos de los esquemas de red: «Orígenes y finales», «Almacenamiento», «Bombeo y válvulas», «Tratamiento», «Medición y uniones». |

Los dos tipos de widgets se diferencian porque los widgets de redes de agua disponen de puntos de union por tuberias simulando redes de agua, pero **ambos tipos son compatibles en el mismo scada y mismo lienzo**.


###2.6.4. Añadir widgets

Los widgets de la paleta de elemenos pueden colocarse de dos maneras diferentes:

* Arratsando un widgets desde la paleta al lienzo: El widget se colocará en la parte del lienzo en el que lo sueltes.
* Clickando una sola vez encima del widget en la paleta: El widget se colocará en medio de tu enfoque en el leinzo.

El nuevo widget nace seleccionado y sin configurar. La configuracion de widgets se explica en el Capitulo 3.


###2.6.5. Seleccionar, mover y redimensionar

**Seleccionar:**

* Un clic en un widget lo selecciona (queda con un contorno y asas en los bordes).
* Para seleccionar varios: Mayús, Ctrl o Cmd + clic en cada uno; o arrastra en un espacio vacío para dibujar un recuadro que selecciona todo lo que entre dentro del recuadro.
* Un clic en un espacio vacío deselecciona todo. Al cambiar de página, al entrar o salir de la edición, o al cambiar entre Escritorio y Móvil, la selección se vacía.

**Redimensionar:**

* Arrastrando: con un solo widget seleccionado aparecen asas cuadradas en los bordes y las esquinas; tira de ellas. No puede bajar de su tamaño mínimo ni pasar del borde del lienzo. Algunos widgets (bomba, válvula, nudo y otros de la red de agua) conservan la proporción.
* Por diálogo: en la rueda de configuración están los campos «Ancho (px)» y «Alto (px)». Se avisa si te pasas: «El ancho tiene que estar entre X y Y píxeles» (el máximo es lo que cabe desde donde está el widget hasta el borde del lienzo). Esto sirve para dar el mismo tamaño exacto a varios widgets. El diálogo no permite escribir la posición: solo moviendo con el ratón.
* Con varios widgets seleccionados no hay asas de tamaño: se mueven, no se redimensionan (si los juntas, sí; ver más abajo).

**Juntar y separar (grupos):**

* Con dos o más widgets seleccionados, arriba a la derecha del lienzo aparece un panel con «N seleccionados · arrástralos para moverlos juntos» y dos iconos: «Juntar» («Juntar en un solo elemento») y «Borrar los seleccionados».
* «Juntar» convierte los widgets en un único elemento: se ven con una sola tarjeta (un borde y un fondo para todos), y se mueven y cambian de tamaño a la vez (todos cambian en la misma proporción). Al editar, para configurar uno de los de dentro, haz doble clic sobre él. En modo vista, los de dentro funcionan como siempre.
* Un grupo seleccionado tiene en su barra los iconos «Separar» («Separar los elementos») y «Borrar» (tooltip «Borrar el grupo entero»; en el móvil, «Quitar el grupo del móvil»). Al separar, cada widget queda con el tamaño y la posición que tenga en ese momento, encajados a la rejilla, y todos quedan seleccionados.


###2.6.6. Configurar, borrar y orden de capas

* Configurar: con un widget seleccionado, la barrita de encima trae el icono de la rueda («Configurar»). También vale doble clic sobre el widget (incluso si está dentro de un grupo). Se abre el diálogo «Configurar widget» (capítulo 4, sección «Lo que tienen en común»). El diálogo trabaja sobre el borrador: al pulsar «Aceptar» el cambio queda pendiente de guardar (ver 3.7).
* Borrar: icono de papelera «Borrar» de la barrita, o las teclas Supr o Retroceso con lo seleccionado. En un grupo, se borran todos sus elementos. En un esquema de red, al borrar un elemento se borran también las tuberías que llegaban a él. No pide confirmación, pero se puede recuperar no guardando (ver 3.7).
* Orden de capas: no hay botones de «traer al frente» o «enviar atrás». Los widgets se apilan en el orden en que se añadieron (los nuevos quedan encima de los anteriores; es el orden en que se guardan), los grupos quedan por encima de los widgets sueltos, y el widget que seleccionas se sube al frente mientras está seleccionado (comportamiento de la librería del lienzo; el detalle con muchos widgets solapados queda pendiente de verificar). Lo mejor es no solapar los widgets.


###2.6.7. Atajos de teclado y raton

| **Tecla / gesto** | **Qué hace** (solo en modo edición) |
| --- | --- |
| **Clic** | Selecciona un widget. |
| **Mayús / Ctrl / Cmd + clic** | Añade o quita un widget de la selección. |
| **Arrastrar en vacío** | Recuadro de selección. |
| **Arrastrar un widget** | Lo mueve (con rejilla de 10 px). |
| **Doble clic en un widget** | Abre «Configurar widget». |
| **Supr o Retroceso** | Borra lo seleccionado. |
| **Ctrl/Cmd + rueda, o pellizco** | Zoom. |
| **Botón derecho o central + arrastrar; o Espacio + arrastrar** | Desplaza el lienzo. |
| **Intro** (en «Nombre de la página») | Acepta el nombre. |
| **Flechas del teclado** | La librería del lienzo mueve lo seleccionado 10 px por pulsación (pendiente de verificar en un navegador; el editor no las gestiona por su cuenta). |


##2.7. Guardado y cambios sin guardar

No hay guardado automático. Todo lo que cambiado en el lienzo (colocar, mover, redimensionar, configurar, borrar widgets) es un borrador hasta que se pulsa en «Guardar» (barra superior, modo edición). El botón se activa en cuanto hay algún cambio.
«Guardar» guarda todas las páginas modificadas de una vez (las marcadas con «•» en su pestaña). Si todo va bien: «Cambios guardados». Si alguna página falla (por ejemplo, porque una variable del SCADA que usa un widget ya no existe), el mensaje explica el motivo y esa página sigue marcada con «•»; las demás sí se guardaron.
Al pulsar «Terminar edición» con cambios sin guardar, IsurDash nos avisará: «Cambios sin guardar»: «Hay cambios sin guardar. Si sales de la edición se perderán.» con los botones «Cancelar» y «Descartar cambios» (que recarga el SCADA tal como estaba guardado).

!!! tip "Consejo: Guarda a menudo mientras construyes una pantalla grande, sobre todo antes de abrir la ventana de «Programación», que recarga el SCADA al cerrarse si no hay cambios pendientes. "


##2.8. Diseño para movil

Cada página puede tener, además del diseño normal (Escritorio), **un segundo diseño vertical para móvil** con los mismos widgets colocados aparte: más grandes y uno bajo otro, para recorrerlos deslizando el dedo.

Encima del lienzo hay un conmutador con dos botones, «Escritorio» y «Móvil» (disponible en modo vista y en modo edición). Se elige «Móvil» para ver y editar el diseño vertical de la página activa. Una página «tiene diseño móvil» en cuanto tiene al menos un widget colocado en el móvil.

###2.8.1. Edición

El lienzo móvil es **vertical: 720 píxeles de ancho (un móvil en vertical) y mucho alto (4320 px)** por el que se desliza. En el editor se enseña con un ancho máximo de unos 460 px, centrado.

En modo edición, a la izquierda aparece el panel «Widgets de esta página» con la lista de los widgets de la página (ordenados de arriba abajo y de izquierda a derecha según su sitio en el escritorio). Cada fila lleva su tipo y su título/texto, y:

| **Botón** | **Qué hace** |
| --- | --- |
| **«Añadir»** (en los que aún no están en el móvil) | Lo coloca debajo de todo lo que ya hay, con 2,5 veces su ancho del escritorio (hasta un máximo de 680 px, el ancho útil del lienzo móvil), la misma proporción que en el escritorio y un alto máximo de 560 px. Si ya no cabe: «No cabe más abajo en el móvil». |
| **«Ver»** (en los ya colocados) | Lo selecciona en el lienzo. |
| **Papelera «Quitar del móvil»** | Lo quita del móvil. No lo borra: sigue en el escritorio. |
| **«Colocar todos los que faltan»** | Coloca de golpe todos los que no están, en el orden en que se leen en el escritorio (de arriba abajo, de izquierda a derecha). Dos widgets pequeños seguidos (hasta 400 px de ancho en el escritorio) comparten fila a mitad de ancho. Si no caben todos: «No caben más widgets en el móvil: faltan N». |


Una vez colocados, se mueven, redimensionan, juntan y configuran igual que en el escritorio, pero lo que se cambia solo afecta a la colocación móvil; el escritorio no se toca. En el móvil «Borrar» pasa a ser «Quitar del móvil». Los grupos del móvil son independientes de los del escritorio. El tamaño de «Ancho (px)» y «Alto (px)» en el diálogo de configuración, si se abre desde la vista Móvil, es el del móvil.

La paleta no sale en la vista Móvil. En la version movil aparece una lista de widgets añadidos en version de escritorio, solo hay que recolocalos en el nuevo lienzo.


###2.8.2. Elección de vista pública

En la vista compartida (la que se abre con el enlace de «Servir) el diseño se elige según la orientación de la pantalla, no según el tipo de aparato: si la pantalla está en vertical y la página tiene diseño móvil, se ve el diseño móvil; en horizontal, o si la página no tiene diseño móvil, se ve el de escritorio. En el diseño móvil la página se desliza hacia abajo, el ancho máximo es de 900 px, y el selector de páginas pasa a ser una barra fija arriba.

!!! tip "Consejo: si alguien te dice que en su móvil «se ve todo pequeño», comprueba que la página tenga widgets colocados en la vista «Móvil»."
