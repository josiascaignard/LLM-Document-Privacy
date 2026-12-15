# Prueba local en cinco minutos

Necesitas Python 3.12 o posterior y una copia del repositorio en Linux o macOS.
Desde la raíz del proyecto, instala la herramienta si aún no lo has hecho.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install .
```

## 1. Cuenta las coincidencias

Ejecuta los pasos en la misma terminal. El ejemplo usa una carpeta temporal
y datos ficticios. El filtro de correos está activo por defecto.

```bash
TOOL="$PWD/.venv/bin/llm-document-privacy"
DEMO="$(mktemp -d)"
cd "$DEMO"
printf 'Contacto Ana Pérez, RUT 12.345.678-5.\nCorreo ana@example.test\n' > entrada.txt
"$TOOL" entrada.txt --summary --detect rut
```

El resumen cuenta un RUT y un correo. El nombre sigue visible.

## 2. Oculta también el nombre

Guarda una expresión por línea en un archivo UTF-8. La opción `--terms`
recibe la ruta del archivo. Elige una salida nueva para cada exportación.

```bash
printf 'Ana Pérez\n' > terminos.txt
"$TOOL" entrada.txt borrador.txt --detect rut --terms terminos.txt
cat borrador.txt
```

Deberías ver este texto.

```text
Contacto [REDACTED], RUT [REDACTED].
Correo [REDACTED]
```

## 3. Prueba la restauración opcional

```bash
"$TOOL" entrada.txt fichas.txt --detect rut --terms terminos.txt --map mapa.json
"$TOOL" fichas.txt restaurado.txt --restore mapa.json
cmp entrada.txt restaurado.txt
```

En este ejemplo, `cmp` termina sin imprimir diferencias. La restauración
requiere un borrador sin editar y recupera el texto normalizado. Nunca envíes
el mapa al modelo. Contiene datos originales sin cifrar. Protege también la
lista de términos y el texto restaurado. Revisa el borrador completo antes
de compartirlo, incluso cuando el resumen marque cero.
