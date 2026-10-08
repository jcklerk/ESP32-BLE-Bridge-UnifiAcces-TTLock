# Fast unlock and device telemetry update

- Preserve 1800 ms fast / 2500 ms recovery connection timeouts and 100 ms notification settle. Disable optional MTU exchange: all writes use 20-byte chunks.
- Retry CRC/decryption/short responses and explicit lock rejections on the current live connection, up to three complete transactions with 100 ms gaps. Each transaction obtains a fresh 0x55 challenge before building 0x47. Existing reconnect and deferred queue retries remain enabled.
- Verify response CRC before using decrypted status. This removes the former acceptance of CRC-invalid responses. Firmware that consistently emits nonstandard CRCs needs hardware investigation; such frames now consume the bounded retry budget.
- Protect notification buffers with a mutex and an eight-frame queue. Parse all complete frames, including coalesced notifications; skip unrelated decrypted opcodes within the original response deadline.
- After successful unlock, optionally send TTLock 0x14 SCIENER state query for the battery percentage. At most once per minute per lock when a valid reading is available. Response wait is capped at 500 ms; BLE write/service delays are additional. Missing/unsupported battery data does not fail unlock or erase the previous reading.
- Authenticated GET /api/devices exposes recent devices, latest battery and age, last unlock result and duration. Admin Devices card refreshes cached data every five seconds; it does not start BLE operations.
- Telemetry is RAM-only, retained for up to 32 locks and reset on reboot. Device list populates when unlocks are attempted. Unknown battery is shown explicitly.

## Validation

Run `python3 tests/test_ble_transport.py` and `python3 tests/test_session_retry.py` from any directory (requires g++). Tests compile the actual source method/transaction bodies with mocked BLE, time, encryption and semaphore dependencies. They verify framing, queues, push filtering, failure handling and retries; they do not exercise real AES, ESP32 scheduling or radio behaviour.

Admin JavaScript passed `node --check`. Full PlatformIO build was attempted but could not complete the ESP32 toolchain installation in this environment. Compile and flash with your usual PlatformIO setup and compare timing logs before claiming a hardware performance improvement.
