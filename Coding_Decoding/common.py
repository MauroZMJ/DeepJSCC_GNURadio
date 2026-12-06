import argparse
import os
import threading
from pathlib import Path

os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

import numpy as np
import torch
import zmq
from PIL import Image


PROJECT_DIR = Path(__file__).resolve().parent
DEFAULT_CHECKPOINT = Path.home() / "Desktop/JSCC_Radio/transmission/Final/model_ckpt/resnet_vit_dc.pt"
DEFAULT_IMAGE_DIR = PROJECT_DIR / "kodak"
CACHE_DIR = PROJECT_DIR / "cache"
DEFAULT_WIDTH = 768
DEFAULT_HEIGHT = 512
DEFAULT_CR = 24
MAX_USERS = 8
PERMUTE_GROUP_SIZE = 10
PERMUTE_SEED = 42
TX_ADDRESS = "tcp://127.0.0.1:5555"
RX_ADDRESSES = [f"tcp://127.0.0.1:{port}" for port in (5556, 5557, 5558, 5559, 5561, 5562, 5563, 5564)]
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff"}


def resolve_path(path):
    path = Path(path).expanduser()
    return path.resolve() if path.is_absolute() else (PROJECT_DIR / path).resolve()


def integer(value, minimum, maximum, name):
    if value is None or int(value) != value or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer in [{minimum}, {maximum}].")
    return int(value)


def validate_config(width, height, cr):
    width = integer(width, 128, 8192, "Width")
    height = integer(height, 128, 8192, "Height")
    cr = integer(cr, 1, 64, "CR")
    if width % 128 or height % 128:
        raise ValueError("Width and height must be multiples of 128 for this model.")
    return width, height, cr


def feature_shape(width, height, cr):
    return [1, cr * 4, height // 16, width // 16]


def book_length(width, height, cr):
    return (width // 16) * (height // 16) * (cr * 4)


def load_or_generate_permute_book(model, length, group_size=PERMUTE_GROUP_SIZE,
                                  seed=PERMUTE_SEED, save_dir=CACHE_DIR):
    directory = resolve_path(save_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"permute_book_len{length}_g{group_size}_s{seed}.pt"
    if path.is_file():
        data = torch.load(path, map_location="cpu", weights_only=True)
        return data["permute"], data["inverse"]
    permutations, inverses = model.construct_permute_book(length, group_size, seed)
    temporary = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    try:
        torch.save({"permute": permutations, "inverse": inverses}, temporary)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return permutations, inverses


def load_model(checkpoint):
    from model_definition import model_define

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return model_define(checkpoint=checkpoint).to(device), device


def load_image(path, device):
    with Image.open(resolve_path(path)) as image:
        image = image.convert("RGB")
        if image.width <= image.height:
            image = image.rotate(90, expand=True)
        image = image.resize((DEFAULT_WIDTH, DEFAULT_HEIGHT), Image.Resampling.BICUBIC)
        pixels = np.array(image, copy=True)
    return torch.from_numpy(pixels).permute(2, 0, 1).float().div(255).unsqueeze(0).to(device)


def list_images(directory):
    directory = resolve_path(directory)
    if not directory.is_dir():
        raise ValueError(f"Image directory not found: {directory}")
    return [(str(path), path.name) for path in sorted(directory.iterdir())
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS]


def power_constraint(symbols):
    energy = torch.sum(torch.square(torch.abs(symbols)))
    return symbols * (np.sqrt(len(symbols)) / torch.sqrt(energy))


def create_frame(symbols, block_size=126):
    if block_size <= 0:
        raise ValueError("Block size must be positive.")
    sync_head = np.array([complex(np.exp(-1j * np.pi * 25 * index * (index + 1) / 128))
                          for index in range(128)])
    barker = np.array([1, 1, 1, 1, 1, -1, -1, 1, 1, -1, 1, -1, 1])
    sync_tail = np.resize(barker, 1600).astype(np.complex64)
    frame = np.concatenate([sync_head, symbols, sync_tail]).astype(np.complex64)
    padding = (-len(frame)) % block_size
    return np.concatenate([frame, np.zeros(padding + block_size * 15, dtype=np.complex64)])


def parse_payload(message, width, height, cr):
    expected = book_length(width, height, cr) // 2
    item_size = np.dtype(np.complex64).itemsize
    if len(message) % item_size:
        raise ValueError(f"Payload is not aligned to complex64 ({item_size} bytes per sample).")
    if len(message) != expected * item_size:
        raise ValueError(f"Expected {expected} complex64 samples, got {len(message) // item_size}; "
                         "check CR, image dimensions and external frame extraction.")
    return np.frombuffer(message, dtype=np.complex64).copy()


def image_to_pil(image):
    image = image.detach().cpu().squeeze(0).clone()
    minimum, maximum = image.min(), image.max()
    image.clamp_(minimum, maximum).sub_(minimum).div_(max(float(maximum - minimum), 1e-5))
    pixels = image.mul(255).add_(0.5).clamp_(0, 255).permute(1, 2, 0).to(torch.uint8).numpy()
    return Image.fromarray(pixels)


def decode_users(symbols, model, snr, cr, width, height, permutations, inverses,
                 num_users, num_iterations):
    estimates = [torch.zeros_like(symbols) for index in range(num_users)]
    images = []
    with torch.inference_mode():
        for iteration in range(max(1, num_iterations)):
            images = []
            for user_index in range(num_users):
                residual = symbols.clone()
                if num_iterations:
                    for other_index in range(num_users):
                        if other_index != user_index:
                            residual = residual - estimates[other_index] / num_users
                image = model.receive_with_permute(
                    residual, snr, cr, feature_shape(width, height, cr), inverses[user_index]
                )
                if num_iterations:
                    estimates[user_index], _ = model.transmit_with_permute(
                        image, snr, cr, permutations[user_index]
                    )
                images.append(image.cpu())
    return images


class ImageTransmitter:
    def __init__(self, checkpoint=DEFAULT_CHECKPOINT, address=TX_ADDRESS):
        self.model, self.device = load_model(checkpoint)
        self.context = zmq.Context()
        self.socket = self.context.socket(zmq.PUSH)
        self.socket.setsockopt(zmq.LINGER, 1000)
        self.socket.setsockopt(zmq.SNDTIMEO, 3000)
        try:
            self.socket.bind(address)
        except Exception:
            self.socket.close(0)
            self.context.term()
            raise
        self.lock = threading.Lock()

    def send(self, paths, cr=DEFAULT_CR, block_size=126):
        integer(len(paths), 1, MAX_USERS, "Number of images")
        _, _, cr = validate_config(DEFAULT_WIDTH, DEFAULT_HEIGHT, cr)
        with self.lock, torch.inference_mode():
            permutations, _ = load_or_generate_permute_book(
                self.model, book_length(DEFAULT_WIDTH, DEFAULT_HEIGHT, cr)
            )
            snr = torch.full((1, 1), 10.0, device=self.device)
            encoded = []
            for index, path in enumerate(paths):
                image = load_image(path, self.device)
                symbols, _ = self.model.transmit_with_permute(image, snr, cr, permutations[index])
                encoded.append(power_constraint(symbols[0]))
            average = torch.mean(torch.stack(encoded, dim=0), dim=0)
            frame = create_frame(average.cpu().numpy(), block_size)
            try:
                self.socket.send(frame.tobytes())
            except zmq.Again as error:
                raise RuntimeError("Send timed out; check the external ZMQ PULL connection.") from error
        return f"Sent {len(paths)} images, CR={cr}, {len(frame)} complex64 frame samples."

    def close(self):
        with self.lock:
            self.socket.close()
            self.context.term()


class ImageReceiver:
    def __init__(self, checkpoint=DEFAULT_CHECKPOINT, addresses=None, iterative=False):
        self.model, self.device = load_model(checkpoint)
        self.iterative = iterative
        self.addresses = list(addresses or RX_ADDRESSES[:4])
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.thread = None
        self.images = [None] * MAX_USERS
        self.counters = [0] * MAX_USERS
        self.status = "Ready. Waiting for payloads."
        self.config = {
            "width": DEFAULT_WIDTH, "height": DEFAULT_HEIGHT, "cr": DEFAULT_CR,
            "num_users": 2, "num_iterations": 2, "active_ports": len(self.addresses),
            "address": self.addresses[0],
            "save_dir": PROJECT_DIR / ("received_images_iterative" if iterative else "received_images"),
        }

    def update(self, **changes):
        with self.lock:
            updated = {**self.config, **changes}
            updated["width"], updated["height"], updated["cr"] = validate_config(
                updated["width"], updated["height"], updated["cr"]
            )
            updated["num_users"] = integer(updated["num_users"], 1, MAX_USERS, "Users")
            updated["num_iterations"] = integer(updated["num_iterations"], 0, 10, "Iterations")
            updated["active_ports"] = integer(updated["active_ports"], 0, len(self.addresses), "Active ports")
            if not str(updated["save_dir"]).strip():
                raise ValueError("Save directory cannot be empty.")
            updated["save_dir"] = resolve_path(updated["save_dir"])
            updated["save_dir"].mkdir(parents=True, exist_ok=True)
            self.config = updated
        return "Settings updated."

    def snapshot(self):
        with self.lock:
            return list(self.images), self.status

    def reset_indices(self):
        with self.lock:
            self.counters = [0] * MAX_USERS
        return "Save indices reset."

    def delete_saved_images(self):
        with self.lock:
            directory = self.config["save_dir"]
            removed = 0
            if directory.is_dir():
                for path in directory.iterdir():
                    if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
                        path.unlink()
                        removed += 1
        return f"Deleted {removed} saved images."

    def start(self):
        self.thread = threading.Thread(target=self._receive, daemon=True)
        self.thread.start()

    def close(self):
        self.stop_event.set()
        if self.thread is not None:
            self.thread.join()

    def _save(self, images, indices, config):
        directory = config["save_dir"]
        if self.iterative:
            directory = directory / f"Iter_{config['num_iterations']}_Users_{config['num_users']}"
        converted = [image_to_pil(image) for image in images]
        with self.lock:
            directory.mkdir(parents=True, exist_ok=True)
            for image, index in zip(converted, indices):
                image.save(directory / f"port_{index}_idx_{self.counters[index]}.png")
                self.counters[index] += 1
                self.images[index] = image
            self.status = f"Decoded and saved {len(images)} image(s) to {directory}."

    def _receive(self):
        context = zmq.Context()
        sockets = []
        poller = zmq.Poller()
        connected_address = None
        last_parameters = None
        snr = torch.full((1, 1), 10.0, device=self.device)
        try:
            for address in self.addresses[:1] if self.iterative else self.addresses:
                socket = context.socket(zmq.PULL)
                sockets.append(socket)
                socket.connect(address)
                poller.register(socket, zmq.POLLIN)
                connected_address = address
            while not self.stop_event.is_set():
                with self.lock:
                    config = dict(self.config)
                width, height, cr = config["width"], config["height"], config["cr"]
                if self.iterative and connected_address != config["address"]:
                    sockets[0].disconnect(connected_address)
                    sockets[0].connect(config["address"])
                    connected_address = config["address"]
                if last_parameters != (width, height, cr):
                    permutations, inverses = load_or_generate_permute_book(
                        self.model, book_length(width, height, cr)
                    )
                    last_parameters = (width, height, cr)
                events = dict(poller.poll(100))
                for index, socket in enumerate(sockets):
                    if socket not in events:
                        continue
                    message = socket.recv()
                    if not self.iterative and index >= config["active_ports"]:
                        continue
                    try:
                        payload = parse_payload(message, width, height, cr)
                        symbols = torch.from_numpy(payload).unsqueeze(0).to(self.device)
                        if self.iterative:
                            images = decode_users(
                                symbols, self.model, snr, cr, width, height, permutations,
                                inverses, config["num_users"], config["num_iterations"]
                            )
                            indices = range(config["num_users"])
                        else:
                            with torch.inference_mode():
                                image = self.model.receive_with_permute(
                                    symbols, snr, cr, feature_shape(width, height, cr), inverses[index]
                                )
                            images, indices = [image], [index]
                        self._save(images, indices, config)
                    except Exception as error:
                        with self.lock:
                            self.status = f"Port {index + 1}: {error}"
                        print(self.status, flush=True)
        except Exception as error:
            with self.lock:
                self.status = f"Receiver stopped: {error}"
            print(self.status, flush=True)
        finally:
            for socket in sockets:
                socket.close(0)
            context.term()


def argument_parser(description, web_port=None):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--checkpoint", default=str(DEFAULT_CHECKPOINT))
    if web_port is not None:
        parser.add_argument("--web-port", type=int, default=web_port)
    return parser
