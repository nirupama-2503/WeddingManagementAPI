
import gradio as gr


def add_vendors_tab(token_state, api_request):

    # -------------------------
    # Vendor API functions
    # -------------------------

    def get_vendors(
        token, service_type, status_filter,
        sort_by, sort_order, skip, limit
    ):
        if not token:
            return {"error": "Please log in first."}

        params = {
            "sort_by": sort_by or "vendor_name",
            "sort_order": sort_order or "asc",
            "skip": int(skip or 0),
            "limit": int(limit or 10)
        }

        if service_type:
            params["service_type"] = service_type

        if status_filter:
            params["status"] = status_filter

        data, error = api_request(
            "GET",
            "/vendors/",
            token=token,
            params=params
        )

        return {"error": error} if error else data

    def get_single_vendor(token, vendor_id):
        if not token:
            return {"error": "Please log in first."}

        if vendor_id is None:
            return {"error": "Please enter a vendor ID."}

        data, error = api_request(
            "GET",
            f"/vendors/{int(vendor_id)}",
            token=token
        )

        return {"error": error} if error else data

    def create_vendor(
        token, vendor_name, service_type,
        contact_info, cost, status
    ):
        if not token:
            return "Please log in first."

        if not all([
            vendor_name, service_type, contact_info,
            cost is not None, status
        ]):
            return "Please fill in all vendor details."

        payload = {
            "vendor_name": vendor_name,
            "service_type": service_type,
            "contact_info": contact_info,
            "cost": float(cost),
            "status": status
        }

        data, error = api_request(
            "POST",
            "/vendors/",
            token=token,
            json=payload
        )

        if error:
            return f"Could not create vendor: {error}"

        return f"Vendor created successfully! Vendor ID: {data['id']}"

    def update_vendor(
        token, vendor_id, vendor_name,
        service_type, contact_info, cost, status
    ):
        if not token:
            return "Please log in first."

        if vendor_id is None:
            return "Please enter a vendor ID."

        if not all([
            vendor_name, service_type, contact_info,
            cost is not None, status
        ]):
            return "Please fill in all vendor details."

        payload = {
            "vendor_name": vendor_name,
            "service_type": service_type,
            "contact_info": contact_info,
            "cost": float(cost),
            "status": status
        }

        data, error = api_request(
            "PUT",
            f"/vendors/{int(vendor_id)}",
            token=token,
            json=payload
        )

        if error:
            return f"Could not update vendor: {error}"

        return f"Vendor {vendor_id} updated successfully."

    def delete_vendor(token, vendor_id):
        if not token:
            return "Please log in first."

        if vendor_id is None:
            return "Please enter a vendor ID."

        data, error = api_request(
            "DELETE",
            f"/vendors/{int(vendor_id)}",
            token=token
        )

        if error:
            return f"Could not delete vendor: {error}"

        return "Vendor deleted successfully."

    # -------------------------
    # Vendor-event assignment functions
    # -------------------------

    def assign_vendor_to_event(token, vendor_id, event_id, cost):
        if not token:
            return "Please log in first."

        if vendor_id is None or event_id is None or cost is None:
            return "Please enter vendor ID, event ID and cost."

        payload = {
            "vendor_id": int(vendor_id),
            "event_id": int(event_id),
            "cost": float(cost)
        }

        data, error = api_request(
            "POST",
            "/vendors/assign-event",
            token=token,
            json=payload
        )

        if error:
            return f"Could not assign vendor: {error}"

        return (
            "Vendor assigned successfully!\n\n"
            f"Assignment ID: {data.get('assignment_id')}"
        )

    def get_event_vendors(
        token, event_id, service_type,
        sort_by, sort_order, skip, limit
    ):
        if not token:
            return {"error": "Please log in first."}

        if event_id is None:
            return {"error": "Please enter an event ID."}

        params = {
            "sort_by": sort_by or "vendor_name",
            "sort_order": sort_order or "asc",
            "skip": int(skip or 0),
            "limit": int(limit or 10)
        }

        if service_type:
            params["service_type"] = service_type

        data, error = api_request(
            "GET",
            f"/vendors/events/{int(event_id)}/vendors",
            token=token,
            params=params
        )

        return {"error": error} if error else data

    def update_assignment_cost(token, assignment_id, cost):
        if not token:
            return "Please log in first."

        if assignment_id is None or cost is None:
            return "Please enter assignment ID and new cost."

        data, error = api_request(
            "PUT",
            f"/vendors/assignments/{int(assignment_id)}/cost",
            token=token,
            json={"cost": float(cost)}
        )

        if error:
            return f"Could not update assignment cost: {error}"

        return f"Assignment {assignment_id} cost updated successfully."

    def delete_assignment(token, assignment_id):
        if not token:
            return "Please log in first."

        if assignment_id is None:
            return "Please enter an assignment ID."

        data, error = api_request(
            "DELETE",
            f"/vendors/assignments/{int(assignment_id)}",
            token=token
        )

        if error:
            return f"Could not remove assignment: {error}"

        return "Vendor assignment removed successfully."

    # -------------------------
    # Vendors Interface
    # -------------------------

    with gr.Tab("Vendors"):

        gr.Markdown("## Vendor Management")

        with gr.Tab("View Vendors"):

            with gr.Row():
                vendor_service_filter = gr.Textbox(
                    label="Filter by Service Type"
                )

                vendor_status_filter = gr.Textbox(
                    label="Filter by Status"
                )

            with gr.Row():
                vendor_sort_by = gr.Dropdown(
                    choices=["vendor_name", "cost"],
                    value="vendor_name",
                    label="Sort By"
                )

                vendor_sort_order = gr.Dropdown(
                    choices=["asc", "desc"],
                    value="asc",
                    label="Sort Order"
                )

            with gr.Row():
                vendor_skip = gr.Number(
                    label="Skip",
                    value=0,
                    precision=0
                )

                vendor_limit = gr.Number(
                    label="Limit",
                    value=10,
                    precision=0
                )

            load_vendors_button = gr.Button(
                "Load Vendors",
                variant="primary"
            )

            vendors_output = gr.JSON(label="Vendors")

            load_vendors_button.click(
                fn=get_vendors,
                inputs=[
                    token_state,
                    vendor_service_filter,
                    vendor_status_filter,
                    vendor_sort_by,
                    vendor_sort_order,
                    vendor_skip,
                    vendor_limit
                ],
                outputs=vendors_output
            )

            gr.Markdown("### Find Individual Vendor")

            search_vendor_id = gr.Number(
                label="Vendor ID",
                precision=0
            )

            search_vendor_button = gr.Button("Find Vendor")

            single_vendor_output = gr.JSON(
                label="Vendor Details"
            )

            search_vendor_button.click(
                fn=get_single_vendor,
                inputs=[token_state, search_vendor_id],
                outputs=single_vendor_output
            )

        with gr.Tab("Add Vendor"):

            new_vendor_name = gr.Textbox(label="Vendor Name")
            new_vendor_service = gr.Textbox(label="Service Type")
            new_vendor_contact = gr.Textbox(label="Contact Information")
            new_vendor_cost = gr.Number(label="Cost", precision=2)
            new_vendor_status = gr.Textbox(label="Status")

            create_vendor_button = gr.Button(
                "Create Vendor",
                variant="primary"
            )

            create_vendor_message = gr.Markdown()

            create_vendor_button.click(
                fn=create_vendor,
                inputs=[
                    token_state,
                    new_vendor_name,
                    new_vendor_service,
                    new_vendor_contact,
                    new_vendor_cost,
                    new_vendor_status
                ],
                outputs=create_vendor_message
            )

        with gr.Tab("Update Vendor"):

            update_vendor_id = gr.Number(
                label="Vendor ID",
                precision=0
            )

            update_vendor_name = gr.Textbox(label="Updated Vendor Name")
            update_vendor_service = gr.Textbox(label="Updated Service Type")
            update_vendor_contact = gr.Textbox(label="Updated Contact Information")
            update_vendor_cost = gr.Number(label="Updated Cost", precision=2)
            update_vendor_status = gr.Textbox(label="Updated Status")

            update_vendor_button = gr.Button(
                "Update Vendor",
                variant="primary"
            )

            update_vendor_message = gr.Markdown()

            update_vendor_button.click(
                fn=update_vendor,
                inputs=[
                    token_state,
                    update_vendor_id,
                    update_vendor_name,
                    update_vendor_service,
                    update_vendor_contact,
                    update_vendor_cost,
                    update_vendor_status
                ],
                outputs=update_vendor_message
            )

        with gr.Tab("Delete Vendor"):

            gr.Markdown(
                "Only administrators can delete vendors."
            )

            delete_vendor_id = gr.Number(
                label="Vendor ID",
                precision=0
            )

            delete_vendor_button = gr.Button(
                "Delete Vendor",
                variant="stop"
            )

            delete_vendor_message = gr.Markdown()

            delete_vendor_button.click(
                fn=delete_vendor,
                inputs=[token_state, delete_vendor_id],
                outputs=delete_vendor_message
            )

        with gr.Tab("Assign Vendor to Event"):

            assign_vendor_id = gr.Number(
                label="Vendor ID",
                precision=0
            )

            assign_vendor_event_id = gr.Number(
                label="Event ID",
                precision=0
            )

            assign_vendor_cost = gr.Number(
                label="Assignment Cost",
                precision=2
            )

            assign_vendor_button = gr.Button(
                "Assign Vendor",
                variant="primary"
            )

            assign_vendor_message = gr.Markdown()

            assign_vendor_button.click(
                fn=assign_vendor_to_event,
                inputs=[
                    token_state,
                    assign_vendor_id,
                    assign_vendor_event_id,
                    assign_vendor_cost
                ],
                outputs=assign_vendor_message
            )

        with gr.Tab("View Event Vendors"):

            event_vendor_event_id = gr.Number(
                label="Event ID",
                precision=0
            )

            event_vendor_service_filter = gr.Textbox(
                label="Filter by Service Type"
            )

            with gr.Row():
                event_vendor_sort_by = gr.Dropdown(
                    choices=["vendor_name", "cost"],
                    value="vendor_name",
                    label="Sort By"
                )

                event_vendor_sort_order = gr.Dropdown(
                    choices=["asc", "desc"],
                    value="asc",
                    label="Sort Order"
                )

            with gr.Row():
                event_vendor_skip = gr.Number(
                    label="Skip",
                    value=0,
                    precision=0
                )

                event_vendor_limit = gr.Number(
                    label="Limit",
                    value=10,
                    precision=0
                )

            load_event_vendors_button = gr.Button(
                "Load Event Vendors",
                variant="primary"
            )

            event_vendors_output = gr.JSON(
                label="Vendors Assigned to Event"
            )

            load_event_vendors_button.click(
                fn=get_event_vendors,
                inputs=[
                    token_state,
                    event_vendor_event_id,
                    event_vendor_service_filter,
                    event_vendor_sort_by,
                    event_vendor_sort_order,
                    event_vendor_skip,
                    event_vendor_limit
                ],
                outputs=event_vendors_output
            )

        with gr.Tab("Update Assignment Cost"):

            assignment_cost_id = gr.Number(
                label="Assignment ID",
                precision=0
            )

            assignment_new_cost = gr.Number(
                label="New Cost",
                precision=2
            )

            update_assignment_button = gr.Button(
                "Update Assignment Cost",
                variant="primary"
            )

            update_assignment_message = gr.Markdown()

            update_assignment_button.click(
                fn=update_assignment_cost,
                inputs=[
                    token_state,
                    assignment_cost_id,
                    assignment_new_cost
                ],
                outputs=update_assignment_message
            )

        with gr.Tab("Remove Vendor Assignment"):

            gr.Markdown(
                "Only administrators can remove vendor assignments."
            )

            delete_assignment_id = gr.Number(
                label="Assignment ID",
                precision=0
            )

            delete_assignment_button = gr.Button(
                "Remove Assignment",
                variant="stop"
            )

            delete_assignment_message = gr.Markdown()

            delete_assignment_button.click(
                fn=delete_assignment,
                inputs=[
                    token_state,
                    delete_assignment_id
                ],
                outputs=delete_assignment_message
            )
