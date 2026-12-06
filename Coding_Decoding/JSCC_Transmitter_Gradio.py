from common import (
    DEFAULT_CR, DEFAULT_IMAGE_DIR, MAX_USERS, PROJECT_DIR, TX_ADDRESS,
    ImageTransmitter, argument_parser, list_images, resolve_path,
)

import gradio as gr


def create_ui(transmitter, image_dir=DEFAULT_IMAGE_DIR):
    library = list_images(image_dir)
    with gr.Blocks(title="JSCC Transmitter", analytics_enabled=False) as demo:
        gr.Markdown("# JSCC Transmitter")
        assignments = gr.State([None] * MAX_USERS)
        active_slot = gr.State(0)
        library_state = gr.State(library)
        with gr.Row():
            with gr.Column(scale=1):
                directory = gr.Textbox(value=str(resolve_path(image_dir)), label="Image Directory")
                load_button = gr.Button("Load Library")
                gallery = gr.Gallery(value=library, label="Select an image for the active slot",
                                     columns=2, allow_preview=False, interactive=False, height=600)
            with gr.Column(scale=2):
                num_users = gr.Slider(1, MAX_USERS, value=1, step=1, label="Number of Users")
                cr = gr.Slider(1, 64, value=DEFAULT_CR, step=1, label="CR")
                status = gr.Textbox(value="Select images for each active slot.", label="Status")
                columns, images, select_buttons, clear_buttons = [], [], [], []
                for row in range(4):
                    with gr.Row():
                        for index in range(row * 2, row * 2 + 2):
                            with gr.Column(visible=index == 0) as column:
                                with gr.Row():
                                    select = gr.Button(f"Set Tx_{index + 1}")
                                    clear = gr.Button("Clear")
                                image = gr.Image(label=f"Tx_{index + 1}", interactive=False, height=240)
                                columns.append(column)
                                images.append(image)
                                select_buttons.append(select)
                                clear_buttons.append(clear)
                send_button = gr.Button("Send Composition", variant="primary")

        slot_outputs = [component for pair in zip(columns, images) for component in pair]

        def update_slots(count, paths, active):
            updates = []
            for index in range(MAX_USERS):
                label = f"Tx_{index + 1}" + (" [ACTIVE]" if index == active else "")
                updates.extend([gr.update(visible=index < count), gr.update(value=paths[index], label=label)])
            return updates

        def load_library(path):
            try:
                entries = list_images(path)
                return entries, entries, f"Loaded {len(entries)} images."
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def assign_image(entries, paths, active, count, event: gr.SelectData):
            paths = list(paths)
            active = min(active, int(count) - 1)
            paths[active] = entries[event.index][0]
            if active + 1 < count and paths[active + 1] is None:
                active += 1
            return [paths, active] + update_slots(count, paths, active)

        def select_slot(index, count, paths):
            return [index] + update_slots(count, paths, index)

        def clear_slot(index, count, paths, active):
            paths = list(paths)
            paths[index] = None
            return [paths] + update_slots(count, paths, active)

        def send_images(count, paths, cr_value):
            paths = paths[:int(count)]
            if any(path is None for path in paths):
                return "Assign an image to every active slot before sending."
            try:
                return transmitter.send(paths, cr_value)
            except Exception as error:
                return str(error)

        load_button.click(load_library, [directory], [gallery, library_state, status])
        num_users.change(update_slots, [num_users, assignments, active_slot], slot_outputs)
        gallery.select(assign_image, [library_state, assignments, active_slot, num_users],
                       [assignments, active_slot] + slot_outputs)
        for index in range(MAX_USERS):
            slot = gr.State(index)
            select_buttons[index].click(select_slot, [slot, num_users, assignments],
                                        [active_slot] + slot_outputs)
            clear_buttons[index].click(clear_slot, [slot, num_users, assignments, active_slot],
                                       [assignments] + slot_outputs)
        send_button.click(send_images, [num_users, assignments, cr], [status], concurrency_limit=1)
    return demo


def main():
    parser = argument_parser("JSCC image composition transmitter.", web_port=7860)
    parser.add_argument("--addr", default=TX_ADDRESS)
    parser.add_argument("--image-dir", default=str(DEFAULT_IMAGE_DIR))
    args = parser.parse_args()
    transmitter = ImageTransmitter(args.checkpoint, args.addr)
    demo = None
    try:
        demo = create_ui(transmitter, args.image_dir)
        demo.launch(server_name="0.0.0.0", server_port=args.web_port,
                    allowed_paths=[str(PROJECT_DIR), str(resolve_path(args.image_dir))])
    finally:
        if demo is not None:
            demo.close()
        transmitter.close()


if __name__ == "__main__":
    main()
