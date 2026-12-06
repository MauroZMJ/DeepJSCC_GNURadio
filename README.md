<div align="center">

# DeepJSCC × GNU Radio × USRP

**From an image in your browser to an OFDM wireless link.**

An open-source library for bringing Deep Joint Source–Channel Coding (DeepJSCC) to GNU Radio and USRP platforms.

**Python neural codecs · ZeroMQ interfaces · OFDM transport · Gradio demos**

[Install](#installation) · [Run the simulation](#run-your-first-image-transmission) · [Architecture](#architecture) · [Use USRP hardware](#move-to-real-wireless-transmission)

</div>

> **A practical path from simulation to radio:** set up the environments once, start three GNU Radio flowgraphs and two Python apps, then select an image and send it from your browser. The single-machine simulation requires no USRP hardware.

| Prototype in the browser | Keep the codec in Python | Bring the link to hardware |
| :--- | :--- | :--- |
| Select sample images, send them, and inspect reconstructed images in two Gradio pages. | Run PyTorch inference independently of GNU Radio, with CUDA when available or CPU otherwise. | Use OFDM flowgraphs for both simulation and real USRP transmission, with the same Python-side ZeroMQ interface. |

The key design choice is **decoupling neural coding from radio transport**. The encoder and decoder stay in Python; GNU Radio handles OFDM transmission, reception, synchronization, and payload recovery. ZeroMQ (ZMQ) carries complex symbols across the boundary, so codec development and radio-link development can proceed independently.

## Installation

The commands below use Windows PowerShell. Replace the example repository and checkpoint paths with your own locations.

### 1. Install radioconda

Install [radioconda](https://github.com/ryanvolz/radioconda), which provides the GNU Radio software environment. Follow its platform-specific installation instructions, activate the installed environment, and verify that GNU Radio Companion opens:

```powershell
gnuradio-companion
```

The included flowgraphs were saved with GNU Radio **3.10.7.0**; the custom module requires GNU Radio **3.10**. Use the radioconda environment for GNU Radio and custom-module installation.

### 2. Install the custom GNU Radio module

Build and install [`gr-customModule`](gr-customModule/) into the active radioconda environment. See its [installation README](gr-customModule/README.md) for the module's build instructions, including the Conda-specific CMake configuration.

For PowerShell, the equivalent Conda build uses a fresh build directory:

```powershell
Set-Location "/home/zhangmaojun/Desktop/JSCC_Radio/transmission/Final/DeepJSCC_GNURadio/gr-customModule"
cmake -S . -B build-radioconda -G Ninja -DCMAKE_INSTALL_PREFIX="$env:CONDA_PREFIX" -DCMAKE_PREFIX_PATH="$env:CONDA_PREFIX" -DLIB_SUFFIX=""
cmake --build build-radioconda
cmake --build build-radioconda --target install
```

CMake, Ninja, and a compatible C/C++ compiler must be available in the build shell. After installation, check the Python bindings in the same environment:

```powershell
python -c "from gnuradio import customModule; print('customModule is ready')"
```

Restart GNU Radio Companion after installation so it discovers the custom blocks.

### 3. Set up the Python codec environment

Use a separate Python **3.10+** environment for the neural codec and Gradio apps. This environment does not need GNU Radio or UHD: all communication with the transport layer goes through ZeroMQ.

Run the following in a separate PowerShell terminal with your chosen Python interpreter:

```powershell
Set-Location "/home/zhangmaojun/Desktop/JSCC_Radio/transmission/Final/DeepJSCC_GNURadio/Coding_Decoding"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

For GPU inference, install a PyTorch build compatible with your CUDA setup. The apps automatically use CUDA when available and otherwise use CPU.

### 4. Prepare the trained checkpoint and receiver block

Download the trained JSCC model checkpoint **`resnet_vit_dc.pt`** from [JSCC_Radio on ModelScope](https://modelscope.cn/models/zmjcc1/JSCC_Radio/files). Model weights are hosted separately and are not included in this checkout. Save the checkpoint locally and use the same file for both Python apps. Pass its location explicitly using `--checkpoint`, as shown below; the built-in default points to the original developer's local directory.

In GNU Radio Companion, open [`Simulation_Platform/OFDM_Receiver_Block.grc`](Simulation_Platform/OFDM_Receiver_Block.grc) and choose **Generate** to register the receiver hierarchy, whose block ID is `new_hier`. Reload the block library or restart Companion if it is not discovered. This is a one-time preparation step before opening `rx_v4.grc` on a fresh installation.

You are ready to try the complete link when the custom module imports, the receiver hierarchy is available, and the checkpoint is accessible.

## Run your first image transmission

**Start with the single-machine simulation:** it exercises the Python codecs and GNU Radio OFDM chain without connecting a USRP.

### 1. Start the three simulation flowgraphs

In the radioconda environment, open GNU Radio Companion:

```powershell
Set-Location "/home/zhangmaojun/Desktop/JSCC_Radio/transmission/Final/DeepJSCC_GNURadio/Simulation_Platform"
gnuradio-companion
```

Open each of these files, then **Generate and Execute** each flowgraph. Keep all three running:

| Flowgraph | Role |
| :--- | :--- |
| [`tx.grc`](Simulation_Platform/tx.grc) | Receives Python encoder symbols over ZMQ and produces the OFDM waveform. |
| [`wireless_channel.grc`](Simulation_Platform/wireless_channel.grc) | Passes the waveform through a simulated channel on the same machine. |
| [`rx_v4.grc`](Simulation_Platform/rx_v4.grc) | Receives the waveform, performs OFDM reception, and returns recovered payloads over ZMQ. |

The simulation flowgraphs use ZMQ in place of USRP input/output; the USRP blocks in these flowgraphs are disabled. The channel starts with zero added noise, zero frequency offset, and unity taps, providing a simple baseline for the first transmission.

### 2. Start the two Python web apps

Open **two separate terminals**, activate the Python environment in each, and run the apps from `Coding_Decoding`. Use the same checkpoint for both.

**Terminal A — transmitter**

```powershell
Set-Location "/home/zhangmaojun/Desktop/JSCC_Radio/transmission/Final/DeepJSCC_GNURadio/Coding_Decoding"
.\.venv\Scripts\Activate.ps1
python JSCC_Transmitter_Gradio.py --checkpoint "D:\models\resnet_vit_dc.pt"
```

**Terminal B — receiver**

```powershell
Set-Location "/home/zhangmaojun/Desktop/JSCC_Radio/transmission/Final/DeepJSCC_GNURadio/Coding_Decoding"
.\.venv\Scripts\Activate.ps1
python JSCC_Receiver_Gradio.py --checkpoint "D:\models\resnet_vit_dc.pt" --ports tcp://127.0.0.1:5556
```

The receiver command selects the single output port provided by `rx_v4.grc`. Without `--ports`, the app listens on four ports by default, which is useful for other receiver configurations.

### 3. Open the pages, select an image, and send

| Page | Local URL | What you do |
| :--- | :--- | :--- |
| **Transmitter** | [http://127.0.0.1:7860](http://127.0.0.1:7860) | Select an image and send its encoded symbols. |
| **Receiver** | [http://127.0.0.1:7861](http://127.0.0.1:7861) | Watch the reconstructed image appear and inspect receiver status. |

1. Open both pages in your browser after the apps finish loading.
2. Keep **Number of Users = 1** for the first demo. Keep **CR = 24** at the transmitter and receiver, and retain the receiver's **768 × 512** image dimensions. Ensure the GRC receiver's `cr` also matches.
3. Click **Set Tx_1**, then choose an image from the gallery. The included `kodak/` library contains 24 sample images.
4. Click **Send Composition**.
5. View the reconstructed image on the receiver page. Images are also saved under `Coding_Decoding/received_images/` by default.

> **The complete demo loop:** select → encode → OFDM transmit → simulated channel → OFDM receive → decode → view. Once the processes are running, each new image is sent from the browser without restarting the chain.

## Architecture

**One Python codec interface, two transport platforms.** Blue nodes represent Python inference, orange nodes represent GNU Radio processing, and green nodes represent the channel or radio hardware.

```mermaid
flowchart TB
    subgraph CODEC["Python codec layer · PyTorch + Gradio"]
        direction LR
        INPUT["Select an image<br/>Transmitter web UI"] --> ENC["DeepJSCC encoder<br/>Python / CPU or CUDA"]
        DEC["DeepJSCC decoder<br/>Python / CPU or CUDA"] --> OUTPUT["Reconstructed image<br/>Receiver web UI"]
    end

    subgraph SIM["Simulation_Platform · single machine"]
        direction LR
        STX["tx.grc<br/>OFDM transmitter"] -->|"ZMQ :5580"| CHANNEL["wireless_channel.grc<br/>Simulated channel"]
        CHANNEL -->|"ZMQ :5581"| SRX["rx_v4.grc<br/>OFDM receiver"]
    end

    subgraph REAL["Real_Platform · real wireless transmission"]
        direction LR
        RTX["tx.grc<br/>OFDM transmitter"] --> USRPTX["USRP TX"]
        USRPTX -->|"Over the air"| USRPRX["USRP RX"]
        USRPRX --> RRX["rx_v4.grc<br/>OFDM receiver"]
    end

    ENC -->|"ZMQ :5555 · framed complex symbols"| STX
    SRX -->|"ZMQ :5556 · recovered payload"| DEC
    ENC -->|"ZMQ :5555 · framed complex symbols"| RTX
    RRX -->|"ZMQ :5556 · recovered payload"| DEC

    classDef python fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef radio fill:#ffedd5,stroke:#ea580c,color:#431407
    classDef channel fill:#dcfce7,stroke:#16a34a,color:#14532d
    class INPUT,ENC,DEC,OUTPUT python
    class STX,SRX,RTX,RRX radio
    class CHANNEL,USRPTX,USRPRX channel
```

Choose one transport platform per run. Both use ports `5555` and `5556` at the Python boundary, so run them separately with the default configuration.

The Python transmitter binds a **ZMQ PUSH** socket on `5555`; GNU Radio connects a **PULL** source. On reception, GNU Radio binds a **PUSH** sink on `5556`, and the Python decoder connects a **PULL** socket. Symbols are exchanged as raw `complex64` data. The transmitter sends framed symbols; the receiver app expects one complete, extracted payload per message.

This separation keeps neural inference in a familiar Python workflow while making the OFDM chain inspectable and configurable in GNU Radio Companion. You can test the codec through a simulated channel, then use the hardware flowgraphs with the same Python apps and ZMQ endpoints.

## Move to real wireless transmission

[`Real_Platform/`](Real_Platform/) contains the GRC flowgraphs for actual USRP transmission and reception. [`Simulation_Platform/`](Simulation_Platform/) contains their single-machine simulation counterparts.

To move to hardware, prepare the receiver hierarchy from `Real_Platform/OFDM_Receiver_Block.grc`, then run `Real_Platform/tx.grc` and `Real_Platform/rx_v4.grc` with your USRP setup. Configure UHD device addresses, subdevice/antenna selection, center frequency, sample rate, and gains for your hardware. Keep the transmitter and receiver OFDM settings consistent. The simulated `wireless_channel.grc` is replaced by the physical radio link.

Continue using the same Python transmitter and receiver commands. Their job remains image coding and reconstruction; USRP configuration belongs to the GNU Radio layer.

## Repository guide

```text
DeepJSCC_GNURadio/
├── README.md                    # Project overview and first-demo guide
├── Coding_Decoding/             # Python DeepJSCC codecs and Gradio apps
│   ├── JSCC_Transmitter_Gradio.py
│   ├── JSCC_Receiver_Gradio.py
│   ├── requirements.txt
│   └── kodak/                   # Sample images for the browser demo
├── Simulation_Platform/         # OFDM transmission through a simulated channel
│   ├── tx.grc
│   ├── wireless_channel.grc
│   ├── rx_v4.grc
│   └── OFDM_Receiver_Block.grc
├── Real_Platform/               # OFDM transmission with USRP hardware
│   ├── tx.grc
│   ├── rx_v4.grc
│   └── OFDM_Receiver_Block.grc
└── gr-customModule/             # Custom C++ GNU Radio blocks and bindings
```

See the [codec documentation](Coding_Decoding/README.md) for additional transmitter/receiver modes, model loading, multi-user operation, and frame details, and the [custom-module documentation](gr-customModule/README.md) for build instructions.

## Keep the first demo running smoothly

| Symptom or next step | What to check |
| :--- | :--- |
| Missing custom blocks or import errors | Install `gr-customModule` into the radioconda environment used to run GRC, then restart Companion. |
| Missing `new_hier` receiver block | Generate `OFDM_Receiver_Block.grc` for the selected platform and reload the block library. |
| Model fails to load | Supply the compatible checkpoint with `--checkpoint` in both Python commands. |
| Browser page is unavailable | Wait for model loading, check the terminal output, and open the printed local URL. Use `--web-port` if the default port is occupied. |
| Send times out or no image arrives | Keep all three simulation flowgraphs running; check their ZMQ addresses and the receiver status. |
| Payload length mismatch | Align image dimensions, Python CR, GRC `cr`, and payload extraction/vector length. Defaults use 73,728 complex payload symbols per image. |
| Try multiple users | Start with one user on `rx_v4.grc`. Multi-user recovery needs matching user order and a suitable receiver configuration; a single ZMQ PUSH socket distributes messages among PULL clients rather than broadcasting them. |
| Explore channel conditions | Adjust the Channel Model block in `wireless_channel.grc` after the baseline works, then send another image and inspect the reconstruction. |
