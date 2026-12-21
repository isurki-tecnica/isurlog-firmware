Tal y como se ha ido mencionando en los anteriores capitulos, los SCADAs tienen la opción de funcionar mediante Node-RED, y así, más allá de un SCADA de visualización, se pueden añadir lógicas, funciones, conexiones externas, tendencias y automatizaciones.  

##6.1. Node-RED en SCADAs

###6.1.1. Elementos conectados al SCADA

La programación actua como un puente entre cuanto elementos del SCADA:

| **Elemento** | **Qué es** | **Nodo de IsurDASH correspondiente** |
| --- | --- | --- |
| **Sensores** | Lo que miden tus ISURLOG (y sus variables virtuales). | «importar sensor» (lee su último valor). |
| **Variables del SCADA** | Valores que crea tu flujo (un texto, un número, un sí/no) y que los widgets pueden mostrar, incluidas las gráficas si son numéricas. | «exportar variable» (las escribe). |
| **Controles** | Botones, interruptores, sliders, selectboxes e inputs que colocas en la página y que usa la gente. | «control» (se dispara al usarlos), «fijar control» y «leer control». |
| **Alertas** | Avisos por correo y Telegram a quien se apuntó desde el widget «Suscripción a alertas». | «enviar alerta». |

Además hay dos nodos para leer y cambiar la configuración de los sensores de una isurlog («leer parámetro» y «cambiar parámetro»).

![Nodos de configuración](images/8-configuration-nodes.png)


###6.1.2 Un Node-Red por SCADA

* Cada SCADA tiene su propio Node-RED, con sus propios flujos. Lo que programes en un SCADA no afecta a los demás ni lo ven.
* Dentro de IsurDash lo ves a pantalla completa, sin salir de la aplicación (ver apartado 7.2).
* Los nodos de IsurDash solo pueden hablar con el SCADA al que pertenece ese Node-RED: un flujo no puede leer ni cambiar variables o controles de otro SCADA.


##6.2. Abrir la programación 

###6.2.1. Quién puede

* Tiene que estar activado en el servidor (el administrador del sistema lo activa con la variable
~~~~json 
SCADA_NODERED=1
~~~~
