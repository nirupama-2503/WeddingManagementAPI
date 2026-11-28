
import os
import tempfile
import requests
import gradio as gr


def add_files_tab(token_state, api_request, api_base_url):

    def upload_file(token, event_id, uploaded_file):

        if not token:
            return "Please log in first."

        if event_id is None or uploaded_file is None:
            return "Please provide an event ID and select a file."

        with open(uploaded_file, "rb") as file:
            data, error = api_request(
                "POST",
                f"/files/events/{int(event_id)}",
                token=token,
                files={
                    "file": (
                        os.path.basename(uploaded_file),
                        file
                    )
                }
            )

        if error:
            return f"Upload failed: {error}"

        return data

    def get_event_files(token, event_id):

        if not token:
            return {"error": "Please log in first."}

        if event_id is None:
            return {"error": "Please enter an event ID."}

        data, error = api_request(
            "GET",
            f"/files/events/{int(event_id)}",
            token=token
        )

        return {"error": error} if error else data

    def download_file(token, file_id):

        if not token:
            return None, "Please log in first."

        if file_id is None:
            return None, "Please enter a file ID."

        try:
            response = requests.get(
                f"{api_base_url.rstrip('/')}/files/{int(file_id)}/download",
                headers={
                    "Authorization": f"Bearer {token}"
                },
                timeout=30
            )

            if not response.ok:
                return None, f"Download failed: {response.text}"

            filename = f"downloaded_file_{int(file_id)}"

            content_disposition = response.headers.get(
                "Content-Disposition", ""
            )

            if "filename=" in content_disposition:
                filename = (
                    content_disposition.split("filename=", 1)[1]
                    .strip()
                    .strip('"')
                )

            suffix = os.path.splitext(filename)[1]

            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=suffix
            ) as temp_file:
                temp_file.write(response.content)
                temp_path = temp_file.name

            return temp_path, "File downloaded successfully."

        except requests.RequestException as exc:
            return None, f"Download error: {str(exc)}"

    def delete_file(token, file_id):

        if not token:
            return "Please log in first."

        if file_id is None:
            return "Please enter a file ID."

        data, error = api_request(
            "DELETE",
            f"/files/{int(file_id)}",
            token=token
        )

        if error:
            return f"Delete failed: {error}"

        return data

    with gr.Tab("Files"):

        gr.Markdown("## Event File Management")

        with gr.Tab("Upload File"):

            upload_event_id = gr.Number(
                label="Event ID",
                precision=0
            )

            upload_input = gr.File(
                label="Select File",
                type="filepath"
            )

            upload_button = gr.Button(
                "Upload File",
                variant="primary"
            )

            upload_output = gr.JSON(
                label="Upload Result"
            )

            upload_button.click(
                fn=upload_file,
                inputs=[
                    token_state,
                    upload_event_id,
                    upload_input
                ],
                outputs=upload_output
            )

        with gr.Tab("View Event Files"):

            list_event_id = gr.Number(
                label="Event ID",
                precision=0
            )

            list_button = gr.Button("Load Files")

            files_output = gr.JSON(
                label="Event Files"
            )

            list_button.click(
                fn=get_event_files,
                inputs=[
                    token_state,
                    list_event_id
                ],
                outputs=files_output
            )

        with gr.Tab("Download File"):

            download_file_id = gr.Number(
                label="File ID",
                precision=0
            )

            download_button = gr.Button(
                "Download File",
                variant="primary"
            )

            download_output = gr.File(
                label="Downloaded File"
            )

            download_message = gr.Markdown()

            download_button.click(
                fn=download_file,
                inputs=[
                    token_state,
                    download_file_id
                ],
                outputs=[
                    download_output,
                    download_message
                ]
            )

        with gr.Tab("Delete File"):

            delete_file_id = gr.Number(
                label="File ID",
                precision=0
            )

            delete_button = gr.Button(
                "Delete File",
                variant="stop"
            )

            delete_output = gr.JSON(
                label="Delete Result"
            )

            delete_button.click(
                fn=delete_file,
                inputs=[
                    token_state,
                    delete_file_id
                ],
                outputs=delete_output
            )
