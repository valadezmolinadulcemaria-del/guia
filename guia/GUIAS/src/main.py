import flet as ft
import requests
import json
import threading


# --- Configuración del modelo Ollama ---
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5:3b"


def send_to_model(prompt: str) -> str:
    """
    Envía `prompt` al endpoint Ollama local y devuelve la respuesta textual.
    Evita el modo streaming para simplificar el parseo de la respuesta.
    """
    try:
        payload = {"model": MODEL, "prompt": prompt, "stream": False}
        r = requests.post(OLLAMA_URL, json=payload, timeout=60)

        if not r.ok:
            return f"Error del modelo: {r.status_code} - {r.text}"

        try:
            j = r.json()
        except ValueError:
            # Si no es JSON, devolver texto crudo
            return r.text

        # Ollama (sin stream) devuelve típicamente {"model":..., "response":"texto", ...}
        if isinstance(j, dict):
            if "response" in j:
                return j["response"]
            for k in ("text", "output", "result"):
                if k in j:
                    return j[k]
            return json.dumps(j)

        return str(j)

    except requests.exceptions.RequestException as ex:
        return f"Error de conexión con Ollama: {ex}"
    except Exception as ex:
        return f"Excepción: {ex}"


def main(page: ft.Page):
    # --- Configuración visual de la ventana ---
    page.title = "Chat en Modo Quiosco"
    page.window_full_screen = True
    page.bgcolor = ft.Colors.WHITE
    page.padding = 20

    # --- Contenedor principal del chat ---
    chat_messages = ft.Column(
        scroll=ft.ScrollMode.ADAPTIVE,
        expand=True
    )

    # --- Campo de texto + botón ---
    message_field = ft.TextField(
        hint_text="Escribe tu mensaje...",
        expand=True,
        autofocus=True,
        on_submit=lambda e: on_send_message()
    )

    def show_error(msg: str):
        page.snack_bar = ft.SnackBar(ft.Text(msg), open=True)
        page.update()

    # --- Lógica de envío ---
    def on_send_message(e=None):
        user_text = message_field.value.strip()
        if not user_text:
            return

        # Mostrar mensaje del usuario
        chat_messages.controls.append(ft.Text(f"Tú: {user_text}"))
        message_field.value = ""
        page.update()

        # Placeholder para respuesta de IA
        response_message = ft.Text("IA: (generando...)", italic=True)
        chat_messages.controls.append(response_message)
        page.update()

        # Ejecutar la llamada en un hilo para no bloquear la UI
        def worker():
            model_reply = send_to_model(user_text)
            response_message.value = f"IA: {model_reply}"
            response_message.italic = False
            page.update()

        threading.Thread(target=worker, daemon=True).start()

    send_button = ft.IconButton(
        icon=ft.Icons.SEND,
        on_click=on_send_message
    )

    # --- Estructura final ---
    page.add(
        ft.Column(
            expand=True,
            controls=[
                ft.Text("Chat en Modo Quiosco", size=24, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                ft.Container(
                    content=chat_messages,
                    border_radius=10,
                    bgcolor=ft.Colors.GREY_100,
                    padding=10,
                    expand=True,
                ),
                ft.Row(
                    controls=[message_field, send_button],
                ),
            ],
        )
    )


# --- Ejecutar aplicación Flet ---
if __name__ == "__main__":
    ft.app(target=main)
