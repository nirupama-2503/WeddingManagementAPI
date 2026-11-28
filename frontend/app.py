
import os
import requests
import gradio as gr

from events_ui import add_events_tab
from expenses_ui import add_expenses_tab
from vendors_ui import add_vendors_tab
from files_ui import add_files_tab
from users_ui import add_users_tab


# -------------------------
# API Configuration
# -------------------------

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


# -------------------------
# Common API Request Helper
# -------------------------

def api_request(method, endpoint, token=None, **kwargs):

    url = f"{API_BASE_URL}{endpoint}"

    headers = kwargs.pop("headers", {})

    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            timeout=15,
            **kwargs
        )

        try:
            data = response.json()
        except ValueError:
            data = response.text

        if not response.ok:
            if isinstance(data, dict):
                error = data.get("detail", data)
            else:
                error = data

            return None, error

        return data, None

    except requests.RequestException as exc:
        return None, str(exc)


# -------------------------
# Authentication Functions
# -------------------------

def register_user(username, email, password):

    if not username or not email or not password:
        return "Please fill in all registration fields."

    data, error = api_request(
        "POST",
        "/auth/register",
        json={
            "username": username,
            "email": email,
            "password": password
        }
    )

    if error:
        return f"Registration failed: {error}"

    return "Registration successful. You can now log in."


def login_user(username, password):

    if not username or not password:
        return None, "Please enter your username and password."

    data, error = api_request(
        "POST",
        "/auth/login",
        data={
            "username": username,
            "password": password
        }
    )

    if error:
        return None, f"Login failed: {error}"

    token = data.get("access_token")

    if not token:
        return None, "Login response did not contain an access token."

    return token, "Login successful."


def get_profile(token):

    if not token:
        return "Please log in first."

    data, error = api_request(
        "GET",
        "/users/me",
        token=token
    )

    if error:
        return f"Could not load profile: {error}"

    return data


def logout_user():

    return None, "You have been logged out."


# -------------------------
# Guest Management Functions
# -------------------------

def create_guest(token, name, age, rsvp):

    if not token:
        return "Please log in first."

    if not name or age is None or rsvp is None:
        return "Please fill in all guest details."

    data, error = api_request(
        "POST",
        "/guest/",
        token=token,
        json={
            "name": name,
            "age": int(age),
            "rsvp": rsvp
        }
    )

    if error:
        return f"Could not create guest: {error}"

    return data


def get_guests(token):

    data, error = api_request(
        "GET",
        "/guest/",
        token=token
    )

    return {"error": error} if error else data


def get_single_guest(token, guest_id):

    if guest_id is None:
        return {"error": "Please enter a guest ID."}

    data, error = api_request(
        "GET",
        f"/guest/{int(guest_id)}",
        token=token
    )

    return {"error": error} if error else data


def update_guest(token, guest_id, name, age, rsvp):

    if not token:
        return "Please log in first."

    if guest_id is None:
        return "Please enter a guest ID."

    if not name or age is None or rsvp is None:
        return "Please fill in all guest details."

    data, error = api_request(
        "PUT",
        f"/guest/{int(guest_id)}",
        token=token,
        json={
            "name": name,
            "age": int(age),
            "rsvp": rsvp
        }
    )

    if error:
        return f"Could not update guest: {error}"

    return data


def delete_guest(token, guest_id):

    if not token:
        return "Please log in first."

    if guest_id is None:
        return "Please enter a guest ID."

    data, error = api_request(
        "DELETE",
        f"/guest/{int(guest_id)}",
        token=token
    )

    if error:
        return f"Could not delete guest: {error}"

    return data


def get_guest_events(token, guest_id):

    if guest_id is None:
        return {"error": "Please enter a guest ID."}

    data, error = api_request(
        "GET",
        f"/guest/{int(guest_id)}/events",
        token=token
    )

    return {"error": error} if error else data


def assign_guest_to_event(token, guest_id, event_id):

    if not token:
        return "Please log in first."

    if guest_id is None or event_id is None:
        return "Please enter both guest ID and event ID."

    data, error = api_request(
        "POST",
        f"/guest/{int(guest_id)}/events/{int(event_id)}",
        token=token
    )

    if error:
        return f"Could not assign guest: {error}"

    return data


# -------------------------
# Gradio Application
# -------------------------

with gr.Blocks(
    title="Wedding Management System"
) as app:

    token_state = gr.State(value=None)

    gr.Markdown(
        """
        # Wedding Management System

        Manage wedding events, guests, vendors, expenses and files
        through a simple interface connected to your FastAPI backend.
        """
    )

    with gr.Tabs():

        # -------------------------
        # Login
        # -------------------------

        with gr.Tab("Login"):

            gr.Markdown("## Login")

            login_username = gr.Textbox(
                label="Username"
            )

            login_password = gr.Textbox(
                label="Password",
                type="password"
            )

            login_button = gr.Button(
                "Login",
                variant="primary"
            )

            login_message = gr.Markdown()

            profile_button = gr.Button(
                "Load My Profile"
            )

            profile_output = gr.JSON(
                label="My Profile"
            )

            logout_button = gr.Button(
                "Logout",
                variant="stop"
            )

            login_button.click(
                fn=login_user,
                inputs=[
                    login_username,
                    login_password
                ],
                outputs=[
                    token_state,
                    login_message
                ]
            )

            profile_button.click(
                fn=get_profile,
                inputs=token_state,
                outputs=profile_output
            )

            logout_button.click(
                fn=logout_user,
                inputs=None,
                outputs=[
                    token_state,
                    login_message
                ]
            )

        # -------------------------
        # Registration
        # -------------------------

        with gr.Tab("Register"):

            gr.Markdown("## Create an Account")

            register_username = gr.Textbox(
                label="Username"
            )

            register_email = gr.Textbox(
                label="Email"
            )

            register_password = gr.Textbox(
                label="Password",
                type="password"
            )

            register_button = gr.Button(
                "Register",
                variant="primary"
            )

            register_message = gr.Markdown()

            register_button.click(
                fn=register_user,
                inputs=[
                    register_username,
                    register_email,
                    register_password
                ],
                outputs=register_message
            )

        # -------------------------
        # Guests
        # -------------------------

        with gr.Tab("Guests"):

            gr.Markdown("## Guest Management")

            with gr.Tabs():

                with gr.Tab("Add Guest"):

                    guest_name = gr.Textbox(
                        label="Guest Name"
                    )

                    guest_age = gr.Number(
                        label="Age",
                        precision=0
                    )

                    guest_rsvp = gr.Textbox(
                        label="RSVP Status"
                    )

                    add_guest_button = gr.Button(
                        "Add Guest",
                        variant="primary"
                    )

                    add_guest_output = gr.JSON(
                        label="Result"
                    )

                    add_guest_button.click(
                        fn=create_guest,
                        inputs=[
                            token_state,
                            guest_name,
                            guest_age,
                            guest_rsvp
                        ],
                        outputs=add_guest_output
                    )

                with gr.Tab("View Guests"):

                    load_guests_button = gr.Button(
                        "Load Guests"
                    )

                    guests_output = gr.JSON(
                        label="Guests"
                    )

                    load_guests_button.click(
                        fn=get_guests,
                        inputs=token_state,
                        outputs=guests_output
                    )

                with gr.Tab("View Single Guest"):

                    search_guest_id = gr.Number(
                        label="Guest ID",
                        precision=0
                    )

                    search_guest_button = gr.Button(
                        "Get Guest"
                    )

                    single_guest_output = gr.JSON(
                        label="Guest Details"
                    )

                    search_guest_button.click(
                        fn=get_single_guest,
                        inputs=[
                            token_state,
                            search_guest_id
                        ],
                        outputs=single_guest_output
                    )

                with gr.Tab("Update Guest"):

                    update_guest_id = gr.Number(
                        label="Guest ID",
                        precision=0
                    )

                    update_guest_name = gr.Textbox(
                        label="Guest Name"
                    )

                    update_guest_age = gr.Number(
                        label="Age",
                        precision=0
                    )

                    update_guest_rsvp = gr.Textbox(
                        label="RSVP Status"
                    )

                    update_guest_button = gr.Button(
                        "Update Guest",
                        variant="primary"
                    )

                    update_guest_output = gr.JSON(
                        label="Result"
                    )

                    update_guest_button.click(
                        fn=update_guest,
                        inputs=[
                            token_state,
                            update_guest_id,
                            update_guest_name,
                            update_guest_age,
                            update_guest_rsvp
                        ],
                        outputs=update_guest_output
                    )

                with gr.Tab("Delete Guest"):

                    delete_guest_id = gr.Number(
                        label="Guest ID",
                        precision=0
                    )

                    delete_guest_button = gr.Button(
                        "Delete Guest",
                        variant="stop"
                    )

                    delete_guest_output = gr.JSON(
                        label="Result"
                    )

                    delete_guest_button.click(
                        fn=delete_guest,
                        inputs=[
                            token_state,
                            delete_guest_id
                        ],
                        outputs=delete_guest_output
                    )

                with gr.Tab("Guest Events"):

                    guest_events_id = gr.Number(
                        label="Guest ID",
                        precision=0
                    )

                    guest_events_button = gr.Button(
                        "Load Guest Events"
                    )

                    guest_events_output = gr.JSON(
                        label="Assigned Events"
                    )

                    guest_events_button.click(
                        fn=get_guest_events,
                        inputs=[
                            token_state,
                            guest_events_id
                        ],
                        outputs=guest_events_output
                    )

                with gr.Tab("Assign Guest to Event"):

                    assign_guest_id = gr.Number(
                        label="Guest ID",
                        precision=0
                    )

                    assign_event_id = gr.Number(
                        label="Event ID",
                        precision=0
                    )

                    assign_guest_button = gr.Button(
                        "Assign Guest",
                        variant="primary"
                    )

                    assign_guest_output = gr.JSON(
                        label="Result"
                    )

                    assign_guest_button.click(
                        fn=assign_guest_to_event,
                        inputs=[
                            token_state,
                            assign_guest_id,
                            assign_event_id
                        ],
                        outputs=assign_guest_output
                    )

        # -------------------------
        # Events
        # -------------------------

        add_events_tab(token_state, api_request)

        # -------------------------
        # Expenses
        # -------------------------

        add_expenses_tab(token_state, api_request)

        # -------------------------
        # Vendors
        # -------------------------

        add_vendors_tab(token_state, api_request)

        # -------------------------
        # Files
        # -------------------------

        add_files_tab(
            token_state,
            api_request,
            API_BASE_URL
        )

        # -------------------------
        # User Management
        # -------------------------

        add_users_tab(token_state, api_request)


if __name__ == "__main__":
    app.launch()
