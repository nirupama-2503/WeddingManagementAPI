
import gradio as gr


def add_users_tab(token_state, api_request):

    # -------------------------
    # User API functions
    # -------------------------

    def get_users(token, role_filter, active_filter,
                  sort_by, sort_order, skip, limit):

        if not token:
            return {"error": "Please log in first."}

        params = {
            "sort_by": sort_by or "id",
            "sort_order": sort_order or "asc",
            "skip": int(skip or 0),
            "limit": int(limit or 10)
        }

        if role_filter:
            params["role"] = role_filter

        if active_filter != "All":
            params["is_active"] = active_filter == "Active"

        data, error = api_request(
            "GET",
            "/users/",
            token=token,
            params=params
        )

        return {"error": error} if error else data

    def update_user_role(token, user_id, new_role):

        if not token:
            return "Please log in first."

        if user_id is None or not new_role:
            return "Please enter the user ID and select a role."

        data, error = api_request(
            "PATCH",
            f"/users/{int(user_id)}/role",
            token=token,
            json={"role": new_role}
        )

        if error:
            return f"Could not update user role: {error}"

        return f"User {user_id} role updated to {new_role}."

    def update_user_status(token, user_id, new_status):

        if not token:
            return "Please log in first."

        if user_id is None or new_status not in ["Active", "Inactive"]:
            return "Please enter the user ID and select an account status."

        data, error = api_request(
            "PATCH",
            f"/users/{int(user_id)}/status",
            token=token,
            json={"is_active": new_status == "Active"}
        )

        if error:
            return f"Could not update account status: {error}"

        return f"User {user_id} account status updated to {new_status}."

    # -------------------------
    # User Management Interface
    # -------------------------

    with gr.Tab("User Management"):

        gr.Markdown("## User Management")

        gr.Markdown(
            "Administrator access is required for these operations."
        )

        with gr.Tab("View Users"):

            with gr.Row():

                role_filter = gr.Dropdown(
                    choices=["", "admin", "user"],
                    value="",
                    label="Filter by Role"
                )

                active_filter = gr.Dropdown(
                    choices=["All", "Active", "Inactive"],
                    value="All",
                    label="Filter by Account Status"
                )

            with gr.Row():

                user_sort_by = gr.Dropdown(
                    choices=["id", "role"],
                    value="id",
                    label="Sort By"
                )

                user_sort_order = gr.Dropdown(
                    choices=["asc", "desc"],
                    value="asc",
                    label="Sort Order"
                )

            with gr.Row():

                user_skip = gr.Number(
                    label="Skip",
                    value=0,
                    precision=0
                )

                user_limit = gr.Number(
                    label="Limit",
                    value=10,
                    precision=0
                )

            load_users_button = gr.Button(
                "Load Users",
                variant="primary"
            )

            users_output = gr.JSON(
                label="Registered Users"
            )

            load_users_button.click(
                fn=get_users,
                inputs=[
                    token_state,
                    role_filter,
                    active_filter,
                    user_sort_by,
                    user_sort_order,
                    user_skip,
                    user_limit
                ],
                outputs=users_output
            )

        with gr.Tab("Update User Role"):

            user_role_id = gr.Number(
                label="User ID",
                precision=0
            )

            new_user_role = gr.Dropdown(
                choices=["admin", "user"],
                label="New Role"
            )

            update_role_button = gr.Button(
                "Update Role",
                variant="primary"
            )

            update_role_message = gr.Markdown()

            update_role_button.click(
                fn=update_user_role,
                inputs=[
                    token_state,
                    user_role_id,
                    new_user_role
                ],
                outputs=update_role_message
            )

        with gr.Tab("Update Account Status"):

            user_status_id = gr.Number(
                label="User ID",
                precision=0
            )

            new_user_status = gr.Dropdown(
                choices=["Active", "Inactive"],
                label="New Account Status"
            )

            update_status_button = gr.Button(
                "Update Account Status",
                variant="primary"
            )

            update_status_message = gr.Markdown()

            update_status_button.click(
                fn=update_user_status,
                inputs=[
                    token_state,
                    user_status_id,
                    new_user_status
                ],
                outputs=update_status_message
            )
