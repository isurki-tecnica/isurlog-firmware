Un **SCADA de IsurDash** es una pantalla propia, diseñada por el usuario, que muestra en tiempo real los datos de sus equipos (Isurlogs) y de los cálculos que tú programes, y que además puede **actuar** sobre ellos cubriendo cualquier necesidad que quede fuera de las capacidades de IsurDash. Se construye arrastrando elementos (widgets) sobre un lienzo, **sin escribir código**, y si necesitas más, se programa con **Node-RED**, una herramienta visual de cables y nodos.

Cuando está listo, puedes **servirlo**: darle una dirección web que abre cualquiera (con clave o sin ella) en un ordenador, una pantalla de sala de control o un móvil, e incluso publicarlo en un dominio propio del cliente, por ejemplo scada.dominio.com. 


##1.1. Capacidades de un SCADA

Estas son las capacidades de un SCADA:

* Mostrar datos: números, relojes, barras, termómetros, gráficas, tablas, mapas, indicadores de estado, esquemas de redes de agua con tuberías animadas
* Mostrar datos calculados: el nivel convertido en volumen, un texto «Nivel bajo» según un umbral, un resumen del tiempo… calculados con Node-RED a partir de tus sensores. 
* Actuar: botones, interruptores, sliders, selectores y cajas de texto que lanzan acciones en tu programación; forzar electroválvulas; cambiar parámetros de sensores. 
* Avisar: alertas por correo y Telegram a las personas que se apunten, con una página propia para cada suscriptor. 
* Darle tu estilo: tema oscuro, claro o con los colores de tu marca, y un segundo diseño vertical pensado para móviles. 
* Compartir: enlace público protegido o no con clave, y dominio externo propio del cliente. 

##1.2. Elementos de un SCADA

Para entender bien como funciona un SCADA, aqui se explica cada uno de los componentes que compone un SCADA:

| **Pieza** | **Qué es** |
| --- | --- |
| **SCADA** | El proyecto completo: un nombre, una descripción, sus páginas, su tema, su programación y su forma de compartirse. |
| **Página** | Una pantalla del SCADA. Un SCADA puede tener varias (por ejemplo «Planta», «Depósitos», «Resumen») y se cambia entre ellas con pestañas. |
| **Lienzo** | La superficie de una página donde colocas los widgets. Tiene siempre la misma proporción 16:9, y cada página puede tener además un diseño vertical para móvil. |
| **Widget** | Una pieza que se arrastra al lienzo: un reloj, una gráfica, un botón, un texto, una imagen... Cada uno tiene su propia configuración. |
| **Origen del dato** | De dónde saca un widget lo que enseña: un sensor (o variable virtual) de uno de tus ISURLOG, o una variable del SCADA. |
| **Variable del SCADA** | Un valor propio del SCADA (un texto, un número...) que crea y actualiza la programación con Node-RED, y que cualquier widget puede mostrar. |
| **Control programable** | Un widget con el que el usuario actúa (botón, interruptor, slider...). Lo que haga lo decide la programación del SCADA. |
| **Programación (Node-RED)** | El editor visual donde se leen sensores, se calcula, se decide y se publican variables, alertas y respuestas a los controles. |
| **Alerta** | Un aviso que lanza la programación y que reciben por correo o Telegram las personas suscritas. |
| **Tema** | Los colores del SCADA: oscuro, claro o personalizado. |
| **Servir** | Publicar el SCADA con una dirección web (con clave o pública), o en un dominio propio. |

![Diagrama de funcionamiento de SCADAs](images/8-diagram.png)

