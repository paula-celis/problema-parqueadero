# Simulación del sistema de parqueaderos Supercentro

Proyecto para la Actividad didáctica 2 del Módulo 4. Simula tres filas independientes con un cajero por fila, estima el estado estable y compara la configuración actual con una fila común.

## Contenido del repositorio

- `Celis_Paula_problemaParqueadero.py`: simulación de eventos discretos y generación de resultados.
- `crear_informe.py`: genera el informe Word a partir de las tablas y las gráficas.
- `Celis_Paula_problemaparqueadero.docx`: informe de la actividad.
- `resultados/`: CSV de las réplicas y escenarios, resumen y gráficas.
- `requirements.txt`: dependencias de Python.

## Cómo ejecutar

Se requiere Python 3.10 o superior. Desde la carpeta raíz del proyecto, abre una terminal y ejecuta:

```powershell
python -m pip install -r requirements.txt
python Celis_Paula_problemaParqueadero.py
```

Para regenerar el informe Word después de crear los resultados:

```powershell
python crear_informe.py
```

La simulación usa semilla fija `20261123`, un horizonte de 100.000 minutos por réplica y descarta los primeros 500 minutos como calentamiento. El criterio de convergencia requiere al menos 30 réplicas y una variación menor al 1% del promedio acumulado por 15 réplicas seguidas. Esta ejecución alcanzó 44 réplicas.

## Supuestos del modelo

El enunciado indica que el 55% restante corresponde a usuarios lentos o muy lentos, pero no especifica la proporción de cada grupo. Se asumió 27,5% para cada tipo. Para producir una llegada agregada por cajero se usó una media ponderada de 4,5 minutos entre llegadas. Los tiempos de servicio se generan exponencialmente según el tipo. Estos supuestos se deben sustituir si el docente proporcionó una distribución distinta.

La mezcla de servicios por tipo no es una distribución exponencial única. Por eso, el simulador conserva la clase de cada usuario y estima las esperas mediante eventos discretos; la utilización se revisa como medida de carga y estabilidad.

## Resultados principales de esta ejecución

- 44 réplicas para el criterio de convergencia.
- Tres filas independientes: espera media aproximada de 15,53 minutos.
- Tres cajeros con fila común: espera media aproximada de 3,72 minutos.
- Cuatro cajeros con fila común: espera media aproximada de 0,73 minutos.

Los valores dependen de los supuestos y de la semilla especificada. Consulta el informe y los archivos CSV para las métricas completas.
