# Guía práctica: recuperación de preguntas frecuentes

## 1. Crear una base propia

Copia `data/faq.json` a otro fichero. Cada elemento de la lista necesita un
`id` único, `question` y `answer` no vacíos. Puedes añadir `keywords` como
lista de frases o palabras que un usuario podría emplear.

```json
[
  {
    "id": "armarios",
    "question": "¿Dónde están las taquillas?",
    "keywords": ["taquilla", "armario", "guardar", "mochila"],
    "answer": "En esta demo, las taquillas están junto a la entrada."
  }
]
```

Guarda ese ejemplo como `mi-faq.json`. Prueba:

```bash
python3 faq_chat.py --base mi-faq.json --explicar "¿Dónde guardar mi mochila?"
```

## 2. Cómo funciona

1. **Tokenizar.** Se minúscula, se quitan las marcas diacríticas, se separan
   las palabras y se eliminan algunas palabras muy frecuentes. Así,
   «PRÉSTAMO» y «préstamo» se comparan como `prestamo`. No se agrupan todas
   las flexiones; los sinónimos útiles se añaden como palabras clave.
2. **Ponderar.** Un documento es la pregunta más sus palabras clave.
   Se cuenta cada término en cada documento; su peso es
   `(1 + ln(frecuencia)) × (1 + ln((1 + N) / (1 + D)))`, donde `N` es
   el número de documentos y `D` los que contienen el término. Los
   términos que distinguen unas preguntas de otras reciben más peso.
3. **Comparar.** Normalizamos los vectores para que tengan longitud uno.
   El producto escalar de los pesos de términos compartidos es la
   similitud coseno. Un documento sin términos en común tiene similitud cero.
4. **Decidir.** Además de una similitud mínima de 0,28, exigimos cobertura
   de al menos el 45 % de los términos informativos distintos de la
   pregunta, dos términos compartidos si la consulta tiene dos o más
   términos informativos y diferencia de al menos 0,05 respecto al
   segundo candidato. Cuando solo existe un candidato, el segundo puntúa
   cero. Estos valores son heurísticas de la demo, no métricas calibradas.

## 3. Qué no puede hacer

La coincidencia no comprende negaciones, ironías, intención ni significado
de términos no incluidos. Una coincidencia aceptada puede ser incorrecta.
El bot no aprende de conversaciones ni genera respuestas. El índice solo
busca en preguntas y palabras clave; una respuesta larga no influye en la
selección. La búsqueda compara cada pregunta conocida y está pensada para
bases pequeñas. Evita introducir datos personales: aunque el programa no
guarde la pregunta, tu terminal puede conservarla en el historial.

## 4. Ejercicio

Añade la pregunta de las taquillas a la base principal copiada. Antes de
ajustar nada, escribe seis consultas: dos paráfrasis de taquillas, una de
salas, una de préstamos, una ambigua y una no relacionada. Asigna a mano
el identificador esperado o `ninguna`. Ejecuta con `--explicar` y compara
lo observado. Añade palabras clave solo si resuelven un caso. Conserva
consultas diferentes para verificar que el ajuste no empeoró la abstención
en falsos positivos. No midas la precisión solo en las mismas preguntas
con las que diseñaste las reglas.
