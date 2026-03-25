# App Web - Exchange AI Draft (Tema Cubigel)

Este documento describe la aplicacion web moderna ubicada en la carpeta app y su identidad visual alineada con Cubigel.

## Objetivo

- Ofrecer una experiencia moderna, clara y profesional para gestion de correos.
- Mantener coherencia con la web corporativa (paleta, contraste y tono visual).
- Conservar arquitectura limpia: API en servidor y UI en frontend estatico.

## Stack

- Backend: FastAPI en app/web_server.py
- Frontend: HTML + CSS + JavaScript en app/static/
- Integraciones: Exchange (servicio interno) y Ollama (generacion de borradores)

## Estructura

- app/web_server.py
- app/static/index.html
- app/static/styles.css
- app/static/app.js

## Paleta corporativa aplicada

- Verde Cubigel: #00a651
- Naranja Cubigel: #f49600
- Verde oscuro: #006b33
- Verde claro: #e6f7ee
- Naranja claro: #fff3e0
- Negro header: #1a1a1a
- Gris fondo: #f5f5f5

## Criterios de diseno

- Header oscuro con acento naranja para identidad de marca.
- Fondos claros para lectura comoda y jerarquia visual.
- Estados activos en verde para acciones principales.
- Acciones de envio en naranja para diferenciacion semantica.
- Interfaz responsive para escritorio y movil.

## Logo corporativo

- El header ya usa logos oficiales descargados desde la web corporativa:
   - app/static/brand/logo_huayi.png
   - app/static/brand/logo_cubigel.png
- Si en el futuro cambian, solo reemplaza esos archivos manteniendo el mismo nombre.

## Arranque en local (puerto 9080)

1. Inicia el backend web:
   .venv\\Scripts\\python.exe -m uvicorn app.web_server:app --host 127.0.0.1 --port 9080 --reload
2. Abre en navegador:
   http://127.0.0.1:9080

## Arranque de IA (Ollama)

1. Inicia Ollama manualmente:
   ollama serve
2. Descarga el modelo (una sola vez):
   ollama pull llama3.1:8b

Opcional en este repositorio:
1. Script: tools/start_ollama.ps1
2. VS Code Tasks: start-ollama y pull-ollama-model

## Flujo funcional

1. Cargar bandeja de entrada.
2. Elegir buzón activo desde el selector (si hay varios perfiles en .env).
3. Seleccionar correo para ver detalle.
4. Generar borrador con IA (Ollama).
5. Editar y guardar en borradores o enviar.

## Multi-buzón por .env

- Define `EXCHANGE_MAILBOXES_JSON` con una lista de perfiles.
- Define `EXCHANGE_ACTIVE_MAILBOX` para el buzón inicial.
- La app muestra en cabecera el buzón y usuario activos.
- Todas las operaciones (inbox, detalle, draft y envío) usan el buzón seleccionado.

## Recomendaciones de mantenimiento UI

- Mantener la paleta corporativa como variables CSS en styles.css.
- Evitar mezclar logica de negocio en app.js; consumir solo API del backend.
- Añadir componentes nuevos siguiendo contraste y consistencia tipografica.
