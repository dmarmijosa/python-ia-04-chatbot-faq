# Chatbot local de preguntas frecuentes

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3670A0?logo=python&logoColor=ffdd54)](https://www.python.org/)
[![Pruebas con unittest](https://img.shields.io/badge/Pruebas-unittest-5B6472)](https://docs.python.org/3/library/unittest.html)

Pregunta en español por los servicios de una **biblioteca ficticia**. El bot
busca entre seis preguntas frecuentes y devuelve una respuesta escrita de
antemano. Cuando faltan coincidencias o hay empate, prefiere abstenerse.

## Ejecutar

Necesitas Python 3.11 o posterior. No hay dependencias, cuenta ni conexión.

```bash
python3 faq_chat.py "¿Cómo renuevo un préstamo?"
python3 faq_chat.py --explicar "¿Dónde imprimir documentos?"
python3 faq_chat.py "¿Cómo pago una hipoteca?"
python3 -m unittest discover -s tests -v
```

La primera consulta devuelve la respuesta de préstamo, la segunda muestra
los términos que justificaron la selección y la tercera indica que no hay
respuesta fiable. Una consulta sin coincidencias sale con estado 0;
una base inválida o inaccesible sale con estado 2.

## Estructura

- `faq_chat.py`: normalización, índice TF‑IDF y terminal.
- `data/faq.json`: base de ejemplo completamente ficticia.
- `tests/test_faq_chat.py`: recuperación, abstención, datos inválidos y terminal.
- [Guía práctica](docs/guia.md): algoritmo, límites y ejercicio para extenderlo.

No es un modelo generativo, no accede a internet y no almacena preguntas.
La similitud mide coincidencias de vocabulario, no la probabilidad de acierto.
