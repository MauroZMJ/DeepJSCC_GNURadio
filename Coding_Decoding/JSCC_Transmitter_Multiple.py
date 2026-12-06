from common import (
    DEFAULT_CR, DEFAULT_IMAGE_DIR, MAX_USERS, TX_ADDRESS, ImageTransmitter,
    argument_parser, integer, resolve_path,
)


def main():
    parser = argument_parser("Encode and transmit multiple images as one averaged frame.")
    parser.add_argument("--addr", default=TX_ADDRESS)
    parser.add_argument("--image-dir", default=str(DEFAULT_IMAGE_DIR))
    parser.add_argument("--cr", type=int, choices=range(1, 65), default=DEFAULT_CR)
    parser.add_argument("-N", "--block", type=int, default=126)
    args = parser.parse_args()
    if args.block <= 0:
        parser.error("Block size must be positive.")
    transmitter = ImageTransmitter(args.checkpoint, args.addr)
    image_dir = resolve_path(args.image_dir)
    try:
        while True:
            response = input(f"Number of images (1-{MAX_USERS}, q to quit): ").strip()
            if response.lower() in {"q", "quit", "exit"}:
                break
            try:
                count = integer(int(response), 1, MAX_USERS, "Number of images")
                paths = []
                while len(paths) < count:
                    response = input(f"Image {len(paths) + 1}/{count} (q to quit): ").strip()
                    if response.lower() in {"q", "quit", "exit"}:
                        return
                    if not response:
                        continue
                    candidate = image_dir / response
                    if not candidate.is_file():
                        candidate = resolve_path(response)
                    if not candidate.is_file():
                        print(f"Image not found: {response}")
                        continue
                    paths.append(candidate)
                print(transmitter.send(paths, args.cr, args.block))
            except (ValueError, OSError, RuntimeError) as error:
                print(error)
    except (KeyboardInterrupt, EOFError):
        print("Transmitter stopped.")
    finally:
        transmitter.close()


if __name__ == "__main__":
    main()
