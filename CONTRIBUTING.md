# Contributing / Cómo contribuir

Use fictional inputs only. Do not attach client files, private token maps,
screenshots of real documents or logs containing private paths. To report
a missed match, provide a short synthetic example, expected output, version
and operating system. For a sensitive issue, use GitHub private reporting
if available. Keep private details out of public issues.

Usa únicamente datos ficticios. Nunca adjuntes documentos reales, mapas
privados, capturas de datos personales ni rutas privadas. Para informar de
una detección fallida incluye un ejemplo inventado, el resultado esperado,
la versión y el sistema operativo. No publiques detalles confidenciales.

## Local checks / Pruebas locales

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python -m unittest discover
.venv/bin/python examples/demo.py
```

For parser changes, add a synthetic source and verify the original stays
unchanged. For new detectors, cover both matches and near misses. Run the
installation again after changes to test the installed package in the demo.

Para cambios de lectura comprueba que el original siga intacto. Para cada
detector prueba coincidencias y casos similares que no deberían coincidir.
Reinstala el paquete antes de probar la demostración con cambios.
