# Histórico público de EuroAhorro

El fichero `historial.json` contiene fechas UTC consecutivas y una serie por zona y URL de referencia. Los precios de venta por envase están en céntimos de euro. Un valor `null` indica que ese día no existe un precio comparable. No se incluyen envíos ni información de usuarios.

Mercadona se distingue por almacén. Ahorramas usa Madrid, Dia la referencia española y MAS su web sin código postal. El histórico de las tres primeras cadenas parte del 1 de octubre de 2026. La muestra MAS comienza el 29 de diciembre de 2026. El 1, 2 y 15 de diciembre faltan archivos, y el 8 y el 9 no se publicó la partición de Ahorramas. Las comprobaciones de formato, moneda e identidad descartan observaciones dudosas. El proceso descarta las promociones marcadas por OpenCesta. MAS muestra el importe disponible en la ficha.

Una acción diaria añade los datos comprobados y reintenta las publicaciones pendientes de OpenCesta de los últimos siete días. La captura de MAS solo se puede registrar en la fecha efectiva de la consulta. Si falta una fuente, los huecos permanecen vacíos. Para revisar una captura se puede consultar el historial Git de la rama `precios`.

Los datos derivan de [OpenCesta](https://github.com/ruvelro/opencesta/releases) y de las fichas enlazadas de [Supermercados MAS](https://www.supermercadosmas.com/). EuroAhorro comparte esta base de datos con licencia [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
