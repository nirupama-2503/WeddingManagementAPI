
import gradio as gr


def add_events_tab(token_state, api_request):

    # -------------------------
    # Event API functions
    # -------------------------

    def get_events(token, status_filter, sort_order, skip, limit):
        if not token:
            return {"error": "Please log in first."}

        params = {
            "skip": int(skip or 0),
            "limit": int(limit or 10),
            "sort_order": sort_order or "asc"
        }

        if status_filter:
            params["status"] = status_filter

        data, error = api_request(
            "GET",
            "/events/",
            token=token,
            params=params
        )

        return {"error": error} if error else data

    def get_single_event(token, event_id):
        if not token:
            return {"error": "Please log in first."}

        if event_id is None:
            return {"error": "Please enter an event ID."}

        data, error = api_request(
            "GET",
            f"/events/{int(event_id)}",
            token=token
        )

        return {"error": error} if error else data

    def create_event(
        token, event_name, date, time, venue, description, status
    ):
        if not token:
            return "Please log in first."

        if not all([event_name, date, time, venue, description, status]):
            return "Please fill in all event details."

        payload = {
            "event_name": event_name,
            "date": date,
            "time": time,
            "venue": venue,
            "description": description,
            "status": status
        }

        data, error = api_request(
            "POST",
            "/events/",
            token=token,
            json=payload
        )

        if error:
            return f"Could not create event: {error}"

        return f"Event created successfully! Event ID: {data['id']}"

    def update_event(
        token, event_id, event_name, date, time, venue, description, status
    ):
        if not token:
            return "Please log in first."

        if event_id is None:
            return "Please enter an event ID."

        if not all([event_name, date, time, venue, description, status]):
            return "Please fill in all event details."

        payload = {
            "event_name": event_name,
            "date": date,
            "time": time,
            "venue": venue,
            "description": description,
            "status": status
        }

        data, error = api_request(
            "PUT",
            f"/events/{int(event_id)}",
            token=token,
            json=payload
        )

        if error:
            return f"Could not update event: {error}"

        return f"Event {event_id} updated successfully."

    def update_event_status(token, event_id, new_status):
        if not token:
            return "Please log in first."

        if event_id is None or not new_status:
            return "Please enter the event ID and new status."

        data, error = api_request(
            "PATCH",
            f"/events/{int(event_id)}",
            token=token,
            json={"status": new_status}
        )

        if error:
            return f"Could not update event status: {error}"

        return f"Event {event_id} status updated successfully."

    def delete_event(token, event_id):
        if not token:
            return "Please log in first."

        if event_id is None:
            return "Please enter an event ID."

        data, error = api_request(
            "DELETE",
            f"/events/{int(event_id)}",
            token=token
        )

        if error:
            return f"Could not delete event: {error}"

        return "Event deleted successfully."

    def get_event_guests(token, event_id, skip, limit):
        if not token:
            return {"error": "Please log in first."}

        if event_id is None:
            return {"error": "Please enter an event ID."}

        data, error = api_request(
            "GET",
            f"/events/{int(event_id)}/guests",
            token=token,
            params={
                "skip": int(skip or 0),
                "limit": int(limit or 10)
            }
        )

        return {"error": error} if error else data

    def get_event_expenses(token, event_id, skip, limit):
        if not token:
            return {"error": "Please log in first."}

        if event_id is None:
            return {"error": "Please enter an event ID."}

        data, error = api_request(
            "GET",
            f"/events/{int(event_id)}/expenses",
            token=token,
            params={
                "skip": int(skip or 0),
                "limit": int(limit or 10)
            }
        )

        return {"error": error} if error else data

    # -------------------------
    # Events Interface
    # -------------------------

    with gr.Tab("Events"):

        gr.Markdown("## Event Management")

        with gr.Tab("View Events"):

            with gr.Row():
                event_filter = gr.Textbox(
                    label="Filter by Status",
                    placeholder="Enter a status or leave blank"
                )

                event_sort_order = gr.Dropdown(
                    choices=["asc", "desc"],
                    value="asc",
                    label="Sort Order"
                )

            with gr.Row():
                event_skip = gr.Number(
                    label="Skip",
                    value=0,
                    precision=0
                )

                event_limit = gr.Number(
                    label="Limit",
                    value=10,
                    precision=0
                )

            load_events_button = gr.Button(
                "Load Events",
                variant="primary"
            )

            events_output = gr.JSON(label="Events")

            load_events_button.click(
                fn=get_events,
                inputs=[
                    token_state,
                    event_filter,
                    event_sort_order,
                    event_skip,
                    event_limit
                ],
                outputs=events_output
            )

            gr.Markdown("### Find Individual Event")

            search_event_id = gr.Number(
                label="Event ID",
                precision=0
            )

            search_event_button = gr.Button("Find Event")

            single_event_output = gr.JSON(label="Event Details")

            search_event_button.click(
                fn=get_single_event,
                inputs=[token_state, search_event_id],
                outputs=single_event_output
            )

        with gr.Tab("Add Event"):

            new_event_name = gr.Textbox(label="Event Name")
            new_event_date = gr.Textbox(
                label="Date",
                placeholder="Enter date in the format expected by your API"
            )
            new_event_time = gr.Textbox(label="Time")
            new_event_venue = gr.Textbox(label="Venue")
            new_event_description = gr.Textbox(
                label="Description",
                lines=3
            )
            new_event_status = gr.Textbox(label="Status")

            create_event_button = gr.Button(
                "Create Event",
                variant="primary"
            )

            create_event_status = gr.Markdown()

            create_event_button.click(
                fn=create_event,
                inputs=[
                    token_state,
                    new_event_name,
                    new_event_date,
                    new_event_time,
                    new_event_venue,
                    new_event_description,
                    new_event_status
                ],
                outputs=create_event_status
            )

        with gr.Tab("Update Event"):

            update_event_id = gr.Number(
                label="Event ID",
                precision=0
            )

            update_event_name = gr.Textbox(label="Updated Event Name")
            update_event_date = gr.Textbox(label="Updated Date")
            update_event_time = gr.Textbox(label="Updated Time")
            update_event_venue = gr.Textbox(label="Updated Venue")
            update_event_description = gr.Textbox(
                label="Updated Description",
                lines=3
            )
            update_event_status_field = gr.Textbox(
                label="Updated Status"
            )

            update_event_button = gr.Button(
                "Update Event",
                variant="primary"
            )

            update_event_message = gr.Markdown()

            update_event_button.click(
                fn=update_event,
                inputs=[
                    token_state,
                    update_event_id,
                    update_event_name,
                    update_event_date,
                    update_event_time,
                    update_event_venue,
                    update_event_description,
                    update_event_status_field
                ],
                outputs=update_event_message
            )

        with gr.Tab("Change Event Status"):

            status_event_id = gr.Number(
                label="Event ID",
                precision=0
            )

            new_status = gr.Textbox(label="New Status")

            update_status_button = gr.Button(
                "Change Status",
                variant="primary"
            )

            update_status_message = gr.Markdown()

            update_status_button.click(
                fn=update_event_status,
                inputs=[
                    token_state,
                    status_event_id,
                    new_status
                ],
                outputs=update_status_message
            )

        with gr.Tab("Delete Event"):

            gr.Markdown(
                "Only administrators can delete events."
            )

            delete_event_id = gr.Number(
                label="Event ID",
                precision=0
            )

            delete_event_button = gr.Button(
                "Delete Event",
                variant="stop"
            )

            delete_event_message = gr.Markdown()

            delete_event_button.click(
                fn=delete_event,
                inputs=[token_state, delete_event_id],
                outputs=delete_event_message
            )

        with gr.Tab("Event Guests"):

            event_guests_id = gr.Number(
                label="Event ID",
                precision=0
            )

            with gr.Row():
                event_guests_skip = gr.Number(
                    label="Skip",
                    value=0,
                    precision=0
                )

                event_guests_limit = gr.Number(
                    label="Limit",
                    value=10,
                    precision=0
                )

            load_event_guests_button = gr.Button(
                "Load Event Guests",
                variant="primary"
            )

            event_guests_output = gr.JSON(
                label="Guests Associated with Event"
            )

            load_event_guests_button.click(
                fn=get_event_guests,
                inputs=[
                    token_state,
                    event_guests_id,
                    event_guests_skip,
                    event_guests_limit
                ],
                outputs=event_guests_output
            )

        with gr.Tab("Event Expenses"):

            event_expenses_id = gr.Number(
                label="Event ID",
                precision=0
            )

            with gr.Row():
                event_expenses_skip = gr.Number(
                    label="Skip",
                    value=0,
                    precision=0
                )

                event_expenses_limit = gr.Number(
                    label="Limit",
                    value=10,
                    precision=0
                )

            load_event_expenses_button = gr.Button(
                "Load Event Expenses",
                variant="primary"
            )

            event_expenses_output = gr.JSON(
                label="Expenses Associated with Event"
            )

            load_event_expenses_button.click(
                fn=get_event_expenses,
                inputs=[
                    token_state,
                    event_expenses_id,
                    event_expenses_skip,
                    event_expenses_limit
                ],
                outputs=event_expenses_output
            )
