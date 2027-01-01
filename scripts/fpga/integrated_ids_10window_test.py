import sys
import re
import socket
import threading
import time
from pathlib import Path

import serial

sys.path.insert(0, r"C:\FPGA_IDS")
import integrated_ids_test as single

BOARD_IP = "192.168.1.10"
BOARD_PORT = 7
UART_PORT = "COM8"
UART_BAUD = 115200

WINDOW_COUNT = 10
RECORDS_PER_WINDOW = 10

REFERENCE_FILE = Path(
    r"C:\FPGA_IDS\combined_10window_reference.txt"
)


def load_reference():
    text = REFERENCE_FILE.read_text(encoding="utf-8")

    pattern = re.compile(
        r"WINDOW\s+(\d+):[^\r\n]*\r?\n"
        r".*?Score:\s*(-?\d+)\s*\r?\n"
        r"Prediction:\s*(\d+)"
        r".*?Records:\s*"
        r"((?:[0-9a-fA-F]{64}\s*){10})",
        re.DOTALL
    )

    matches = list(pattern.finditer(text))

    if len(matches) != WINDOW_COUNT:
        raise RuntimeError(
            f"Expected 10 windows, found {len(matches)}"
        )

    windows = []
    reference_results = []

    for index, match in enumerate(matches, start=1):
        number = int(match.group(1))

        if number != index:
            raise RuntimeError(
                f"Unexpected window number: {number}"
            )

        score = int(match.group(2))
        prediction = int(match.group(3))

        hex_records = re.findall(
            r"[0-9a-fA-F]{64}", match.group(4)
        )

        records = [bytes.fromhex(x) for x in hex_records]

        if len(records) != RECORDS_PER_WINDOW:
            raise RuntimeError(
                f"Window {index}: incorrect record count"
            )

        for record in records:
            if len(record) != 32 or record[:4] != b"IDS1":
                raise RuntimeError(
                    f"Window {index}: invalid IDS1 record"
                )

        windows.append(records)
        reference_results.append({
            "score": score,
            "prediction": prediction
        })

    return windows, reference_results


def uart_reader(ser, stop_event, shared):
    while not stop_event.is_set():
        try:
            data = ser.read(512)
            if data:
                with shared["lock"]:
                    shared["data"].extend(data)
        except Exception as exc:
            with shared["lock"]:
                shared["error"] = str(exc)
            break


def main():
    print("\n=== TEN-WINDOW FPGA MIXED-CLASS TEST ===")

    if not REFERENCE_FILE.exists():
        raise FileNotFoundError(REFERENCE_FILE)

    names, fracbits, nodes, roots = single.load_model()

    windows, reference_results = load_reference()

    all_records = [
        record for window in windows for record in window
    ]

    timestamps = [
        single.struct.unpack(single.RECORD_FORMAT, record)[3]
        for record in all_records
    ]

    if timestamps[0] != 1_000_040_000:
        raise RuntimeError("Unexpected first timestamp")

    if any(
        timestamps[i] - timestamps[i - 1] != 1000
        for i in range(1, len(timestamps))
    ):
        raise RuntimeError("Timestamp continuity check failed")

    print("Records loaded:", len(all_records))
    print("Windows loaded:", len(windows))
    print("Timestamp continuity: PASS")

    expected = []

    print("\nChecking PC reference results...")

    for index, records in enumerate(windows):
        features = single.calculate_features(records)

        # Preserve the board's continuous timestamp history.
        features[28] = 900.0 if index == 0 else 1000.0

        quantized, words = single.quantize_and_pack(
            features, fracbits
        )

        score, prediction = single.infer(
            quantized, nodes, roots
        )

        reference = reference_results[index]

        if score != reference["score"]:
            raise RuntimeError(
                f"Window {index + 1}: PC score mismatch "
                f"({score} != {reference['score']})"
            )

        if prediction != reference["prediction"]:
            raise RuntimeError(
                f"Window {index + 1}: PC prediction mismatch"
            )

        expected.append({
            "features": features,
            "words": words,
            "score": score,
            "prediction": prediction
        })

        label = "ATTACK" if prediction else "BENIGN"

        print(
            f"Window {index + 1}: "
            f"score={score}, prediction={label} - PASS"
        )

    shared = {
        "data": bytearray(),
        "lock": threading.Lock(),
        "error": None
    }

    stop_event = threading.Event()

    print(f"\nOpening UART {UART_PORT}...")

    ser = serial.Serial(
        UART_PORT, UART_BAUD, timeout=0.1
    )
    ser.reset_input_buffer()

    reader = threading.Thread(
        target=uart_reader,
        args=(ser, stop_event, shared),
        daemon=True
    )
    reader.start()

    start = time.perf_counter()
    output = ""

    try:
        print(f"Connecting to {BOARD_IP}:{BOARD_PORT}...")

        with socket.create_connection(
            (BOARD_IP, BOARD_PORT), timeout=5
        ) as sock:

            print("\nSending 100 records in one TCP connection...")

            for index, record in enumerate(all_records, start=1):
                sock.sendall(record)

                if index % 10 == 0:
                    print(
                        f"Window {index // 10}/10: "
                        f"10 records sent"
                    )

        print("\nWaiting for ten FPGA inference results...")

        deadline = time.perf_counter() + 60

        while time.perf_counter() < deadline:
            with shared["lock"]:
                output = shared["data"].decode(
                    "ascii", errors="replace"
                )

            score_count = len(re.findall(
                r"\[IDS\]\s*FPGA score:", output
            ))

            if score_count >= WINDOW_COUNT:
                break

            time.sleep(0.1)

        elapsed = time.perf_counter() - start

    finally:
        stop_event.set()
        reader.join(timeout=1)
        ser.close()

    print("\n========== FPGA UART OUTPUT ==========")
    print(output if output else "(No UART output)")

    if shared["error"]:
        print("UART error:", shared["error"])

    blocks = output.split(
        "[IDS] 10-RECORD WINDOW COMPLETE"
    )[1:]

    print("\n========== WINDOW COMPARISON ==========")

    all_pass = len(blocks) == WINDOW_COUNT

    for wi in range(WINDOW_COUNT):
        print(f"\n--- Window {wi + 1} ---")

        if wi >= len(blocks):
            print("FAIL: FPGA window output missing")
            all_pass = False
            continue

        block = blocks[wi]
        reference = expected[wi]

        fpga_features = {
            int(i): int(v)
            for i, v in re.findall(
                r"F(\d{2})\s*=\s*(-?\d+)", block
            )
        }

        fpga_words = {
            int(i): int(v, 16)
            for i, v in re.findall(
                r"W(\d{2})\s*=\s*([0-9A-Fa-f]+)", block
            )
        }

        score_match = re.search(
            r"\[IDS\]\s*FPGA score:\s*(-?\d+)", block
        )

        prediction_match = re.search(
            r"\[IDS\]\s*FPGA prediction:\s*(\d+)", block
        )

        expected_display = {
            i: round(value * 1000)
            for i, value in enumerate(reference["features"])
        }

        feature_ok = (
            len(fpga_features) == 30
            and all(
                fpga_features.get(i) == expected_display[i]
                for i in range(30)
            )
        )

        words_ok = (
            len(fpga_words) == 19
            and all(
                fpga_words.get(i) == reference["words"][i]
                for i in range(19)
            )
        )

        score_ok = (
            score_match is not None
            and int(score_match.group(1)) == reference["score"]
        )

        prediction_ok = (
            prediction_match is not None
            and int(prediction_match.group(1))
            == reference["prediction"]
        )

        checks = [
            ("30 features", feature_ok),
            ("19 packed words", words_ok),
            ("Integer score", score_ok),
            ("Prediction", prediction_ok)
        ]

        for label, passed in checks:
            print(f"{label}: {'PASS' if passed else 'FAIL'}")

        if not feature_ok and fpga_features:
            for i in range(30):
                if fpga_features.get(i) != expected_display[i]:
                    print(
                        f"  F{i:02d}: FPGA={fpga_features.get(i)}, "
                        f"PC={expected_display[i]}"
                    )

        if not words_ok and fpga_words:
            for i in range(19):
                if fpga_words.get(i) != reference["words"][i]:
                    print(
                        f"  W{i:02d}: FPGA={fpga_words.get(i):08X}, "
                        f"PC={reference['words'][i]:08X}"
                    )

        if score_match:
            print("FPGA score:", score_match.group(1))

        if prediction_match:
            print("FPGA prediction:", prediction_match.group(1))

        if not all(passed for _, passed in checks):
            all_pass = False

    print("\n======================================")
    print("Windows received:", len(blocks), "/ 10")
    print(f"End-to-end elapsed time: {elapsed:.6f} seconds")
    print("Overall result:", "PASS" if all_pass else "FAIL")
    print("======================================")

    if not all_pass:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
