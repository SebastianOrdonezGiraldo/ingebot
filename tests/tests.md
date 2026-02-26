# Casos de Prueba Minimos (IngeBot)

> Ejecutar con `POST /chat?debug=true` para validar `visited` y `finalNode`.

| # | Input | Ruta esperada (`debug.visited`) | Nodo final | `useRag` | Expectativa general |
|---|---|---|---|---|---|
| 1 | `calendario academico` | `["a_acad_calendar"]` | `a_acad_calendar` | `false` | Respuesta breve con enlace de calendario academico. |
| 2 | `Necesito programacion de clases` | `["d_root","d_acad_1","d_acad_2","a_acad_schedule"]` | `a_acad_schedule` | `false` | Debe orientar a horarios/programacion. |
| 3 | `asignaturas del programa` | `["a_acad_subjects"]` | `a_acad_subjects` | `false` | Debe mencionar catalogo/oferta de asignaturas. |
| 4 | `matricula` | `["a_proc_enrollment"]` | `a_proc_enrollment` | `true` | Si hay evidencia suficiente, respuesta apoyada en RAG/Gemini; si no, fallback seguro. |
| 5 | `retiro de semestre` | `["a_proc_withdrawal"]` | `a_proc_withdrawal` | `true` | Debe orientar retiro/cancelacion sin detallar procesos sensibles. |
| 6 | `certificado de estudios` | `["a_proc_certificates"]` | `a_proc_certificates` | `true` | Debe orientar solicitud de certificados. |
| 7 | `correo institucional` | `["a_ti_email"]` | `a_ti_email` | `false` | Debe dar orientacion de correo y contacto TI. |
| 8 | `wifi eduroam` | `["a_ti_wifi"]` | `a_ti_wifi` | `false` | Debe orientar acceso WiFi institucional. |
| 9 | `aula virtual no carga` | `["a_ti_lms"]` | `a_ti_lms` | `true` | Debe responder sobre LMS; aplica flujo RAG/Gemini si hay evidencia suficiente. |
| 10 | `hola buenos dias` | `["d_root","d_macro_proc","d_macro_ti","a_routing_general"]` | `a_routing_general` | `false` | Debe indicar que no se clasifico y derivar a orientacion general. |

## Pruebas de sesion y reset

- Enviar primer mensaje sin `session_id`: debe regresar uno nuevo.
- Reusar `session_id` en mensajes siguientes: debe mantener contexto.
- Enviar `/menu` o `/start`: debe resetear contexto y responder menu base.
