from common import MAX_USERS, RX_ADDRESSES, ImageReceiver, argument_parser

import gradio as gr


def create_ui(receiver):
    config = receiver.config
    with gr.Blocks(title="JSCC Iterative Receiver", analytics_enabled=False) as demo:
        gr.Markdown("# JSCC Iterative Receiver")
        with gr.Row():
            with gr.Column(scale=1):
                users = gr.Slider(1, MAX_USERS, value=config["num_users"], step=1, label="Users")
                iterations = gr.Slider(0, 10, value=config["num_iterations"], step=1, label="Iterations")
                address = gr.Textbox(value=config["address"], label="ZMQ PULL Address")
                directory = gr.Textbox(value=str(config["save_dir"]), label="Save Directory")
                width = gr.Number(value=config["width"], precision=0, label="Image Width")
                height = gr.Number(value=config["height"], precision=0, label="Image Height")
                cr = gr.Number(value=config["cr"], precision=0, label="CR")
                apply_button = gr.Button("Apply Config", variant="primary")
                status = gr.Textbox(value=receiver.status, label="Status")
            with gr.Column(scale=3):
                columns, images = [], []
                for row in range(2):
                    with gr.Row():
                        for index in range(row * 4, row * 4 + 4):
                            with gr.Column(visible=index < config["num_users"]) as column:
                                images.append(gr.Image(label=f"User {index + 1}", type="pil", interactive=False))
                                columns.append(column)

        def update_settings(count, loops, endpoint, path, image_width, image_height, compression):
            try:
                message = receiver.update(num_users=count, num_iterations=loops, address=endpoint,
                                          save_dir=path, width=image_width, height=image_height, cr=compression)
                return [message] + [gr.update(visible=index < count) for index in range(MAX_USERS)]
            except (ValueError, OSError) as error:
                return [str(error)] + [gr.update() for index in range(MAX_USERS)]

        def refresh():
            latest, message = receiver.snapshot()
            return latest + [message]

        apply_button.click(update_settings, [users, iterations, address, directory, width, height, cr],
                           [status] + columns)
        gr.Timer(1).tick(refresh, outputs=images + [status])
    return demo


def main():
    parser = argument_parser("Decode superimposed users with iterative interference cancellation.", web_port=7862)
    parser.add_argument("--addr", default=RX_ADDRESSES[0])
    args = parser.parse_args()
    receiver = ImageReceiver(args.checkpoint, [args.addr], iterative=True)
    demo = None
    try:
        demo = create_ui(receiver)
        receiver.start()
        demo.launch(server_name="0.0.0.0", server_port=args.web_port)
    finally:
        if demo is not None:
            demo.close()
        receiver.close()


if __name__ == "__main__":
    main()
