from pathlib import Path
import csv, statistics
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'resultados'
rows=list(csv.DictReader((OUT/'resultados_replicas.csv').open(encoding='utf-8-sig')))
summary={r['Metrica']:float(r['Promedio']) for r in csv.DictReader((OUT/'resumen.csv').open(encoding='utf-8-sig'))}
scenario=list(csv.DictReader((OUT/'escenarios_fila_comun.csv').open(encoding='utf-8-sig')))
sc3,sc4=scenario
cashier={i:statistics.mean(float(r[f'cajero_{i}_atencion_min']) for r in rows) for i in range(1,4)}
types={'Rápido':summary['usuarios_rapido'],'Normal':summary['usuarios_normal'],'Lento':summary['usuarios_lento'],'Muy lento':summary['usuarios_muy_lento']}
doc=Document(); sec=doc.sections[0]; sec.top_margin=Inches(.72);sec.bottom_margin=Inches(.72);sec.left_margin=Inches(.78);sec.right_margin=Inches(.78)
styles=doc.styles
styles['Normal'].font.name='Arial';styles['Normal'].font.size=Pt(10.5);styles['Normal'].font.color.rgb=RGBColor(35,47,58)
styles['Normal'].paragraph_format.space_after=Pt(6)
for name,size in [('Title',24),('Heading 1',16),('Heading 2',12)]:
 s=styles[name];s.font.name='Arial';s.font.size=Pt(size);s.font.bold=True;s.font.color.rgb=RGBColor(0,0,0)
 s.paragraph_format.space_before=Pt(12);s.paragraph_format.space_after=Pt(6)
title_ppr=styles['Title']._element.get_or_add_pPr()
title_border=title_ppr.find(qn('w:pBdr'))
if title_border is not None:title_ppr.remove(title_border)
def shade(cell,color):
 tcPr=cell._tc.get_or_add_tcPr();shd=OxmlElement('w:shd');shd.set(qn('w:fill'),color);tcPr.append(shd)
def table(headers, data, widths=None):
 t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.style='Table Grid'
 for i,h in enumerate(headers):
  c=t.rows[0].cells[i];c.text=str(h);shade(c,'1F4965');c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
  for r in c.paragraphs[0].runs:r.font.bold=True;r.font.color.rgb=RGBColor(255,255,255);r.font.size=Pt(9)
 for ridx,row in enumerate(data):
  cells=t.add_row().cells
  for i,val in enumerate(row):
   cells[i].text=str(val);cells[i].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   if ridx%2:shade(cells[i],'EEF3F6')
   for p in cells[i].paragraphs:
    p.paragraph_format.space_after=Pt(2)
    for r in p.runs:r.font.size=Pt(9)
 if widths:
  for row in t.rows:
   for c,w in zip(row.cells,widths):c.width=Inches(w)
 return t
def para(text):doc.add_paragraph(text)
def heading(text,level=1):doc.add_heading(text,level=level)
def figure(name,caption,width=6.4):
 p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.page_break_before=True;p.paragraph_format.keep_with_next=True;p.paragraph_format.keep_together=True;p.add_run().add_picture(str(OUT/name),width=Inches(width))
 c=doc.add_paragraph(caption);c.alignment=WD_ALIGN_PARAGRAPH.CENTER;c.paragraph_format.keep_together=True
 for r in c.runs:r.italic=True;r.font.size=Pt(9)

p=doc.add_paragraph(style='Title');p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run('Análisis del sistema de pago de parqueaderos')
p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run('Supercentro | Actividad didáctica 2 - Módulo 4').bold=True
p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run('Estudiante: ______________________________    Fecha: __________________')
heading('Introducción')
para('Este informe analiza la atención de usuarios en tres cajeros de pago con filas independientes. Se construyó una simulación de eventos discretos para estimar tiempos de atención y espera, determinar cuántas réplicas representan un comportamiento estable, retirar el periodo inicial de calentamiento y comparar una fila común con la configuración actual. La recomendación central es conservar tres cajeros y probar una fila única que asigne al siguiente usuario al primer cajero disponible; en el modelo reduce la espera media de 15,53 a 3,72 minutos sin instalar una terminal adicional.')
heading('Metodología')
heading('Supuestos y parámetros',2)
para('La estructura operativa solicitada es de tres servidores M/M/1 independientes, sin abandono y con atención FCFS. Para conservar la heterogeneidad de usuarios, el simulador asigna a cada clase su propio tiempo de servicio exponencial. La mezcla total de cuatro exponenciales no es una exponencial única; en sentido estricto, el servicio agregado se comporta como una distribución general (M/G/1), aunque cada clase tenga servicio exponencial. Para convertir las medias de llegada por tipo en una sola corriente exponencial por cajero, se usa la media ponderada por proporción: 0,25(3)+0,20(3)+0,275(5)+0,275(7)=4,50 minutos entre llegadas. El 55% restante se divide por igual entre lento y muy lento (27,5% cada uno), porque el enunciado no especifica esa proporción. Estas decisiones son supuestos; deben reemplazarse si el docente entregó valores distintos.')
table(['Tipo','Proporción usada','Media de servicio (min)','Media entre llegadas (min)'],[['Rápido','25,0%','1','3'],['Normal','20,0%','3','3'],['Lento','27,5%','4','5'],['Muy lento','27,5%','6','7']],[1.2,1.35,1.55,1.8])
para('El horizonte de cada réplica es de 100.000 minutos simulados. Se descartan los primeros 500 minutos como calentamiento. Se fijó la semilla 20261123 para reproducibilidad. El criterio de estabilidad exige al menos 30 réplicas y que el promedio acumulado del tiempo de atención cambie menos de 1% frente al promedio acumulado anterior durante 15 réplicas seguidas. El procedimiento seleccionó 44 réplicas.')
heading('Verificación, calibración y validación',2)
para('Verificación: se revisó la lógica de eventos de llegada y salida, la activación del servicio al liberar el cajero y la conservación de la fila FCFS. La verificación incluye comparar que el servicio simulado por tipo reproduzca las medias configuradas y que la utilización observada sea coherente con la carga teórica. Con la aproximación de mezcla, la media de servicio esperada es 3,55 minutos y la carga por cajero es aproximadamente (1/4,50)×3,55 = 0,789, menor que 1; por ello el modelo es estable. La espera se obtiene por simulación porque la mezcla de clases no corresponde al M/M/1 homogéneo de fórmula cerrada.')
para('Calibración: las medias de llegada, las medias exponenciales de servicio y las proporciones de usuarios se ingresaron directamente desde el enunciado, con la división explícita del grupo restante. La semilla no ajusta el modelo: únicamente permite repetir exactamente la secuencia aleatoria.')
para('Validación: se contrastaron los promedios simulados con los valores teóricos de entrada y se comprobó que el patrón sea razonable: los usuarios muy lentos consumen más servicio y la espera crece cuando las filas son independientes. No se suministraron mediciones reales del centro comercial; por tanto, la simulación valida coherencia interna, pero no sustituye una comparación con datos observados del sitio.')
heading('Flujo de verificación y análisis',2)
table(['1. Definir entradas','2. Verificar eventos','3. Calibrar','4. Ejecutar réplicas','5. Validar y decidir'],[['Distribuciones, medias y proporciones','Llegada → fila → servicio → salida','Parámetros del enunciado y semilla fija','Convergencia, calentamiento y métricas','Contraste teórico y escenarios operativos']])
heading('Resultados')
heading('Estado estable y transitorio',2)
para(f'La media acumulada del tiempo de atención cumplió el criterio definido en la réplica {len(rows)}. La atención promedio estimada fue {summary["atencion_prom_min"]:.2f} minutos. El periodo inicial de 500 minutos tuvo una espera media de {summary["espera_con_transitorio_min"]:.2f} minutos; luego de excluirlo, la espera estimada fue {summary["espera_prom_min"]:.2f} minutos. La diferencia refleja que las filas arrancan vacías; medir desde el inicio subestima la congestión de largo plazo.')
figure('convergencia_replicas.png','Figura 1. Convergencia de la media acumulada del tiempo de atención.')
figure('antes_despues_transitorio.png','Figura 2. Espera media con y sin el periodo transitorio de 500 minutos.')
heading('Cajeros y usuarios por tipo',2)
ranking=sorted(cashier.items(),key=lambda x:x[1])
table(['Cajero','Atención media por usuario (min)','Resultado'],[[f'Cajero {i}',f'{cashier[i]:.3f}','Menor' if i==ranking[0][0] else ('Mayor' if i==ranking[-1][0] else 'Intermedio')] for i in range(1,4)])
para('El cajero 3 presenta el menor promedio (3,591 min) y el cajero 1 el mayor (3,599 min). La diferencia es de apenas 0,009 minutos —alrededor de medio segundo— y se explica por la variación aleatoria; no indica que un equipo sea más lento. Para la métrica de atención se promediaron los tiempos de servicio de los usuarios completados en cada cajero y después se promediaron las réplicas.')
table(['Tipo','Promedio atendido por cajero y réplica','Total medio en los 3 cajeros por réplica'],[[k,f'{v:,.0f}',f'{v*3:,.0f}'] for k,v in types.items()])
para('Los conteos corresponden a una réplica típica de 99.500 minutos medidos después del calentamiento. El promedio por cajero es la media de los tres flujos; el total de la tercera columna suma los tres cajeros. Por las proporciones supuestas, lento y muy lento aparecen con frecuencias similares.')
figure('usuarios_por_tipo.png','Figura 3. Usuarios atendidos por tipo, promedio por cajero en una réplica.')
heading('Análisis de escenarios y criterio de decisión',2)
para('Se adoptó un criterio operativo de espera media máxima de 5 minutos y utilización menor de 85%. La configuración actual de tres filas separadas no cumple el criterio de espera: 15,53 minutos en promedio, aunque la utilización es 77,3%. Se simuló la misma demanda total con una fila común FCFS y tres cajeros, y luego con una fila común y cuatro cajeros. La fila común reduce el desequilibrio: si un usuario tarda más, el siguiente puede avanzar a otro cajero libre.')
table(['Escenario','Espera media (min)','Utilización promedio','Decisión'],[['3 filas independientes',f'{summary["espera_prom_min"]:.2f}',f'{summary["utilizacion"]*100:.1f}%','No cumple espera ≤ 5 min'],['3 cajeros con fila común',f'{float(sc3["espera_prom_min"]):.2f}',f'{float(sc3["utilizacion"])*100:.1f}%','Cumple; recomendado'],['4 cajeros con fila común',f'{float(sc4["espera_prom_min"]):.2f}',f'{float(sc4["utilizacion"])*100:.1f}%','Cumple, menor espera con costo de equipo']])
figure('comparacion_escenarios.png','Figura 4. Comparación con demanda total constante y asignación FCFS.',width=6.3)
para('La estrategia aplicada al modelo consiste en centralizar la fila y asignar al siguiente usuario al primer cajero disponible. Con tres cajeros baja la espera estimada a 3,72 minutos, por debajo del umbral de 5 minutos. Por costo y capacidad, la decisión del grupo es no instalar un cuarto cajero inicialmente: primero se reorganiza el acceso con fila única, señalización y una prueba piloto; se reconsidera el cuarto equipo si los datos reales de la prueba superan 5 minutos de espera o 85% de utilización durante periodos representativos. El resultado depende de que el flujo pueda organizarse físicamente en fila común.')
heading('Conclusiones')
para('El sistema simulado es estable porque la carga promedio por cajero es inferior a su capacidad de servicio. Sin embargo, estabilidad no significa espera aceptable: las tres filas independientes produjeron una espera media cercana a 15,53 minutos. Los promedios de atención por cajero son prácticamente iguales; el mayor fue el del cajero 1 y el menor el del cajero 3.')
para('La estimación requirió 44 réplicas mediante convergencia del promedio acumulado. Eliminar 500 minutos iniciales corrigió la subestimación de espera causada por el arranque vacío. La fila común con los mismos tres cajeros cumple el criterio de espera fijado en este trabajo, por lo que se recomienda probar esta alternativa antes de invertir en una terminal adicional.')
para('Los resultados son condicionales a la división 27,5%/27,5% del grupo lento y muy lento y al cálculo de la llegada agregada ponderada. Deben actualizarse con los datos de clase o con observaciones reales antes de tomar una decisión definitiva para el centro comercial.')
heading('Anexo de reproducción')
para('El archivo Python genera las réplicas, los CSV y las figuras. En la carpeta del proyecto se incluyen instrucciones de ejecución, archivos de resultados y un guion breve para video. Este entorno no incluye Matplotlib; las gráficas PNG se construyeron con Pillow para mantener la ejecución reproducible sin instalaciones externas.')
doc.save(ROOT/'Apellido_Nombre_problemaParqueadero.docx')
