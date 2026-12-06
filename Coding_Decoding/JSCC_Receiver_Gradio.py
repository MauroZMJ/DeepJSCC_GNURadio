from common import MAX_USERS, RX_ADDRESSES, ImageReceiver, argument_parser

import gradio as gr


def create_ui(receiver):
    config = receiver.config
    with gr.Blocks(title="JSCC Receiver", analytics_enabled=False) as demo:
        gr.Markdown("# JSCC Receiver")
        with gr.Row():
            with gr.Column(scale=1):
                directory = gr.Textbox(value=str(config["save_dir"]), label="Save Directory")
                width = gr.Number(value=config["width"], precision=0, label="Image Width")
                height = gr.Number(value=config["height"], precision=0, label="Image Height")
                cr = gr.Number(value=config["cr"], precision=0, label="CR")
                active = gr.Slider(0, len(receiver.addresses), value=len(receiver.addresses), step=1,
                                   label="Active Decoding Ports (First N)")
                apply_button = gr.Button("Update Settings", variant="primary")
                reset_button = gr.Button("Reset Save Index")
                delete_button = gr.Button("Delete All Saved Images", variant="stop")
                status = gr.Textbox(value=receiver.status, label="Status")
            with gr.Column(scale=3):
                images = []
                for row in range((len(receiver.addresses) + 3) // 4):
                    with gr.Row():
                        for index in range(row * 4, min(row * 4 + 4, len(receiver.addresses))):
                            images.append(gr.Image(label=f"Port {index + 1}: {receiver.addresses[index]}",
                                                   type="pil", interactive=False))

        def update_settings(path, image_width, image_height, compression, active_ports):
            try:
                return receiver.update(save_dir=path, width=image_width, height=image_height,
                                       cr=compression, active_ports=active_ports)
            except (ValueError, OSError) as error:
                return str(error)

        def refresh():
            latest, message = receiver.snapshot()
            return latest[:len(receiver.addresses)] + [message]

        apply_button.click(update_settings, [directory, width, height, cr, active], [status])
        reset_button.click(receiver.reset_indices, outputs=[status])
        delete_button.click(receiver.delete_saved_images, outputs=[status])
        gr.Timer(1).tick(refresh, outputs=images + [status])
    return demo


def main():
    parser = argument_parser("Receive payloads on multiple ports and decode each user.", web_port=7861)
    parser.add_argument("--ports", nargs="+", default=RX_ADDRESSES[:4], help="ZMQ PULL addresses in user order")
    args = parser.parse_args()
    if not 1 <= len(args.ports) <= MAX_USERS:
        parser.error(f"Specify 1-{MAX_USERS} addresses.")
    receiver = ImageReceiver(args.checkpoint, args.ports)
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
