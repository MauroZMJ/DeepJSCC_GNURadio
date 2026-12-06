import threading

from common import (
    DEFAULT_CR, DEFAULT_IMAGE_DIR, MAX_USERS, PROJECT_DIR, TX_ADDRESS,
    ImageTransmitter, argument_parser, integer, list_images, resolve_path,
)

import gradio as gr


class Traversal:
    def __init__(self, transmitter):
        self.transmitter = transmitter
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.running = False
        self.next_batch = 0
        self.reset_requested = False

    def start(self, entries, count, cr, interval):
        count = integer(count, 1, MAX_USERS, "Users per batch")
        if not entries:
            yield "No images in library."
            return
        if interval < 0:
            yield "Interval cannot be negative."
            return
        with self.lock:
            already_running = self.running
            if not already_running:
                self.running = True
                self.reset_requested = False
                self.stop_event.clear()
        if already_running:
            yield "Transmission already running."
            return
        paths = [entry[0] for entry in entries]
        batch_count = (len(paths) + count - 1) // count
        try:
            while not self.stop_event.is_set():
                with self.lock:
                    index = self.next_batch
                if index >= batch_count:
                    with self.lock:
                        self.next_batch = 0
                    yield "All batches sent. Next start begins at Batch 1."
                    return
                yield f"Sending batch {index + 1}/{batch_count}..."
                if self.stop_event.is_set():
                    break
                message = self.transmitter.send(paths[index * count:(index + 1) * count], cr)
                with self.lock:
                    if not self.reset_requested:
                        self.next_batch = index + 1
                yield message
                if index + 1 < batch_count and self.stop_event.wait(interval):
                    break
            yield "Transmission stopped."
        except Exception as error:
            yield f"Transmission failed: {error}"
        finally:
            with self.lock:
                self.running = False

    def stop(self):
        self.stop_event.set()
        return "Stopping after the current frame; resume continues with the next batch."

    def reset(self):
        with self.lock:
            self.stop_event.set()
            self.reset_requested = True
            self.next_batch = 0
        return "Reset requested. The next start begins at Batch 1."


def create_ui(traversal, image_dir=DEFAULT_IMAGE_DIR):
    library = list_images(image_dir)
    with gr.Blocks(title="JSCC Sequential Transmitter", analytics_enabled=False) as demo:
        gr.Markdown("# JSCC Sequential Transmitter")
        entries = gr.State(library)
        with gr.Row():
            with gr.Column():
                directory = gr.Textbox(value=str(resolve_path(image_dir)), label="Image Directory")
                load_button = gr.Button("Load Library")
                gallery = gr.Gallery(value=library, columns=2, height=600, interactive=False, label="Image Library")
            with gr.Column():
                count = gr.Slider(1, MAX_USERS, value=2, step=1, label="Users per Batch")
                cr = gr.Slider(1, 64, value=DEFAULT_CR, step=1, label="CR")
                interval = gr.Number(value=5, minimum=0, label="Interval (seconds)")
                start_button = gr.Button("Start / Resume", variant="primary")
                stop_button = gr.Button("Stop")
                reset_button = gr.Button("Reset")
                status = gr.Textbox(label="Status")

        def load_library(path):
            try:
                images = list_images(path)
                return images, images, f"Loaded {len(images)} images."
            except ValueError as error:
                raise gr.Error(str(error)) from error

        load_button.click(load_library, [directory], [gallery, entries, status])
        start_button.click(traversal.start, [entries, count, cr, interval], [status], concurrency_limit=1)
        stop_button.click(traversal.stop, outputs=[status], queue=False)
        reset_button.click(traversal.reset, outputs=[status], queue=False)
    return demo


def main():
    parser = argument_parser("Transmit the image library in sequential batches.", web_port=7863)
    parser.add_argument("--addr", default=TX_ADDRESS)
    parser.add_argument("--image-dir", default=str(DEFAULT_IMAGE_DIR))
    args = parser.parse_args()
    transmitter = ImageTransmitter(args.checkpoint, args.addr)
    traversal = Traversal(transmitter)
    demo = None
    try:
        demo = create_ui(traversal, args.image_dir)
        demo.launch(server_name="0.0.0.0", server_port=args.web_port,
                    allowed_paths=[str(PROJECT_DIR), str(resolve_path(args.image_dir))])
    finally:
        traversal.stop()
        if demo is not None:
            demo.close()
        transmitter.close()


if __name__ == "__main__":
    main()
