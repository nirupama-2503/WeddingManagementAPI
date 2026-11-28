
import gradio as gr


def add_expenses_tab(token_state, api_request):

    # -------------------------
    # Expense API functions
    # -------------------------

    def get_expenses(
        token, category, status_filter, sort_by, sort_order, skip, limit
    ):
        if not token:
            return {"error": "Please log in first."}

        params = {
            "sort_by": sort_by or "date",
            "sort_order": sort_order or "asc",
            "skip": int(skip or 0),
            "limit": int(limit or 10)
        }

        if category:
            params["category"] = category

        if status_filter:
            params["status"] = status_filter

        data, error = api_request(
            "GET",
            "/expenses/",
            token=token,
            params=params
        )

        return {"error": error} if error else data

    def get_single_expense(token, expense_id):
        if not token:
            return {"error": "Please log in first."}

        if expense_id is None:
            return {"error": "Please enter an expense ID."}

        data, error = api_request(
            "GET",
            f"/expenses/{int(expense_id)}",
            token=token
        )

        return {"error": error} if error else data

    def get_total_expenses(token):
        if not token:
            return {"error": "Please log in first."}

        data, error = api_request(
            "GET",
            "/expenses/total",
            token=token
        )

        return {"error": error} if error else data

    def create_expense(
        token, purpose, amount, category, date, status, event_id
    ):
        if not token:
            return "Please log in first."

        if not all([
            purpose, amount is not None, category,
            date, status, event_id is not None
        ]):
            return "Please fill in all expense details."

        payload = {
            "purpose": purpose,
            "amount": float(amount),
            "category": category,
            "date": date,
            "status": status,
            "event_id": int(event_id)
        }

        data, error = api_request(
            "POST",
            "/expenses/",
            token=token,
            json=payload
        )

        if error:
            return f"Could not create expense: {error}"

        return f"Expense created successfully! Expense ID: {data['id']}"

    def update_expense(
        token, expense_id, purpose, amount,
        category, date, status, event_id
    ):
        if not token:
            return "Please log in first."

        if expense_id is None:
            return "Please enter an expense ID."

        if not all([
            purpose, amount is not None, category,
            date, status, event_id is not None
        ]):
            return "Please fill in all expense details."

        payload = {
            "purpose": purpose,
            "amount": float(amount),
            "category": category,
            "date": date,
            "status": status,
            "event_id": int(event_id)
        }

        data, error = api_request(
            "PUT",
            f"/expenses/{int(expense_id)}",
            token=token,
            json=payload
        )

        if error:
            return f"Could not update expense: {error}"

        return f"Expense {expense_id} updated successfully."

    def delete_expense(token, expense_id):
        if not token:
            return "Please log in first."

        if expense_id is None:
            return "Please enter an expense ID."

        data, error = api_request(
            "DELETE",
            f"/expenses/{int(expense_id)}",
            token=token
        )

        if error:
            return f"Could not delete expense: {error}"

        return "Expense deleted successfully."

    # -------------------------
    # Expenses Interface
    # -------------------------

    with gr.Tab("Expenses"):

        gr.Markdown("## Expense Management")

        with gr.Tab("View Expenses"):

            with gr.Row():
                expense_category_filter = gr.Textbox(
                    label="Filter by Category",
                    placeholder="Leave blank to show all"
                )

                expense_status_filter = gr.Textbox(
                    label="Filter by Status",
                    placeholder="Leave blank to show all"
                )

            with gr.Row():
                expense_sort_by = gr.Dropdown(
                    choices=["date", "amount"],
                    value="date",
                    label="Sort By"
                )

                expense_sort_order = gr.Dropdown(
                    choices=["asc", "desc"],
                    value="asc",
                    label="Sort Order"
                )

            with gr.Row():
                expense_skip = gr.Number(
                    label="Skip",
                    value=0,
                    precision=0
                )

                expense_limit = gr.Number(
                    label="Limit",
                    value=10,
                    precision=0
                )

            load_expenses_button = gr.Button(
                "Load Expenses",
                variant="primary"
            )

            expenses_output = gr.JSON(label="Expenses")

            load_expenses_button.click(
                fn=get_expenses,
                inputs=[
                    token_state,
                    expense_category_filter,
                    expense_status_filter,
                    expense_sort_by,
                    expense_sort_order,
                    expense_skip,
                    expense_limit
                ],
                outputs=expenses_output
            )

            gr.Markdown("### Find Individual Expense")

            search_expense_id = gr.Number(
                label="Expense ID",
                precision=0
            )

            search_expense_button = gr.Button("Find Expense")

            single_expense_output = gr.JSON(
                label="Expense Details"
            )

            search_expense_button.click(
                fn=get_single_expense,
                inputs=[
                    token_state,
                    search_expense_id
                ],
                outputs=single_expense_output
            )

        with gr.Tab("Add Expense"):

            new_expense_purpose = gr.Textbox(
                label="Purpose"
            )

            new_expense_amount = gr.Number(
                label="Amount",
                precision=2
            )

            new_expense_category = gr.Textbox(
                label="Category"
            )

            new_expense_date = gr.Textbox(
                label="Date",
                placeholder="Enter date in the format expected by your API"
            )

            new_expense_status = gr.Textbox(
                label="Status"
            )

            new_expense_event_id = gr.Number(
                label="Event ID",
                precision=0
            )

            create_expense_button = gr.Button(
                "Create Expense",
                variant="primary"
            )

            create_expense_message = gr.Markdown()

            create_expense_button.click(
                fn=create_expense,
                inputs=[
                    token_state,
                    new_expense_purpose,
                    new_expense_amount,
                    new_expense_category,
                    new_expense_date,
                    new_expense_status,
                    new_expense_event_id
                ],
                outputs=create_expense_message
            )

        with gr.Tab("Update Expense"):

            update_expense_id = gr.Number(
                label="Expense ID",
                precision=0
            )

            update_expense_purpose = gr.Textbox(
                label="Updated Purpose"
            )

            update_expense_amount = gr.Number(
                label="Updated Amount",
                precision=2
            )

            update_expense_category = gr.Textbox(
                label="Updated Category"
            )

            update_expense_date = gr.Textbox(
                label="Updated Date"
            )

            update_expense_status = gr.Textbox(
                label="Updated Status"
            )

            update_expense_event_id = gr.Number(
                label="Updated Event ID",
                precision=0
            )

            update_expense_button = gr.Button(
                "Update Expense",
                variant="primary"
            )

            update_expense_message = gr.Markdown()

            update_expense_button.click(
                fn=update_expense,
                inputs=[
                    token_state,
                    update_expense_id,
                    update_expense_purpose,
                    update_expense_amount,
                    update_expense_category,
                    update_expense_date,
                    update_expense_status,
                    update_expense_event_id
                ],
                outputs=update_expense_message
            )

        with gr.Tab("Delete Expense"):

            gr.Markdown(
                "Only administrators can delete expenses."
            )

            delete_expense_id = gr.Number(
                label="Expense ID",
                precision=0
            )

            delete_expense_button = gr.Button(
                "Delete Expense",
                variant="stop"
            )

            delete_expense_message = gr.Markdown()

            delete_expense_button.click(
                fn=delete_expense,
                inputs=[
                    token_state,
                    delete_expense_id
                ],
                outputs=delete_expense_message
            )

        with gr.Tab("Expense Summary"):

            gr.Markdown(
                "### View the total recorded expenses"
            )

            total_expenses_button = gr.Button(
                "Get Total Expenses",
                variant="primary"
            )

            total_expenses_output = gr.JSON(
                label="Expense Summary"
            )

            total_expenses_button.click(
                fn=get_total_expenses,
                inputs=[token_state],
                outputs=total_expenses_output
            )
